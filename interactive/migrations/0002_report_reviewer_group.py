from django.db import migrations


def create_reporter_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    report_ct, _ = ContentType.objects.get_or_create(
        app_label="interactive", model="report"
    )
    approve_perm, _ = Permission.objects.get_or_create(
        content_type=report_ct,
        codename="approve_reports",
        defaults={"name": "Can review and approve citizen reports"},
    )

    interactive_group, _ = Group.objects.get_or_create(name="مدیر تعاملی")
    interactive_group.permissions.add(approve_perm)

    general_group, _ = Group.objects.get_or_create(name="مدیر کل")
    general_group.permissions.add(approve_perm)


def remove_reporter_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    approve_perm = Permission.objects.filter(
        content_type__app_label="interactive",
        content_type__model="report",
        codename="approve_reports",
    ).first()
    if approve_perm is None:
        return
    for name in ("مدیر تعاملی", "مدیر کل"):
        group = Group.objects.filter(name=name).first()
        if group:
            group.permissions.remove(approve_perm)


class Migration(migrations.Migration):

    dependencies = [
        ("interactive", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(create_reporter_group, remove_reporter_group),
    ]
