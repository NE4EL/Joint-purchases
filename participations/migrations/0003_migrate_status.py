"""Сохранить отмены ПР7/ПР9 перед удалением старого булева поля."""

from django.db import migrations


def forwards(apps, schema_editor):
    model = apps.get_model("participations", "Participation")
    model.objects.filter(is_cancelled=True).update(status="cancelled")


def backwards(apps, schema_editor):
    model = apps.get_model("participations", "Participation")
    model.objects.filter(status="cancelled").update(is_cancelled=True)


class Migration(migrations.Migration):
    dependencies = [("participations", "0002_add_status")]
    operations = [migrations.RunPython(forwards, backwards)]
