from django.contrib import admin
from .models import Testimonial, ClientLogo, FaqItem, PricingPackage, TeamMember


@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "rating", "is_sample", "is_published", "order")
    list_editable = ("is_published", "order")
    list_filter = ("is_sample", "is_published")


@admin.register(ClientLogo)
class ClientLogoAdmin(admin.ModelAdmin):
    list_display = ("name", "website", "is_sample", "is_published", "order")
    list_editable = ("is_published", "order")


@admin.register(FaqItem)
class FaqAdmin(admin.ModelAdmin):
    list_display = ("question", "category", "is_published", "order")
    list_editable = ("is_published", "order")
    list_filter = ("category", "is_published")
    search_fields = ("question", "answer")


@admin.register(PricingPackage)
class PricingPackageAdmin(admin.ModelAdmin):
    list_display = ("name", "price_from", "billing", "is_featured", "is_published", "order")
    list_editable = ("is_published", "order")


@admin.register(TeamMember)
class TeamMemberAdmin(admin.ModelAdmin):
    list_display = ("name", "title", "is_founder", "is_published", "order")
    list_editable = ("is_published", "order")
    list_filter = ("is_founder", "is_published")
    fieldsets = (
        (None, {"fields": ("name", "title", "photo", "is_published", "order")}),
        ("Founder only", {"fields": ("is_founder", "solve")}),
    )
