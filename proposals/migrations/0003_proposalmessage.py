import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("proposals", "0002_deposit_default_40"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ProposalMessage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("is_staff", models.BooleanField(default=False)),
                ("kind", models.CharField(choices=[("question", "Question"), ("changes", "Change request"), ("reply", "Reply"), ("accept", "Accepted"), ("decline", "Declined")], default="question", max_length=10)),
                ("version", models.PositiveSmallIntegerField(default=1, help_text="Proposal version when this was written.")),
                ("body", models.TextField(verbose_name="Message")),
                ("created", models.DateTimeField(auto_now_add=True)),
                ("author", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ("proposal", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="messages", to="proposals.proposal")),
            ],
            options={"ordering": ["created", "id"]},
        ),
    ]
