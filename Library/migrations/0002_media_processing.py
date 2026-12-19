from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("Library", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="media",
            name="processing",
            field=models.BooleanField(default=False),
        ),
    ]
