"""View-функции раздела совместных покупок (данные из SQLite)."""

import sqlite3

from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from db.database import get_connection


def purchases(request: HttpRequest) -> HttpResponse:
    """Страница со списком совместных покупок из базы данных."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    purchase_list = conn.execute(
        """
        SELECT
            id,
            product,
            price,
            min_participants,
            max_participants
        FROM purchases
        ORDER BY product
        """,
    ).fetchall()
    conn.close()
    return render(
        request,
        "purchases/purchase_list.html",
        {"purchases": purchase_list},
    )


def purchase_detail(
    request: HttpRequest,
    purchase_id: int,
) -> HttpResponse:
    """Страница отдельной покупки (значение передаётся параметром)."""
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    purchase = conn.execute(
        """
        SELECT
            id,
            product,
            price,
            min_participants,
            max_participants
        FROM purchases
        WHERE id = ?
        """,
        [purchase_id],
    ).fetchone()
    conn.close()
    return render(
        request,
        "purchases/purchase_detail.html",
        {"purchase": purchase},
        status=404 if purchase is None else 200,
    )


def search(request: HttpRequest) -> HttpResponse:
    """Подбор покупок в пределах заданного бюджета (параметр цены)."""
    max_price = request.GET.get("max_price")
    purchase_list = []
    if max_price:
        try:
            limit = float(max_price)
        except ValueError:
            limit = None
        if limit is not None:
            conn = get_connection()
            conn.row_factory = sqlite3.Row
            purchase_list = conn.execute(
                """
                SELECT
                    id,
                    product,
                    price,
                    max_participants
                FROM purchases
                WHERE price <= ?
                ORDER BY price
                """,
                [limit],
            ).fetchall()
            conn.close()
    return render(
        request,
        "purchases/purchase_search.html",
        {"purchases": purchase_list, "max_price": max_price},
    )


def _validate_purchase(form: dict) -> tuple:
    """Проверить данные формы покупки, вернуть (значения, ошибка)."""
    product = form.get("product", "").strip()
    if not product:
        return None, "Укажите название товара."
    try:
        price = float(form.get("price", ""))
        min_participants = int(form.get("min_participants", ""))
        max_participants = int(form.get("max_participants", ""))
    except ValueError:
        return None, "Цена и число участников должны быть числами."
    if price <= 0:
        return None, "Цена должна быть больше нуля."
    if min_participants < 1 or max_participants < 1:
        return None, "Число участников должно быть не меньше 1."
    if min_participants > max_participants:
        return None, "Минимум участников не может превышать максимум."
    values = (product, price, min_participants, max_participants)
    return values, None


def add_purchase(request: HttpRequest) -> HttpResponse:
    """Страница добавления новой совместной покупки (форма + INSERT)."""
    error = None
    if request.method == "POST":
        values, error = _validate_purchase(request.POST)
        if values is not None:
            conn = get_connection()
            conn.execute(
                """
                INSERT INTO purchases (
                    product,
                    price,
                    min_participants,
                    max_participants
                )
                VALUES (?, ?, ?, ?)
                """,
                values,
            )
            conn.commit()
            conn.close()
            return redirect("purchases:list")
    return render(
        request,
        "purchases/purchase_add.html",
        {"error": error, "form": request.POST},
    )
