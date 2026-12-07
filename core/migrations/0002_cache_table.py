from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    """Create the shared rate-limit cache table (does nothing if it exists or if no database cache is configured)."""
    call_command("createcachetable", database=schema_editor.connection.alias, verbosity=0)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_cache_table, migrations.RunPython.noop),
    ]
