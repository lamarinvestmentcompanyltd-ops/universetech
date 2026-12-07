"""Connects a service booking to the sales pipeline: booking -> lead -> proposal -> contract -> project.

* Booking made      -> a sales lead is created (so it shows in the staff pipeline with the quote requests).
* Booking confirmed -> lead is "Contacted" and a DRAFT proposal is started (one phase per booked service).
* Booking completed -> staff are told the consultation is done, so they can finish the proposal and send it.
* Booking cancelled -> the lead is closed as lost, unless a proposal was already sent.
After the client accepts the proposal and signs the contract, the project starts by itself (existing behaviour).
"""
import logging

from django.contrib.auth import get_user_model
from django.urls import reverse

from notifications.utils import notify_staff

log = logging.getLogger(__name__)


def _details(b):
    names = ", ".join(s.name for s in b.services.all())
    text = (f"Consultation booking {b.reference}. Services: {names}. "
            f"Preferred time: {b.preferred_date:%A %d %B %Y}, {b.get_preferred_slot_display()} ({b.get_meeting_type_display()}).")
    return text + (f"\n\nClient notes: {b.notes}" if b.notes else "")


def ensure_lead(b):
    """The sales lead for this booking, created on first use."""
    if b.lead_id:
        return b.lead
    from quotes.models import QuoteRequest
    user = b.user or get_user_model().objects.filter(email__iexact=b.email).first()
    lead = QuoteRequest.objects.create(user=user, name=b.name, email=b.email, phone=b.phone, company=b.company,
                                       details=_details(b), status="new")
    lead.services.set(b.services.all())
    b.lead = lead
    type(b).objects.filter(pk=b.pk).update(lead=lead)      # no save(): must not trigger status alerts again
    return lead


def on_status_change(b):
    """Moves the lead / proposal forward when staff change the booking status. Never raises."""
    try:
        _on_status_change(b)
    except Exception:
        log.exception("Could not update the sales pipeline for booking %s", b.reference)


def _on_status_change(b):
    lead = ensure_lead(b)
    if b.status in ("confirmed", "done"):
        if lead.status in ("new", "lost"):
            lead.status = "contacted"
            lead.save(update_fields=["status"])
        client = lead.user or b.user or get_user_model().objects.filter(email__iexact=b.email).first()
        proposal = lead.proposals.first()
        if not proposal and client:
            from proposals.services import create_draft_from_lead
            proposal = create_draft_from_lead(lead, client, note=f"Started automatically from booking {b.reference}.")
            notify_staff(f"Proposal started from booking {b.reference}: {proposal.number}",
                         f"Booking {b.reference} ({b.name}) is {b.get_status_display().lower()}. Draft proposal {proposal.number} was "
                         "created with one phase per booked service. Add the scope and prices, then send it to the client.",
                         reverse("admin:proposals_proposal_change", args=[proposal.pk]), kind="proposal")
        elif not proposal:
            notify_staff(f"Booking {b.reference} has no client account",
                         f"{b.name} <{b.email}> booked without an account. Open the lead, use 'Create draft PROPOSAL' to invite "
                         "them and continue.", reverse("admin:quotes_quoterequest_change", args=[lead.pk]), kind="quote")
        if b.status == "done" and proposal:
            notify_staff(f"Consultation completed {b.reference}: finish proposal {proposal.number}",
                         f"The consultation for {b.name} is done. Finalise and send proposal {proposal.number} "
                         f"(status: {proposal.get_status_display()}).",
                         reverse("admin:proposals_proposal_change", args=[proposal.pk]), kind="proposal")
    elif b.status == "cancelled":
        if lead.status in ("new", "contacted") and not lead.proposals.exclude(status="draft").exists():
            lead.status = "lost"
            lead.save(update_fields=["status"])
