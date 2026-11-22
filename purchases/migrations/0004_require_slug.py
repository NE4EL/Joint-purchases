"""После заполнения адресов запретить NULL."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("purchases", "0003_populate_slug")]
    operations = [migrations.AlterField(
        model_name="purchase", name="slug",
        field=models.SlugField(
            max_length=180, unique=True, blank=True, editable=False,
            verbose_name="URL-идентификатор",
        ),
    )]
