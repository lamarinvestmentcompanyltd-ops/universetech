
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from portfolio.models import CaseStudy
from services.models import Service


class StaticSitemap(Sitemap):
    priority, changefreq = 0.8, "monthly"

    def items(self):
        return [
            "home",
            "about",
            "services",
            "pricing",
            "how_we_work",
            "faq",
            "portfolio",
            "contact",
            "quote",
            "book_service",
        ]

    def location(self, name):
        return reverse(name)


class CaseSitemap(Sitemap):
    priority = 0.6

    def items(self):
        return CaseStudy.objects.filter(is_published=True)

    def location(self, obj):
        return reverse("case_detail", args=[obj.slug])


class ServiceSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return Service.objects.filter(is_active=True)

    def location(self, obj):
        return reverse("service_detail", args=[obj.slug])


SITEMAPS = {
    "static": StaticSitemap,
    "cases": CaseSitemap,
    "service_details": ServiceSitemap,
}
