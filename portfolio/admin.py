from django.contrib import admin
from .models import CaseStudy

@admin.register(CaseStudy)
class CaseStudyAdmin(admin.ModelAdmin):
    list_display = ("title", "client_name", "category", "kind", "status", "progress", "is_published", "order")
    list_filter = ("status", "kind", "category", "is_published")
    list_editable = ("status", "progress", "order")
    search_fields = ("title", "client_name", "tech_stack")
    prepopulated_fields = {"slug": ("title",)}
    fieldsets = (
        (None, {"fields": ("title", "slug", "client_name", "category", "summary", "body", "image", "live_url")}),
        ("Status and details", {"fields": ("status", "progress", "kind", "tech_stack", "year")}),
        ("Display", {"fields": ("is_published", "order")}),
    )
