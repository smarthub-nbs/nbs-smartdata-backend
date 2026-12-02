from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("datasets", "0018_rename_bulk_upload_dataset_index"),
    ]

    operations = [
        migrations.AddField(
            model_name="datasetmetadata",
            name="unit",
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name="datasetmetadata",
            name="revision",
            field=models.CharField(
                blank=True,
                choices=[
                    ("provisional", "Provisional"),
                    ("revised", "Revised"),
                    ("final", "Final"),
                ],
                max_length=16,
            ),
        ),
    ]
