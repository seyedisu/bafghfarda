import json

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_http_methods

from .models import Device, Notification


def _latest_id():
    last = Notification.objects.order_by("-id").values_list("id", flat=True).first()
    return last or 0


def _parse_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return None


@csrf_exempt
@require_http_methods(["POST"])
def register_device(request):
    data = _parse_json(request)
    if not isinstance(data, dict):
        return JsonResponse({"ok": False, "error": "invalid_json"}, status=400)
    device_id = (data.get("device_id") or "").strip()
    platform = (data.get("platform") or "android").strip()[:20]
    if len(device_id) < 8 or len(device_id) > 64:
        return JsonResponse({"ok": False, "error": "invalid_device_id"}, status=400)

    Device.objects.update_or_create(
        device_id=device_id,
        defaults={"platform": platform, "is_active": True, "last_seen": timezone.now()},
    )
    return JsonResponse({"ok": True, "latest_id": _latest_id()})


@require_GET
def pending_notifications(request):
    device_id = (request.GET.get("device_id") or "").strip()
    try:
        after = int(request.GET.get("after") or 0)
    except ValueError:
        after = 0
    if len(device_id) < 8 or len(device_id) > 64:
        return JsonResponse({"ok": False, "error": "invalid_device_id"}, status=400)

    now = timezone.now()
    device, created = Device.objects.get_or_create(
        device_id=device_id,
        defaults={"platform": "android", "last_seen": now},
    )
    if not created:
        Device.objects.filter(pk=device.pk).update(last_seen=now)

    latest_id = _latest_id()
    if not device.is_active or created:
        return JsonResponse({"ok": True, "notifications": [], "next_after": latest_id})

    items = list(
        Notification.objects.filter(id__gt=after)
        .filter(Q(target_device="") | Q(target_device=device_id))
        .order_by("id")[:20]
    )
    notifications = []
    next_after = max(after, latest_id)
    for item in items:
        url = item.url or "/"
        if not url.startswith("http://") and not url.startswith("https://"):
            if not url.startswith("/"):
                url = "/" + url
            url = "https://bafghefarda.ir" + url
        notifications.append(
            {
                "id": item.id,
                "title": item.title,
                "body": item.body,
                "url": url,
            }
        )
    if items:
        next_after = items[-1].id
    return JsonResponse(
        {"ok": True, "notifications": notifications, "next_after": next_after}
    )


def notifications_page(request):
    return render(request, "notifications/list.html")
