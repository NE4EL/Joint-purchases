from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("participations", "0001_initial")]
    operations = [migrations.AddField(
        model_name="participation", name="status",
        field=models.CharField(
            max_length=12, default="active", verbose_name="Статус",
            choices=[("active", "Активно"), ("cancelled", "Отменено"),
                     ("completed", "Завершено")],
        ),
    )]
