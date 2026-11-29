from django.db import migrations, models


def copy_skipped_day_counts(apps, schema_editor):
    Supplement = apps.get_model("tracker", "Supplement")
    SkippedDay = apps.get_model("tracker", "SkippedDay")
    counts = {}
    for supplement_id in SkippedDay.objects.values_list("supplement_id", flat=True):
        counts[supplement_id] = counts.get(supplement_id, 0) + 1
    for supplement_id, count in counts.items():
        Supplement.objects.filter(pk=supplement_id).update(skipped_days_count=count)


class Migration(migrations.Migration):
    dependencies = [("tracker", "0002_skippedday")]

    operations = [
        migrations.AddField(
            model_name="supplement",
            name="skipped_days_count",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(copy_skipped_day_counts, migrations.RunPython.noop),
        migrations.DeleteModel(name="SkippedDay"),
    ]
