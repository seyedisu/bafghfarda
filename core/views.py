from django.http import HttpResponse


LLMS_TXT = """# بافق‌فردا (بافق فردا)

> رسانه خبری-تحلیلی مستقل شهرستان بافق، استان یزد، ایران. پوشش اخبار محلی، گزارش‌های مردمی، نظرسنجی‌ها و آرشیو اخبار بافق. فعالیت از سال ۱۳۹۰.

## هویت
- نام: بافق‌فردا
- نام جایگزین: بافق فردا
- حوزه فعالیت: شهرستان بافق، استان یزد، ایران

## بخش‌ها
- [آخرین اخبار و آرشیو](https://bafghefarda.ir/archive/)
- [دسته‌بندی اخبار](https://bafghefarda.ir/categories/)
- [برچسب‌ها](https://bafghefarda.ir/tags/)
- [بافق‌فردا تعاملی - گزارش‌های مردمی](https://bafghefarda.ir/interactive/)
- [نظرسنجی‌ها](https://bafghefarda.ir/polls/)
- [درباره ما و راه‌های ارتباط](https://bafghefarda.ir/about)

## کانال‌ها
- [کانال ایتا بافق‌فردا](https://eitaa.com/bafghefarda)
- [ارتباط در ایتا](https://eitaa.com/bafq_farda)

## منابع ماشین‌خوان
- [نقشه سایت](https://bafghefarda.ir/sitemap.xml)
- [خوراک RSS](https://bafghefarda.ir/news/feed)
"""


def llms_txt(request):
    return HttpResponse(LLMS_TXT, content_type="text/plain; charset=utf-8")
