from django.conf import settings
from django.db import migrations, models

from Screens.models import new_key


def create_fourth_screen(apps, schema_editor):
    Screen = apps.get_model("Screens", "Screen")
    Screen.objects.get_or_create(number=4, defaults={"name": "تلویزیون 4", "key": new_key()})


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("Screens", "0002_three_screens"),
    ]
    operations = [
        migrations.AddField(
            model_name="screen",
            name="user",
            field=models.OneToOneField(
                blank=True, null=True, editable=False, on_delete=models.deletion.SET_NULL,
                related_name="screen", to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(create_fourth_screen, migrations.RunPython.noop),
    ]
