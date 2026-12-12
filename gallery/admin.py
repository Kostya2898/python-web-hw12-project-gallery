from django.contrib import admin
from django.utils.html import format_html

from .models import Project, ProjectGallery


class PreviewMixin:
    @admin.display(description="Перегляд")
    def preview(self, obj):
        if not obj.thumbnail:
            return "—"
        return format_html('<img src="{}" alt="{}" width="75" height="75">', obj.thumbnail.url, obj.alt_text)


class GalleryInline(PreviewMixin, admin.TabularInline):
    model = ProjectGallery
    extra = 1
    fields = ["preview", "original_image", "alt_text"]
    readonly_fields = ["preview"]


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "created_at"]
    list_filter = ["owner"]
    search_fields = ["title"]
    inlines = [GalleryInline]


@admin.register(ProjectGallery)
class ProjectGalleryAdmin(PreviewMixin, admin.ModelAdmin):
    list_display = ["preview", "alt_text", "project", "uploaded_at"]
    list_filter = ["project"]
    list_select_related = ["project"]
    search_fields = ["alt_text", "project__title"]
    readonly_fields = ["preview", "thumbnail", "medium_image", "large_image", "uploaded_at"]