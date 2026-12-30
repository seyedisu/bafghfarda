from django.contrib import admin
from .models import OldPost, OldPostmeta

# Register your models here.

admin.site.register(OldPost)
admin.site.register(OldPostmeta)