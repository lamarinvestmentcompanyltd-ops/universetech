from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("portfolio", "0002_assign_sample_categories")]
    operations = [
        migrations.AddField("casestudy", "status", models.CharField(
            choices=[("completed", "Completed"), ("in_progress", "In progress")], default="completed", max_length=12,
            help_text="Completed projects are shown first; the rest appear under 'In progress'.")),
        migrations.AddField("casestudy", "kind", models.CharField(
            choices=[("client", "Client project"), ("own", "Our own project")], default="client", max_length=8,
            verbose_name="Project type", help_text="'Our own project' is something we built for ourselves, not for a client.")),
        migrations.AddField("casestudy", "progress", models.PositiveSmallIntegerField(
            default=0, help_text="0-100. Only shown for projects in progress.")),
        migrations.AddField("casestudy", "tech_stack", models.CharField(
            blank=True, max_length=200, help_text="Comma separated, e.g. Django, Flutter, Railway")),
        migrations.AddField("casestudy", "year", models.PositiveSmallIntegerField(
            blank=True, null=True, help_text="Year it was completed or started.")),
    ]
