from django.db import migrations

from Screens.models import new_key


def create_screens(apps, schema_editor):
    Screen = apps.get_model("Screens", "Screen")
    for number in (1, 2, 3):
        Screen.objects.get_or_create(
            number=number, defaults={"name": f"تلویزیون {number}", "key": new_key()}
        )


class Migration(migrations.Migration):
    dependencies = [("Screens", "0001_initial")]
    operations = [migrations.RunPython(create_screens, migrations.RunPython.noop)]
