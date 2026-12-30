from news.sitemaps import PostSitemap, TagSitemap, CategorySitemap
from home.sitemaps import HomeSitemap
from old_news.sitemaps import OldPostSitemap

sitemaps = {
    "home": HomeSitemap,
    "posts": PostSitemap,
    "old_posts": OldPostSitemap,
    "category": CategorySitemap,
    "tag": TagSitemap
}