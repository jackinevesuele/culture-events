from django.db import migrations


def move_content_type(apps, schema_editor):
    content_types = apps.get_model("contenttypes", "ContentType").objects
    old = content_types.filter(app_label="auth", model="user").first()
    if old and not content_types.filter(app_label="users", model="user").exists():
        # Сохраняет ID, ссылки разрешений, групп и журнала административной панели.
        old.app_label = "users"
        old.save(update_fields=["app_label"])


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]
    operations = [migrations.RunPython(move_content_type, migrations.RunPython.noop)]
