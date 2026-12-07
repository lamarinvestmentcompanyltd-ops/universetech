from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("projects", "0003_alter_deliverable_file_and_more"),
        ("quotes", "0003_archive_quotations"),
    ]

    operations = [
        migrations.RemoveField(model_name="project", name="quotation"),
    ]
