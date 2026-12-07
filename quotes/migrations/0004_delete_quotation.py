from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("quotes", "0003_archive_quotations"),
        ("projects", "0004_remove_project_quotation"),
    ]

    operations = [
        migrations.DeleteModel(name="QuotationItem"),
        migrations.DeleteModel(name="Quotation"),
    ]
