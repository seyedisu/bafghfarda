from django.db import migrations

OLD_GROUP = "مدیر کامنت‌ها"
NEW_GROUP = "مدیر نظرها"


def rename_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    old = Group.objects.filter(name=OLD_GROUP).first()
    if old and not Group.objects.filter(name=NEW_GROUP).exists():
        old.name = NEW_GROUP
        old.save(update_fields=["name"])


def revert_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    new = Group.objects.filter(name=NEW_GROUP).first()
    if new and not Group.objects.filter(name=OLD_GROUP).exists():
        new.name = OLD_GROUP
        new.save(update_fields=["name"])


class Migration(migrations.Migration):

    dependencies = [
        ("interactive", "0010_alter_reaction_options_reaction_archived_at_and_more"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(rename_group, revert_group),
    ]
