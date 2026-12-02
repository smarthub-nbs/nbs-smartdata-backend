from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("user_management", "0006_user_token_version"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="account_origin",
            field=models.CharField(
                choices=[
                    ("staff", "NBS staff"),
                    ("public", "Public registration"),
                    ("social", "Google or GitHub"),
                ],
                default="staff",
                max_length=16,
            ),
        ),
    ]
