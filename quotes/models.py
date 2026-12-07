from django.conf import settings
from django.db import models
from services.models import Service

class QuoteRequest(models.Model):
    BUDGETS = [("", "Not sure yet"), ("small", "Under 500,000 RWF"), ("medium", "500,000 – 2,000,000 RWF"),
               ("large", "2,000,000 – 10,000,000 RWF"), ("xl", "Over 10,000,000 RWF")]
    STATUS = [("new", "New"), ("contacted", "Contacted"), ("quoted", "Quotation sent"),
              ("won", "Won"), ("lost", "Lost")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="quote_requests")
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    company = models.CharField(max_length=120, blank=True)
    services = models.ManyToManyField(Service, blank=True)
    budget = models.CharField(max_length=10, choices=BUDGETS, blank=True)
    details = models.TextField("Tell us about your project")
    status = models.CharField(max_length=12, choices=STATUS, default="new")
    internal_notes = models.TextField(blank=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    limit_choices_to={"is_staff": True}, related_name="assigned_leads")
    follow_up_date = models.DateField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created"]

    def __str__(self):
        return f"{self.name} ({self.created:%Y-%m-%d})"

class LeadNote(models.Model):
    request = models.ForeignKey(QuoteRequest, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created"]
