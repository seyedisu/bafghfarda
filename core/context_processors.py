from django.core.cache import cache

from news.models import Category

def categories(rquest):
    categories = cache.get("all_categories")

    if categories is None:
        categories = list(Category.objects.all().order_by("id"))
        cache.set("all_categories", categories, 60 * 60 * 24)

    return {
        "categories": categories,
    }
