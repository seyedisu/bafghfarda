from django.db import migrations


COMMENT_GROUP = "مدیر کامنت‌ها"
REPORT_GROUP = "مدیر گزارش‌ها"
LEGACY_GROUPS = ("مدیر تعاملی", "مدیر کل")


def _ensure_permission(apps, ContentType, app_label, model, codename, name):
    content_type, _ = ContentType.objects.get_or_create(
        app_label=app_label, model=model
    )
    permission, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=content_type,
        codename=codename,
        defaults={"name": name},
    )
    return permission


def create_moderator_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    ContentType = apps.get_model("contenttypes", "ContentType")

    report_ct, _ = ContentType.objects.get_or_create(
        app_label="interactive", model="report"
    )
    approve_reports, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=report_ct,
        codename="approve_reports",
        defaults={"name": "Can review and approve citizen reports"},
    )
    comment_ct, _ = ContentType.objects.get_or_create(
        app_label="interactive", model="comment"
    )
    moderate_comments, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=comment_ct,
        codename="moderate_comments",
        defaults={"name": "Can view, archive and restore comments"},
    )
    view_comment, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=comment_ct,
        codename="view_comment",
        defaults={"name": "Can view comment"},
    )
    change_comment, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=comment_ct,
        codename="change_comment",
        defaults={"name": "Can change comment"},
    )
    delete_comment, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=comment_ct,
        codename="delete_comment",
        defaults={"name": "Can delete comment"},
    )
    view_report, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=report_ct,
        codename="view_report",
        defaults={"name": "Can view report"},
    )
    change_report, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=report_ct,
        codename="change_report",
        defaults={"name": "Can change report"},
    )
    delete_report, _ = apps.get_model("auth", "Permission").objects.get_or_create(
        content_type=report_ct,
        codename="delete_report",
        defaults={"name": "Can delete report"},
    )

    comment_group, _ = Group.objects.get_or_create(name=COMMENT_GROUP)
    comment_group.permissions.add(
        moderate_comments, view_comment, change_comment, delete_comment
    )

    report_group, _ = Group.objects.get_or_create(name=REPORT_GROUP)
    report_group.permissions.add(
        approve_reports, view_report, change_report, delete_report
    )

    # Keep previous groups working for comments as well.
    for name in LEGACY_GROUPS:
        group, _ = Group.objects.get_or_create(name=name)
        group.permissions.add(moderate_comments)


def remove_moderator_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")

    moderate_comments = Permission.objects.filter(
        content_type__app_label="interactive",
        content_type__model="comment",
        codename="moderate_comments",
    ).first()
    if moderate_comments:
        for name in (COMMENT_GROUP,) + LEGACY_GROUPS:
            group = Group.objects.filter(name=name).first()
            if group:
                group.permissions.remove(moderate_comments)


class Migration(migrations.Migration):

    dependencies = [
        ("interactive", "0006_alter_comment_options"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(create_moderator_groups, remove_moderator_groups),
    ]
