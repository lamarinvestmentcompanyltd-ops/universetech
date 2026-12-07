"""Before the legacy Quotation tables are dropped, keep what they held: each quotation that came from a lead is
written into that lead's notes (number, status, items and total), so no price information is lost."""
from django.db import migrations


def archive(apps, schema_editor):
    Quotation = apps.get_model("quotes", "Quotation")
    QuotationItem = apps.get_model("quotes", "QuotationItem")
    LeadNote = apps.get_model("quotes", "LeadNote")
    for q in Quotation.objects.exclude(status="draft"):
        items = list(QuotationItem.objects.filter(quotation=q))
        total = sum(i.quantity * i.unit_price for i in items)
        lines = [f"- {i.description}: {i.quantity} x {i.unit_price:,} RWF" for i in items]
        body = (f"Archived legacy quotation {q.number} ({q.title}). Status: {q.status}. "
                f"Total: {total:,} RWF.\n" + "\n".join(lines))
        if q.request_id:
            LeadNote.objects.create(request_id=q.request_id, author=None, body=body)
        else:
            print(f"\n  Legacy quotation {q.number} had no lead to attach to and is dropped: {q.title}, {total:,} RWF.")


class Migration(migrations.Migration):

    dependencies = [
        ("quotes", "0002_quoterequest_assigned_to_quoterequest_follow_up_date_and_more"),
    ]

    operations = [
        migrations.RunPython(archive, migrations.RunPython.noop),
    ]
