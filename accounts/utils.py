import re

PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

PHONE_RE = re.compile(r"^09\d{9}$")


def normalize_phone(raw):
    """Convert a user phone input to the 09xxxxxxxxx format. Return '' if invalid."""
    if not raw:
        return ""
    value = str(raw).translate(PERSIAN_DIGITS)
    value = re.sub(r"[\s\-()]+", "", value)
    if value.startswith("+98"):
        value = "0" + value[3:]
    elif value.startswith("0098"):
        value = "0" + value[4:]
    elif value.startswith("98") and len(value) == 12:
        value = "0" + value[2:]
    elif value.startswith("9") and len(value) == 10:
        value = "0" + value
    return value if PHONE_RE.match(value) else ""


def display_name(user):
    name = f"{user.first_name or ''} {user.last_name or ''}".strip()
    return name or user.get_username()
