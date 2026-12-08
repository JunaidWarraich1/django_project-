from django.contrib import admin

from .models import Bookmark, Tag, UserProfile


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("title", "url", "user", "is_private", "created_at")
    list_filter = ("is_private", "created_at")
    search_fields = ("title", "description", "url")
    filter_horizontal = ("tags",)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user",)
    filter_horizontal = ("following",)
