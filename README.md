# Платформа совместных покупок (Joint Purchases)

Система совместных покупок на Python с веб-интерфейсом на Django.

## Назначение
Приложение для организации совместных покупок. Пользователь присоединяется к
совместной покупке товара, чтобы приобрести его оптом по более выгодной цене.
Приложение ведёт учёт покупок, пользователей и участий, отслеживает набор
участников и предоставляет доступ к информации через веб-интерфейс Django.

Проект развивается постепенно: консольная версия приложения (ПР1–ПР3)
дополнена веб-интерфейсом на Django (ПР5), который в ПР6 переведён на систему
шаблонов Django. В ПР7 проект получил слой реляционного хранения данных:
база данных SQLite, SQL-запросы и получение данных в Django-представлениях
средствами модуля `sqlite3`.

## Целевая аудитория
- Частные покупатели, желающие покупать товары оптом по сниженной цене.
- Организаторы совместных покупок, координирующие группы участников.
- Небольшие сообщества (коллеги, соседи, тематические группы).

## Предметная область
Совместная покупка — форма коллективного приобретения товара, при которой
несколько участников объединяют заказы ради оптовой цены. Пользователь
присоединяется к покупке (создаёт участие). Покупка состоится, когда наберётся
минимальное число участников и не будет превышено максимальное. Отменённое
участие освобождает место и не учитывается при наборе.

## Используемые технологии
- Python 3;
- Django 5;
- Django Template Language (DTL);
- HTML5;
- CSS3;
- JavaScript;
- Bootstrap 5;
- SQLite (СУБД);
- sqlite3 (стандартная библиотека Python);
- JSON для хранения исходных данных;
- Git;
- pytest;
- flake8.

## Основные сущности (классы)

### Purchase — совместная покупка
- Атрибуты: `id`, `product`, `price`, `min_participants`, `max_participants`.
- Методы: `has_free_slots()`, `is_reached()`, `participant_cost()`,
  `validate_price()` (`@staticmethod`), `__str__()`.

### User — пользователь
- Атрибуты: `id`, `name`, `email`.
- Методы: `from_data()` (`@classmethod`), `__str__()`.

### Participation — участие в покупке
- Атрибуты: `id`, `purchase` (объект `Purchase`), `user` (объект `User`),
  `is_cancelled`.
- Методы: `cancel()`, `__str__()`.

Предметные сущности реализованы собственными Python-классами. На текущем этапе
данные хранятся в JSON-файлах; Django ORM и база данных пока не используются.

## Веб-интерфейс
Веб-часть приложения реализована на Django. Основные страницы:
- главная страница (`/`);
- список совместных покупок (`/purchases/`);
- информация об отдельной покупке (`/purchases/<id>/`);
- список участий (`/participations/`);
- информация об отдельном участии (`/participations/<id>/`);
- подбор покупок по бюджету (`/purchases/search/`);
- статистика участия по покупкам (`/participations/statistics/`).

Для формирования страниц используются Django-шаблоны. Генерация HTML
непосредственно в Python-коде веб-представлений не используется (функция
`page()` из ПР5 удалена). Представления подготавливают данные и передают их в
шаблоны через контекст.

## Django Template Language
Шаблоны используют возможности Django Template Language.

### Базовый шаблон
Общий шаблон страницы — `templates/base.html`. Он содержит общую HTML-структуру,
подключение стилей и JavaScript, навигацию и блоки для содержимого страниц.
Дочерние шаблоны используют наследование (`{% extends "base.html" %}`) и
переопределяют блоки `{% block title %}` и `{% block content %}`.

### Включаемые шаблоны
Повторяющиеся фрагменты вынесены в отдельные шаблоны и подключаются через
`{% include %}`:
- навигация — `templates/includes/navigation.html`;
- карточка покупки — `purchases/includes/purchase_card.html`;
- статус участия — `participations/includes/participation_status.html`.

### Контекст, циклы и условия
Представления передают данные в шаблоны через словарь контекста. В шаблонах
для формирования списков используются циклы `{% for %}` (с `{% empty %}` для
пустых коллекций), а для различных состояний — условия `{% if %}` (например,
`participation.is_cancelled`).

## Фильтры шаблонов
В шаблонах используются стандартные фильтры DTL: `{{ purchases|length }}` —
количество элементов, `{{ purchase.product|default:"Без названия" }}` — значение
по умолчанию. Фильтры используются только для представления данных и не
содержат бизнес-логику.

## URL-маршрутизация
Для страниц используются именованные маршруты Django с пространствами имён
(`app_name`): `homepage:index`, `purchases:list`, `purchases:detail`,
`participations:list`, `participations:detail`. Ссылки в шаблонах формируются
через `{% url %}`, а не жёстко заданными адресами.

## Статические файлы
Статические файлы проекта находятся в каталоге `homepage/static/homepage/`:
- `css/style.css` — собственные стили проекта;
- `js/main.js` — JavaScript (вывод текущего года в подвале);
- `img/logo.png` — логотип.

В шаблонах статика подключается через `{% load static %}` и `{% static %}`.

## Структура проекта
```
Frameworks/
├── manage.py                  управление Django-проектом
├── jointpurchases/            конфигурация Django-проекта
│   ├── settings.py
│   └── urls.py                корневая маршрутизация, handler404
├── homepage/                  приложение главной страницы и 404
│   ├── templates/homepage/index.html
│   ├── static/homepage/       css/, js/, img/
│   ├── views.py
│   └── urls.py
├── purchases/                 приложение совместных покупок
│   ├── templates/purchases/   purchase_list.html, purchase_detail.html,
│   │                          includes/purchase_card.html
│   ├── views.py
│   └── urls.py
├── participations/            приложение участий
│   ├── templates/participations/ participation_list.html,
│   │                          participation_detail.html,
│   │                          includes/participation_status.html
│   ├── views.py
│   └── urls.py
├── templates/                 шаблоны уровня проекта
│   ├── base.html
│   ├── 404.html
│   └── includes/navigation.html
├── models/                    классы предметной области (Python)
│   ├── purchases.py
│   ├── users.py
│   └── participations.py
├── db/                        работа с базой данных (Python-пакет)
│   ├── database.py            подключение к SQLite
│   └── import_json.py         перенос данных из JSON в SQLite
├── sql/                       SQL-файлы проекта
│   ├── schema.sql             создание таблиц и ключей
│   └── queries.sql            SQL-запросы проекта
├── data/                      исходные JSON-файлы и база данных
│   ├── purchases.json
│   ├── users.json
│   ├── participations.json
│   └── joint_purchases.sqlite база данных SQLite
├── tests/                     тесты pytest
├── main.py                    консольная версия приложения
├── storage.py                 загрузка данных из JSON
├── utils.py                   вспомогательные функции консоли
├── requirements.txt
└── README.md
```

## База данных (SQLite)
Начиная с ПР7 проект использует реляционную базу данных SQLite
(`data/joint_purchases.sqlite`). Исходные JSON-файлы сохранены как первичные
данные и переносятся в базу скриптом импорта.

### Структура базы данных
Таблица `purchases` — совместные покупки:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | идентификатор, первичный ключ |
| `product` | TEXT | название товара |
| `price` | REAL | цена |
| `min_participants` | INTEGER | минимум участников |
| `max_participants` | INTEGER | максимум участников |

Таблица `users` — пользователи:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | идентификатор, первичный ключ |
| `name` | TEXT | имя пользователя |
| `email` | TEXT | электронная почта |

Таблица `participations` — участия в покупках:

| Поле | Тип | Назначение |
|------|-----|------------|
| `id` | INTEGER | идентификатор, первичный ключ |
| `purchase_id` | INTEGER | внешний ключ на `purchases.id` |
| `user_id` | INTEGER | внешний ключ на `users.id` |
| `is_cancelled` | INTEGER | признак отмены (0 — активно, 1 — отменено) |

Поле `id` каждой таблицы является первичным ключом (`PRIMARY KEY`). Поля
`participations.purchase_id` и `participations.user_id` — внешние ключи
(`FOREIGN KEY`), связывающие участие с конкретной покупкой и пользователем.

### Организация файлов базы данных
- `sql/schema.sql` — SQL-команды создания таблиц и ключей;
- `sql/queries.sql` — проверенные SQL-запросы проекта;
- `db/database.py` — подключение к SQLite (`get_connection()`,
  `PRAGMA foreign_keys = ON`);
- `db/import_json.py` — перенос данных из JSON-файлов в таблицы;
- `data/joint_purchases.sqlite` — файл базы данных.

### SQL-запросы
В файле `sql/queries.sql` хранятся запросы, реализующие задачи проекта:
выборка списков (`SELECT ... ORDER BY`), фильтрация (`WHERE`), соединение
таблиц (`JOIN`), агрегатные функции (`COUNT`, `MIN`, `AVG`, `MAX`),
группировка (`GROUP BY`) и фильтрация групп (`HAVING`), а также запрос с
подзапросом (`NOT IN`).

### Получение данных в Django
Django-представления получают данные из SQLite средствами модуля `sqlite3`:
соединение настраивается через `conn.row_factory = sqlite3.Row` (доступ к
полям результата по именам), результат запроса передаётся в шаблон через
контекст. Значения, полученные от пользователя (например, бюджет на странице
подбора), подставляются в запрос через параметры `?`, а не конкатенацией
строк.

## Хранение исходных данных
JSON-файлы каталога `data/` сохранены как исходные данные предметной области
и используются консольной версией приложения (`storage.py`, классы из каталога
`models/`). Django ORM и модели Django пока не используются — база данных на
этом этапе работает напрямую через SQL и модуль `sqlite3`.

## Установка зависимостей

```
pip install -r requirements.txt
```

## Создание базы данных
База данных уже находится в репозитории (`data/joint_purchases.sqlite`).
Чтобы создать её заново из JSON-файлов, выполните из корня проекта:

```
python -c "import sqlite3; sqlite3.connect('data/joint_purchases.sqlite').close()"
python -c "import sqlite3; c=sqlite3.connect('data/joint_purchases.sqlite'); c.executescript(open('sql/schema.sql', encoding='utf-8').read()); c.commit(); c.close()"
python -m db.import_json
```

## Запуск Django-проекта

```
python manage.py runserver
```

После запуска веб-интерфейс доступен по адресу http://127.0.0.1:8000/.

## Запуск консольной версии

```
python main.py
```

## Запуск тестов

```
pytest
```

## Проверка качества кода

```
flake8
```

## Дальнейшее развитие
На следующих этапах планируется:
- подключение базы данных к Django через модели и Django ORM;
- реализация форм Django (создание, изменение и удаление данных);
- обработка пользовательского ввода и валидация;
- разработка REST API;
- контейнеризация приложения и настройка CI/CD.

Модели Django ORM в текущей версии проекта не реализованы: база данных
работает напрямую через SQL и модуль `sqlite3`.

## ПР9. Переход сайта на Django ORM

Сайт использует управляемые таблицы Django в `db.sqlite3`. Исходная база
`data/joint_purchases.sqlite`, SQL-скрипты ПР7 и консольная JSON-версия сохранены.
Модели: `homepage.User` (участник платформы, отдельно от учётных записей
Django), `purchases.Purchase`, `participations.Participation`. Связи участия
с покупкой и пользователем — ForeignKey с PROTECT, чтобы не терять историю.
Для цены применяется DecimalField, лимиты и положительная цена проверяются
формой и ограничениями БД.

Запуск из корня проекта (явный `python -m` также работает после переноса venv):

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py import_legacy
.venv/bin/python manage.py runserver
```

`import_legacy` читает исходную базу только для чтения, проверяет записи,
сохраняет ID и связи в одной транзакции. Повторный импорт в непустые таблицы
запрещён: команда не перезаписывает изменения на сайте. Можно передать
`--source путь/к/исходной.sqlite`. Если базы ПР7 нет, её можно создать прежней
командой `python -m db.import_json` (она относится только к старому SQL-слою).
В репозиторий не добавляется `db.sqlite3`.

Проверка и выгрузка данных:

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py showmigrations
.venv/bin/python manage.py test -v 2
.venv/bin/python -m pytest -v
.venv/bin/python -m flake8 . --extend-exclude=venv
.venv/bin/python manage.py dumpdata homepage purchases participations --indent 2 --output /tmp/joint-purchases-orm.json
```

Каталог `/purchases/` поддерживает поиск, сортировку и фильтр свободных мест;
`/purchases/add/` сохраняет ModelForm; `/purchases/search/` подбирает по бюджету.
На `/participations/` доступны статус, покупка, поиск по товару/имени/email,
сортировка и страницы по 10 записей. Переходы страниц сохраняют GET-параметры.
`/participations/statistics/` показывает нулевые покупки, активность, цены и статусы.

Реальные ORM-выражения в представлениях и менеджерах (каждая строка — отдельная
содержательная выборка, а не подсчёт вызовов в одной цепочке):

1. Каталог: `Purchase.objects.all().with_participants()`.
2. Карточка: `get_object_or_404(Purchase.objects.with_participants(), pk=...)`.
3. Поиск товара: `items.filter(product__icontains=query)`.
4. Свободные места: `items.filter(free_slots__gt=0)`.
5. Бюджет и порядок цен: `Purchase.objects.filter(price__lte=limit).order_by(...)`.
6. Активные участия: `items.active()`.
7. Отменённые участия: `items.cancelled()` (исключение active/completed через exclude).
8. Участия покупки: `items.filter(purchase_id=...)`.
9. Поиск по трём связанным полям через Q в `participations.views`.
10. Список участий: `Participation.objects.with_related()` (select_related).
11. Карточка участия: `get_object_or_404(Participation.objects.with_related(), ...)`.
12. Участники карточки: `purchase.participations.active().select_related('user')`.
13. Выбор покупки в фильтре: `Purchase.objects.values('id', 'product')`.
14. Статистика покупок: `purchases.order_by('-participants_count', 'pk')`.
15. Диапазон цен: `Purchase.objects.aggregate(Min/Avg/Max)`.
16. Статусы: `Participation.objects.values('status').annotate(total=Count('pk'))`.
17. Набран минимум: `purchases.filter(participants_count__gte=F(...)).count()`.
18. Нет активных участий: `purchases.filter(participants_count=0).count()`.
19. Доступные покупки: `Purchase.objects.available().count()`.
20. Активные пользователи: `User.objects.filter(participations__...).distinct().count()`.
21. Paginator выдаёт ограниченную выборку; сортировка только по белому списку.

В фильтре участий несколько условий применяются совместно. QuerySet ленивый;
`select_related` получает покупку и пользователя одним JOIN. Для цены исключены
NaN, Infinity, отрицательные и чрезмерные значения. Два набора тестов запускаются
отдельно: pytest проверяет прежнюю консольную версию, manage.py test — сайт и ORM.

## ПР10. Django Admin и развитие ORM

Создайте личную учётную запись администратора:

```bash
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

Вход: `http://127.0.0.1:8000/admin/`. Пароли в репозитории не хранятся.
Учётные записи входа Django и участники платформы `homepage.User` — разные
сущности. У staff-пользователя должны быть соответствующие разрешения моделей.

В Admin зарегистрированы все три модели: поиск по товару/имени/email,
фильтры по статусу, покупке и масштабу закупки, сортировка, страницы по 10
записей, просмотр ID/slug/вычисляемого признака только для чтения. Цена
редактируется прямо в списке покупок. В карточках покупки и пользователя
показана история участий; её редактирование открывается отдельной ссылкой.
Массовые действия отменяют/завершают только активные участия. PROTECT запрещает
удалять покупку или пользователя со связанной историей. Формы проверяют
вместимость: нельзя добавить активное участие сверх лимита или уменьшить
лимит ниже количества действующих участий.

У `Participation` три состояния TextChoices: `active`, `cancelled`, `completed`.
Миграции 0002–0004 сначала добавляют status, переносят is_cancelled, затем
удаляют старый столбец. История сохраняется. Место занимает только `active`.
`active()`, `cancelled()`, `with_related()` возвращают цепочки QuerySet.
`Purchase.with_participants()` считает только active и через F вычисляет места;
`available()` фильтрует свободные покупки. Отдельный тест проверяет перенос
отменённых записей на исторических моделях миграций.

`Purchase.is_large` — GeneratedField: БД вычисляет `max_participants >= 10`.
`slug` заполняется миграцией для существующих записей, автоматически создаётся
для новых (транслитерация русского алфавита + уникальный суффикс) и не меняется
при переименовании. Канонический URL возвращает `get_absolute_url()`; числовой
маршрут ПР7 сохранён. Контекстный процессор выводит название сайта и число
покупок в подвале; его дополнительный COUNT учитывается при анализе SQL.

Django Debug Toolbar включается только явно для локальной отладки:

```bash
DJANGO_DEBUG_TOOLBAR=1 .venv/bin/python manage.py runserver
```

Откройте `/participations/`, раскройте панель SQL. `INTERNAL_IPS` ограничены
loopback-адресами. Тесты обычно выполняются без Toolbar. Для изолированной
демонстрационной базы можно передать `DJANGO_DB_PATH=/tmp/demo.sqlite3`.
На 11 участиях тест измеряет 23 запроса без select_related (1 + 2N) и 1 с ним.
Результат проверяется фактическим чтением имён и товаров, а не только печатью
QuerySet. Панель покажет также COUNT для пагинации, список покупок фильтра и
COUNT контекстного процессора; это отдельные необходимые запросы страницы.

Справка по использованным API:
- https://docs.djangoproject.com/en/5.2/ref/models/querysets/
- https://docs.djangoproject.com/en/5.2/ref/contrib/admin/
- https://django-debug-toolbar.readthedocs.io/en/stable/configuration.html

В отчётах `ready/ПР9_Отчёт.pdf` и `ready/ПР10_Отчёт.pdf` зафиксированы
выполненные изменения, проверки и контрольные точки Git. Статус прохождения
уроков в личном кабинете Яндекс Практикума указывается только после
подтверждения студентом: проверка кода проекта не подтверждает сдачу уроков.

## ПР11. Django Forms: фильтрация, создание, редактирование и изображения

Список `/participations/` теперь получает проверенные GET-параметры из
`ParticipationFilterForm` (`participations/forms.py`): поиск, статус, покупка,
пользователь и сортировка. Связанные объекты проверяет ModelChoiceField,
значения сортировки — ChoiceField. Если форма невалидна, ошибки показываются
рядом с полем, выборка остаётся пустой. Есть сброс фильтров; ссылки страниц
сохраняют GET-параметры. Начальное открытие по-прежнему показывает все статусы.
Подбор по бюджету `/purchases/search/` также использует Django Form.

Пользовательские операции:

- `/participations/add/` — создание активного участия через ModelForm;
- `/participations/<id>/edit/` — редактирование через `instance`, без создания
  второй записи и без изменения статуса;
- `/participations/<id>/cancel/` — только POST с CSRF, меняет active на
  cancelled и сохраняет историю; GET возвращает 405;
- `/purchases/add/` и `/purchases/<id>/edit/` — ModelForm покупки с изображением.

Кнопки доступны на списке и карточках. GET открывает форму, POST проверяет
`is_valid()`, использует `cleaned_data` и сохраняет только валидные данные.
Пустой POST остаётся связанной формой с ошибками. После успеха выполняется
redirect на карточку (POST/Redirect/GET). Сообщения выводятся через messages.
Неверный ID возвращает 404. Статус, ID, slug, GeneratedField и имеющееся
пользовательское поле `quantity234` не принимаются из ModelForm участия.
`quantity234` сохранено с прежней семантикой: вместимость считается по записям
участий, как в ПР10.

Адаптация примера Roomly: у закупок нет даты бронирования. Бизнес-правило —
наличие свободного места; только active занимает место. При редактировании
текущая запись исключается из подсчёта, cancelled/completed не мешают набору.
Проверка размещена в модели Participation.clean и используется ModelForm,
в том числе в Admin. Сохранение участия проходит в транзакции; PostgreSQL
может блокировать строки соответствующих покупок через select_for_update,
SQLite сериализует записи, а DatabaseError отображается как ошибка формы.
Это учебный интерфейс без персональной авторизации участников, как и прежние
страницы создания покупки; разграничение владельцев здесь не реализовано.

`PurchaseForm.clean_product()` нормализует пробелы и проверяет длину названия;
`clean()` проверяет соотношение минимума и максимума. ImageField проверяет
содержимое изображения, допустимы JPEG/PNG/WebP до 3 МБ. Все поля и ошибки
рендерятся через общие шаблоны с существующими Bootstrap-стилями.

Добавлена миграция `purchases/0005_purchase_image.py`. Выполните:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Pillow указан в requirements.txt. Медиафайлы хранятся в `media/`, URL `/media/`,
отдельно от static и Git. `request.FILES` передаётся в ModelForm, форма использует
`multipart/form-data`. Изображение показывается в карточке покупки; его можно
заменить/очистить в форме редактирования или в стандартной форме Django Admin.
Старые файлы при замене автоматически не удаляются (стандартное поведение
Django). Раздача media через urls.py включена только при DEBUG для разработки;
на сервере media обслуживает веб-сервер. Для изолированной проверки можно
задать DJANGO_DB_PATH и DJANGO_MEDIA_ROOT.

Проверки:

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test -v 2
.venv/bin/python -m pytest -v
.venv/bin/python -m flake8 . --extend-exclude=venv
```

Новые тесты `participations/test_forms.py` и `purchases/test_forms.py` проверяют
типизированную фильтрацию, сохранение полей при ошибке, пустой POST, создание,
редактирование своей записи в полной покупке, конфликт при переносе, отмену,
CSRF и запрет GET-отмены, protected-поля, 404, загрузку/замену/очистку изображения.
Предыдущие тесты ПР9/ПР10 и консольной версии сохранены.
