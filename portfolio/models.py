from django.db import models
from services.models import ServiceCategory


class CaseStudy(models.Model):
    COMPLETED, IN_PROGRESS = "completed", "in_progress"
    STATUS_CHOICES = [(COMPLETED, "Completed"), (IN_PROGRESS, "In progress")]
    CLIENT, OWN = "client", "own"
    KIND_CHOICES = [(CLIENT, "Client project"), (OWN, "Our own project")]

    title = models.CharField(max_length=140)
    slug = models.SlugField(unique=True)
    client_name = models.CharField(max_length=120, blank=True)
    category = models.ForeignKey(ServiceCategory, null=True, blank=True, on_delete=models.SET_NULL)
    summary = models.CharField(max_length=220)
    body = models.TextField(help_text="Challenge, solution and results.")
    image = models.ImageField(upload_to="portfolio/", blank=True)
    live_url = models.URLField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=COMPLETED,
                              help_text="Completed projects are shown first; the rest appear under 'In progress'.")
    kind = models.CharField("Project type", max_length=8, choices=KIND_CHOICES, default=CLIENT,
                            help_text="'Our own project' is something we built for ourselves, not for a client.")
    progress = models.PositiveSmallIntegerField(default=0, help_text="0-100. Only shown for projects in progress.")
    tech_stack = models.CharField(max_length=200, blank=True, help_text="Comma separated, e.g. Django, Flutter, Railway")
    year = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Year it was completed or started.")
    is_published = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-id"]
        verbose_name_plural = "case studies"

    def __str__(self):
        return self.title

    @property
    def is_completed(self):
        return self.status == self.COMPLETED

    @property
    def tech_list(self):
        return [t.strip() for t in self.tech_stack.split(",") if t.strip()]

    @property
    def progress_pct(self):
        return max(0, min(100, self.progress))
