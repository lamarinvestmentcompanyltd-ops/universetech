from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ServiceCategory(models.Model):
    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True)
    tagline = models.CharField(max_length=160, blank=True)
    overview = models.TextField(blank=True, help_text="A short paragraph shown at the top of this category on the Services page.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]
        verbose_name_plural = "service categories"

    def __str__(self):
        return self.name


class Service(models.Model):
    category = models.ForeignKey(ServiceCategory, on_delete=models.CASCADE, related_name="services")
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    summary = models.CharField(max_length=200, blank=True, help_text="One line shown on the service card.")
    description = models.TextField(blank=True, help_text="What the service is and how it helps the client.")
    deliverables = models.TextField(blank=True, help_text="What the client gets. One item per line.")
    best_for = models.CharField(max_length=160, blank=True, help_text="Who this service suits, e.g. 'Shops, schools, NGOs'.")
    timeline = models.CharField(max_length=60, blank=True, help_text="Typical time, e.g. '2-4 weeks'. Final dates are set in the proposal.")
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["category__order", "order"]

    def __str__(self):
        return self.name

    @property
    def deliverable_list(self):
        return [line.strip() for line in self.deliverables.splitlines() if line.strip()]


class ServiceBooking(models.Model):
    """A visitor books one or more services together with a preferred consultation time."""
    MEETING = [("call", "Phone or WhatsApp call"), ("video", "Video meeting"), ("office", "Visit our office (Gishushu, Kigali)")]
    SLOTS = [("morning", "Morning (8:00 - 12:00)"), ("afternoon", "Afternoon (12:00 - 17:00)")]
    STATUS = [("new", "New"), ("confirmed", "Confirmed"), ("done", "Completed"), ("cancelled", "Cancelled")]
    MAX_DAYS_AHEAD = 90

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="service_bookings")
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField("Phone / WhatsApp", max_length=30)
    company = models.CharField(max_length=120, blank=True)
    services = models.ManyToManyField(Service, related_name="bookings")
    preferred_date = models.DateField()
    preferred_slot = models.CharField(max_length=10, choices=SLOTS, default="morning")
    meeting_type = models.CharField(max_length=10, choices=MEETING, default="call")
    notes = models.TextField("Anything we should know?", blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="new")
    staff_notes = models.TextField(blank=True)
    lead = models.ForeignKey("quotes.QuoteRequest", null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="bookings", editable=False,
                             help_text="The sales lead created from this booking. Proposal, contract and project follow from it.")
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._orig_status = self.__dict__.get("status")      # remembered so we can tell when staff change it

    def save(self, *args, **kwargs):
        adding = self._state.adding
        super().save(*args, **kwargs)
        changed = not adding and self._orig_status is not None and self._orig_status != self.status
        self._orig_status = self.status
        if changed:
            from .notify import booking_status_changed
            booking_status_changed(self)

    @property
    def proposal(self):
        """The newest proposal the client can already see (drafts are internal)."""
        return self.lead.proposals.exclude(status="draft").first() if self.lead_id else None

    @property
    def project(self):
        p = self.proposal
        contract = getattr(p, "contract", None) if p else None
        return getattr(contract, "project", None) if contract else None

    @property
    def reference(self):
        return f"UT-B-{self.pk:04d}" if self.pk else ""

    def clean(self):
        if self.preferred_date and self.preferred_date < date.today():
            raise ValidationError({"preferred_date": "Please choose today or a later date."})

    def __str__(self):
        return f"{self.reference} {self.name}"
