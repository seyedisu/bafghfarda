from news.models import Post
from old_news.models import OldPost

SEARCH_CONFIIG = [
    {
        "model": Post,
        "fields": ["title", "content", "category__name", "tags__name"],
        "order_by": "-publish_date"
    },
    {
        "model": OldPost,
        "fields": ["post_title", "post_content"],
        "order_by": "-post_date"
    },
]