from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.mail import send_mail
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from accounts.models import get_profile
from core.utils import client_ip
from notifications.utils import notify_staff

from .cart import MAX_ITEMS, BookingCart
from .forms import BookingForm
from .pipeline import ensure_lead
from .models import Service, ServiceBooking, ServiceCategory

PROCESS = [
    ("Book or request a quote", "Choose the services you need and a time to talk. It is free and creates no obligation."),
    ("We talk it through", "A short call, video meeting or office visit to understand your goals and budget."),
    ("Proposal and contract", "You receive a written proposal with phases and prices, then sign online."),
    ("Build, with your approval", "We work in phases. You review and approve each one before it is invoiced."),
    ("Launch and deploy", "We take your project live, on our hosting or yours."),
    ("Support after launch", "Tickets, fixes, backups and monitoring so everything keeps working."),
]
BOOKING_FAQ = [
    ("Does booking cost anything?", "No. Booking a consultation is free and creates no obligation. You only pay after you accept a written proposal and sign the contract."),
    ("What happens after I book?", "You get a confirmation email straight away with your reference. We contact you within one business day to confirm the date and time, or suggest another if that slot is taken."),
    ("Can I book more than one service?", "Yes. Select as many services as you need in one booking, for example a website, a logo and hosting. We will plan them together."),
    ("I am not sure which service I need.", "Pick the closest one and describe your idea in the notes. We will recommend the right mix during the consultation."),
    ("Do I need an account to book?", "Yes. Choose your services first, then log in or create a free account when you review your booking. Your selection is kept, and the account lets you follow your booking, proposal, contract and invoices in one place."),
    ("Can I change or cancel my booking?", "Yes. Call or WhatsApp us, or reply to your confirmation email, and we will move or cancel it."),
]


def _active_categories():
    return ServiceCategory.objects.prefetch_related(
        Prefetch("services", queryset=Service.objects.filter(is_active=True)))


def _is_ajax(request):
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


def _after_cart_change(request, slug=""):
    """Where to go after adding/removing without JavaScript. Only two fixed destinations are allowed."""
    nxt = request.POST.get("next", "")
    if nxt == "book":
        return redirect("book_service")
    return redirect(f"{reverse('services')}#{slug}" if slug else "services")


def service_list(request):
    cats = _active_categories()
    cart = BookingCart(request)
    return render(request, "services.html", {
        "categories": cats, "process": PROCESS, "faq": BOOKING_FAQ,
        "service_count": Service.objects.filter(is_active=True).count(),
        "cart_ids": set(cart.ids), "max_items": MAX_ITEMS})


@require_POST
def cart_add(request, slug):
    service = get_object_or_404(Service, slug=slug, is_active=True)
    cart = BookingCart(request)
    ok = cart.add(service)
    if _is_ajax(request):
        return JsonResponse({"ok": ok, "count": len(cart), "slug": service.slug, "in_cart": service.pk in cart,
                             "error": "" if ok else f"You can book up to {MAX_ITEMS} services at once."},
                            status=200 if ok else 409)
    if not ok:
        messages.error(request, f"You can book up to {MAX_ITEMS} services at once.")
    return _after_cart_change(request, service.slug)


@require_POST
def cart_remove(request, slug):
    service = get_object_or_404(Service, slug=slug)
    cart = BookingCart(request)
    cart.remove(service)
    if _is_ajax(request):
        return JsonResponse({"ok": True, "count": len(cart), "slug": service.slug, "in_cart": False})
    if request.POST.get("next") == "book" and not len(cart):
        return redirect("services")
    return _after_cart_change(request, service.slug)


@require_POST
def cart_clear(request):
    BookingCart(request).clear()
    return redirect("services")


def book_service(request):
    cart = BookingCart(request)
    if request.method == "GET":
        # Old links such as /services/book/?service=logo-design add the service to the cart, then show the clean page.
        slugs = request.GET.getlist("service") + request.GET.getlist("slug")
        if slugs:
            for svc in Service.objects.filter(slug__in=slugs, is_active=True):
                cart.add(svc)
            return redirect("book_service")
    chosen = cart.services()
    if not chosen:
        messages.info(request, "Choose at least one service first, then continue to your booking.")
        return redirect("services")
    if not request.user.is_authenticated:
        # Booking needs an account so every booking is tied to a client. The cart stays in the session through login/sign-up.
        messages.info(request, "Please log in or create a free account to complete your booking. Your selected services are saved.")
        return redirect(f"{reverse('login')}?{urlencode({'next': reverse('book_service')})}")

    if request.method == "POST":
        form = BookingForm(request.POST)
        key = f"booking-rate-{client_ip(request)}"
        if request.POST.get("website"):                       # honeypot: bots fill hidden fields
            return redirect("services")
        if cache.get(key, 0) >= 8:
            messages.error(request, "Too many bookings from your connection. Please try again in an hour or call us.")
        elif form.is_valid():
            cache.set(key, cache.get(key, 0) + 1, 3600)
            b = form.save(commit=False)
            b.user = request.user
            b.save()
            b.services.set(chosen)
            ensure_lead(b)                 # shows in the staff sales pipeline straight away
            cart.clear()
            names = ", ".join(s.name for s in chosen)
            when = f"{b.preferred_date:%A %d %B %Y}, {b.get_preferred_slot_display()}"
            notify_staff(
                f"New service booking {b.reference} from {b.name}",
                f"{b.name} <{b.email}> {b.phone}\nCompany: {b.company}\nServices: {names}\n"
                f"Preferred time: {when}\nMeeting: {b.get_meeting_type_display()}\n\n{b.notes}",
                reverse("admin:services_servicebooking_change", args=[b.pk]), kind="quote")
            send_mail(f"Booking received {b.reference} - Universe Tech",
                      f"Hello {b.name.split(' ')[0]},\n\nThank you for booking with Universe Tech.\n\n"
                      f"Reference: {b.reference}\nServices: {names}\nPreferred time: {when}\n"
                      f"Meeting: {b.get_meeting_type_display()}\n\n"
                      "We will contact you within one business day to confirm the date and time.\n"
                      f"If it is urgent, call or WhatsApp us on {settings.CONTACT['phone_display']}.\n\nUniverse Tech",
                      settings.DEFAULT_FROM_EMAIL, [b.email], fail_silently=True)
            request.session["last_booking"] = b.pk
            return redirect("book_done")
    else:
        u = request.user
        prof = get_profile(u)
        form = BookingForm(initial={"name": u.get_full_name() or u.username, "email": u.email,
                                    "phone": prof.phone, "company": prof.company})
    return render(request, "book.html", {"form": form, "chosen": chosen})


def book_done(request):
    pk = request.session.get("last_booking")
    booking = ServiceBooking.objects.filter(pk=pk).prefetch_related("services").first() if pk else None
    if not booking:
        return redirect("book_service")
    return render(request, "book_done.html", {"b": booking})


@login_required
def my_bookings(request):
    bookings = request.user.service_bookings.prefetch_related("services")
    return render(request, "my_bookings.html", {"bookings": bookings})

def service_detail(request, slug):
    service = get_object_or_404(
        Service.objects.select_related("category"),
        slug=slug,
        is_active=True,
    )

    related_services = (
        Service.objects.filter(
            category=service.category,
            is_active=True,
        )
        .exclude(pk=service.pk)[:4]
    )

    return render(request, "services/service_detail.html", {
        "service": service,
        "related_services": related_services,
    })
