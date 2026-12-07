"""Tells the client when staff change the status of their booking: an alert on the website plus an email."""
from django.conf import settings
from django.urls import reverse

from notifications.utils import _send, notify


def _message(b):
    when = f"{b.preferred_date:%A %d %B %Y}, {b.get_preferred_slot_display()}"
    names = ", ".join(s.name for s in b.services.all())
    phone = settings.CONTACT["phone_display"]
    if b.status == "confirmed":
        return (f"Booking confirmed {b.reference} - Universe Tech",
                f"Your booking {b.reference} is confirmed for {when} ({b.get_meeting_type_display()}). Services: {names}. "
                f"After we talk, we will send your written proposal on the website. "
                f"If you need to change it, call or WhatsApp {phone}.", "Booking confirmed")
    if b.status == "done":
        return (f"Booking completed {b.reference} - Universe Tech",
                f"Your booking {b.reference} is marked as completed. Thank you for choosing Universe Tech. "
                f"Our team is preparing your proposal; you will be alerted here when it is ready. Questions? Call or WhatsApp {phone}.", "Booking completed")
    if b.status == "cancelled":
        return (f"Booking cancelled {b.reference} - Universe Tech",
                f"Your booking {b.reference} has been cancelled. If this is a mistake, or you would like to book again, "
                f"call or WhatsApp {phone}.", "Booking cancelled")
    return None


def booking_status_changed(b):
    from .pipeline import on_status_change
    on_status_change(b)              # lead / draft proposal / staff alerts
    msg = _message(b)
    if not msg:                      # moved back to "new": nothing useful to tell the client
        return
    subject, body, short = msg
    url = reverse("my_bookings")
    if b.user_id:
        notify(b.user, body, url, subject=subject, kind="booking", button="View my bookings")
    elif b.email:                    # older bookings made before accounts were required
        _send([b.email], subject, body)
