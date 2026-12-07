from datetime import timedelta

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from core.audit import record
from notifications.utils import notify, notify_staff


PROPOSAL_FOLLOW_UP_DAYS = 3      # staff follow up this many days after sending, if the client has not answered


def booking_ref(p):
    """" (booking UT-B-0001)" when the proposal started from a service booking, so alerts say where it came from."""
    lead = getattr(p, "request", None)
    b = lead.bookings.order_by("pk").first() if lead else None
    return f" (booking {b.reference})" if b else ""


def create_draft_from_lead(lead, client, note=""):
    """Start a DRAFT proposal for a lead: one phase per requested service, prices left at 0 for staff to fill in.
    The client cannot see a draft; nothing is sent until staff set the status to Sent."""
    from .models import Proposal, ProposalPhase
    services = list(lead.services.all())
    p = Proposal.objects.create(
        request=lead, client=client, summary=lead.details[:600], internal_notes=note,
        title=f"{', '.join(s.name for s in services[:2]) or 'Project'} for {lead.company or lead.name}",
        deposit_percent=settings.DEFAULT_DEPOSIT_PERCENT)
    for i, svc in enumerate(services):
        ProposalPhase.objects.create(proposal=p, title=svc.name, order=i, amount=0)
    return p


def add_message(p, body, kind, author=None, is_staff=False):
    from .models import ProposalMessage
    return ProposalMessage.objects.create(proposal=p, author=author, is_staff=is_staff, kind=kind,
                                          version=p.version, body=body)


def send_proposal(p):
    """Mark a proposal as sent and alert the client. Safe to call from admin or code.
    The validity period starts when the proposal is SENT: a draft that waited a few weeks is never already expired."""
    if p.status == "changes":      # a revision after the client asked for changes
        p.version += 1
    today = timezone.localdate()
    if not p.valid_until or p.valid_until < today:
        p.valid_until = today + timedelta(days=getattr(settings, "PROPOSAL_VALID_DAYS", 14))
    p.status, p.sent_at, p.viewed_at = "sent", timezone.now(), None
    p.save()
    if p.request:
        lead = p.request
        if lead.status in ("new", "contacted"):
            lead.status = "quoted"
        lead.follow_up_date = timezone.localdate() + timedelta(days=PROPOSAL_FOLLOW_UP_DAYS)   # shows in staff "Follow-ups due"
        lead.save(update_fields=["status", "follow_up_date"])
    label = f"updated proposal (v{p.version})" if p.version > 1 else "proposal"
    notify(p.client, f"New {label} for you{booking_ref(p)}: {p.title}. Valid until {p.valid_until:%d %b %Y}.",
           reverse("proposal", args=[p.pk]),
           subject=f"Proposal {p.number} from Universe Tech", kind="proposal", button="Review proposal")


def extend_validity(p, days=None):
    """Give the client more time: valid until `days` from today (never shortens it)."""
    days = days or getattr(settings, "PROPOSAL_VALID_DAYS", 14)
    new = timezone.localdate() + timedelta(days=days)
    if not p.valid_until or p.valid_until < new:
        p.valid_until = new
        p.save(update_fields=["valid_until"])
    return p.valid_until


def ask(p, user, body):
    """The client asks a question or opens a discussion. The status does not change, so they can still accept later."""
    add_message(p, body, "question", author=user)
    notify_staff(f"Question on proposal {p.number} from {p.client}{booking_ref(p)}", body,
                 reverse("admin:proposals_proposal_change", args=[p.pk]), kind="proposal")


def notify_reply(m):
    """Staff wrote in the discussion: alert the client (website + email). Drafts are invisible to the client, so skip."""
    p = m.proposal
    if p.status == "draft":
        return
    notify(p.client, f"Universe Tech replied about proposal {p.number}: {m.body}", reverse("proposal", args=[p.pk]),
           subject=f"Reply about proposal {p.number}", kind="proposal", button="Read the reply")


def accept(p, comment=""):
    p.status, p.responded_at, p.client_comment = "accepted", timezone.now(), comment
    p.save()
    if comment:
        add_message(p, comment, "accept", author=p.client)
    if p.request:
        p.request.follow_up_date = None
        p.request.save(update_fields=["follow_up_date"])
    record(None, "proposal_accepted", user=p.client, detail=p.number)
    from contracts.services import get_or_create_draft
    contract = get_or_create_draft(p)
    notify_staff(f"Proposal accepted: {p.number} {p.title} ({p.client}){booking_ref(p)}",
                 f"{p.client} accepted proposal {p.number}. A draft contract {contract.number} is ready for you to "
                 f"review and send.", reverse("admin:contracts_contract_change", args=[contract.pk]), kind="proposal")
    notify(p.client, f"Thank you! We are preparing your contract for {p.title}.", reverse("proposal", args=[p.pk]),
           kind="proposal")
    return contract


def decline(p, comment=""):
    p.status, p.responded_at, p.client_comment = "declined", timezone.now(), comment
    p.save()
    if comment:
        add_message(p, comment, "decline", author=p.client)
    notify_staff(f"Proposal declined: {p.number} {p.title}{booking_ref(p)}", f"{p.client} declined. Reason: {comment or '—'}",
                 reverse("admin:proposals_proposal_change", args=[p.pk]), kind="proposal")
    if p.request:
        p.request.status = "lost"
        p.request.save(update_fields=["status"])


def request_changes(p, comment):
    p.status, p.responded_at, p.client_comment = "changes", timezone.now(), comment
    p.save()
    add_message(p, comment, "changes", author=p.client)
    notify_staff(f"Changes requested on {p.number} ({p.client}){booking_ref(p)}", comment,
                 reverse("admin:proposals_proposal_change", args=[p.pk]), kind="proposal")
