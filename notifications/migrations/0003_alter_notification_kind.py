from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("notifications", "0002_notification_kind_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="notification",
            name="kind",
            field=models.CharField(
                choices=[("system", "General"), ("proposal", "Proposal"), ("contract", "Contract"),
                         ("project", "Project"), ("milestone", "Milestone"), ("invoice", "Invoice"),
                         ("support", "Support"), ("quote", "Quotation"), ("booking", "Booking")],
                default="system", max_length=12),
        ),
    ]
