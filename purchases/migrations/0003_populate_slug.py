"""Заполнить устойчивые латинские адреса существующих покупок."""

from django.db import migrations
from django.utils.text import slugify


def populate(apps, schema_editor):
    letters = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    latin = (
        "a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch "
        "_ y _ e yu ya"
    ).split()
    mapping = dict(zip(letters, [x if x != "_" else "" for x in latin]))
    model = apps.get_model("purchases", "Purchase")
    for item in model.objects.all().iterator():
        text = "".join(mapping.get(c, c) for c in item.product.lower())
        base = slugify(text)[:160] or "purchase"
        item.slug = f"{base}-{item.pk}"
        item.save(update_fields=["slug"])


class Migration(migrations.Migration):
    dependencies = [("purchases", "0002_admin_fields")]
    operations = [migrations.RunPython(populate, migrations.RunPython.noop)]
