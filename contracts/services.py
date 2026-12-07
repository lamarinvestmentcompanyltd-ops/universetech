from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from core.audit import record
from notifications.utils import notify, notify_staff
from .models import Contract
from .text import build_body


def get_or_create_draft(proposal):
    contract = getattr(proposal, "contract", None)
    if contract:
        return contract
    return Contract.objects.create(
        proposal=proposal, client=proposal.client, title=proposal.title,
        body=build_body(proposal), total_amount=proposal.total, deposit_percent=proposal.deposit_percent,
        company_signed_by=settings.COMPANY["representative"])


def regenerate_body(contract):
    if contract.status != "draft" or not contract.proposal:
        raise ValueError("Only draft contracts linked to a proposal can be regenerated.")
    contract.body = build_body(contract.proposal, contract.start_date)
    contract.total_amount = contract.proposal.total
    contract.deposit_percent = contract.proposal.deposit_percent
    contract.save()


def _ref(contract):
    from proposals.services import booking_ref
    return booking_ref(contract.proposal) if contract.proposal_id else ""


def send_contract(contract, by=None):
    """Universe Tech signs first (the sending staff member is recorded), then the client countersigns."""
    contract.status = "sent"
    contract.sent_at = timezone.now()
    contract.viewed_at = None
    contract.company_signed_at = timezone.now()
    contract.company_signed_by = contract.company_signed_by or settings.COMPANY["representative"]
    contract.save()
    sender = f" by {by.get_username()}" if by is not None and getattr(by, "is_authenticated", False) else ""
    record(None, "contract_sent", user=by, detail=f"{contract.number} to {contract.client.username}; signed for company as "
                                                 f"'{contract.company_signed_by}'{sender}")
    notify(contract.client, f"Your contract is ready to sign{_ref(contract)}: {contract.title}",
           reverse("contract", args=[contract.pk]), subject=f"Contract {contract.number} from Universe Tech",
           kind="contract", button="Review and sign")


def withdraw_to_draft(contract, by=None):
    """Take a SENT (not yet signed) contract back to draft so the text can be changed after the client's questions.
    Universe Tech's signature is removed with it; the contract is signed again when re-sent."""
    if contract.status != "sent":
        raise ValueError("Only a contract that was sent and is not signed yet can be taken back.")
    contract.status = "draft"
    contract.sent_at = contract.viewed_at = contract.company_signed_at = None
    contract.save()
    record(None, "contract_withdrawn", user=by, detail=contract.number)
    url = reverse("proposal", args=[contract.proposal_id]) if contract.proposal_id else reverse("contract_list")
    notify(contract.client, f"We are making changes to contract {contract.number} before you sign. "
                            "You will be alerted when the updated version is ready.", url, kind="contract")


def sign_contract(contract, name, ip):
    """Client signs: lock the record, create the project, deposit invoice and notifications."""
    now = timezone.now()
    contract.signed_name, contract.signed_at, contract.signed_ip, contract.status = name, now, ip, "signed"
    contract.signature_hash = contract.fingerprint(name, now)
    contract.save()
    from projects.services import create_project_from_contract
    project = create_project_from_contract(contract)
    lead = contract.proposal.request if contract.proposal_id else None
    if lead and lead.status != "won":
        lead.status, lead.follow_up_date = "won", None        # the sale is closed
        lead.save(update_fields=["status", "follow_up_date"])
    record(None, "contract_signed", user=contract.client,
           detail=f"{contract.number} as '{name}' ip={ip} sha256={contract.signature_hash[:16]}")
    notify(contract.client, f"Contract {contract.number} signed. Your project “{project.title}” has started.",
           reverse("project", args=[project.pk]), subject=f"Contract {contract.number} signed", kind="contract",
           button="Open my project")
    notify_staff(f"Contract signed: {contract.number} ({contract.client}){_ref(contract)}",
                 f"{contract.signed_name} signed {contract.number}. Project “{project.title}” was created automatically "
                 "with a deposit invoice.", reverse("admin:projects_project_change", args=[project.pk]), kind="contract")
    return project
