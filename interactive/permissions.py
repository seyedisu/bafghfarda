"""Group and permission helpers for in-site and admin moderation."""

COMMENT_MODERATOR_GROUP = "مدیر نظرها"
REPORT_MODERATOR_GROUP = "مدیر گزارش‌ها"
LEGACY_MODERATOR_GROUPS = ("مدیر کامنت‌ها", "مدیر تعاملی", "مدیر کل")
MODERATOR_GROUPS = (COMMENT_MODERATOR_GROUP, REPORT_MODERATOR_GROUP, *LEGACY_MODERATOR_GROUPS)

COMMENT_MODERATE_PERM = "interactive.moderate_comments"
REPORT_APPROVE_PERM = "interactive.approve_reports"


def _in_group(user, name):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return user.groups.filter(name=name).exists()


def is_comment_moderator(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return (
        user.is_superuser
        or _in_group(user, COMMENT_MODERATOR_GROUP)
        or _in_group(user, "مدیر کامنت‌ها")
        or _in_group(user, "مدیر تعاملی")
        or _in_group(user, "مدیر کل")
        or user.has_perm(COMMENT_MODERATE_PERM)
    )


def is_report_moderator(user):
    if not user or not getattr(user, "is_authenticated", False):
        return False
    return (
        user.is_superuser
        or _in_group(user, REPORT_MODERATOR_GROUP)
        or _in_group(user, "مدیر تعاملی")
        or _in_group(user, "مدیر کل")
        or user.has_perm(REPORT_APPROVE_PERM)
    )


def is_moderator(user):
    return is_comment_moderator(user) or is_report_moderator(user)
