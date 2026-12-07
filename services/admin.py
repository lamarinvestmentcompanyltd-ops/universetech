from django.contrib import admin, messages

from .models import Service, ServiceBooking, ServiceCategory


class ServiceInline(admin.StackedInline):
    model = Service
    extra = 0
    prepopulated_fields = {"slug": ("name",)}
    fields = ("name", "slug", "summary", "description", "deliverables", "best_for", "timeline", "order", "is_active")
    show_change_link = True


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "order")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ServiceInline]


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "timeline", "is_active", "order")
    list_filter = ("category", "is_active")
    list_editable = ("is_active", "order")
    search_fields = ("name", "summary", "description")
    prepopulated_fields = {"slug": ("name",)}


def _set_status(modeladmin, request, queryset, status, label):
    """Saves each booking one by one so the client is alerted (on the website and by email) about the change."""
    n = 0
    for b in queryset.exclude(status=status):
        b.status = status
        b.save(update_fields=["status"])
        n += 1
    modeladmin.message_user(request, f"{n} booking(s) marked {label}. The client was notified.", messages.SUCCESS)


@admin.action(description="Confirm selected bookings and notify the client")
def confirm_bookings(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset.exclude(status="done"), "confirmed", "confirmed")


@admin.action(description="Mark selected bookings as completed and notify the client")
def complete_bookings(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset, "done", "completed")


@admin.action(description="Cancel selected bookings and notify the client")
def cancel_bookings(modeladmin, request, queryset):
    _set_status(modeladmin, request, queryset, "cancelled", "cancelled")


@admin.register(ServiceBooking)
class ServiceBookingAdmin(admin.ModelAdmin):
    list_display = ("reference", "name", "phone", "service_names", "preferred_date", "preferred_slot",
                    "meeting_type", "status", "created")
    list_filter = ("status", "meeting_type", "preferred_slot", "preferred_date")
    search_fields = ("name", "email", "phone", "company")
    date_hierarchy = "preferred_date"
    filter_horizontal = ("services",)
    readonly_fields = ("reference", "created", "user", "pipeline")
    actions = [confirm_bookings, complete_bookings, cancel_bookings]

    @admin.display(description="Lead / proposal / project")
    def pipeline(self, obj):
        from django.urls import reverse
        from django.utils.html import format_html, format_html_join
        if not obj.lead_id:
            return "-"
        parts = [("Lead #%s (%s)" % (obj.lead_id, obj.lead.get_status_display()), reverse("admin:quotes_quoterequest_change", args=[obj.lead_id]))]
        for p in obj.lead.proposals.all():
            parts.append((f"Proposal {p.number} ({p.get_status_display()})", reverse("admin:proposals_proposal_change", args=[p.pk])))
            c = getattr(p, "contract", None)
            if c:
                parts.append((f"Contract {c.number} ({c.get_status_display()})", reverse("admin:contracts_contract_change", args=[c.pk])))
                pr = getattr(c, "project", None)
                if pr:
                    parts.append((f"Project {pr.title}", reverse("admin:projects_project_change", args=[pr.pk])))
        return format_html_join(" → ", '<a href="{}">{}</a>', ((u, t) for t, u in parts))

    @admin.display(description="Services")
    def service_names(self, obj):
        return ", ".join(s.name for s in obj.services.all())

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("services")
