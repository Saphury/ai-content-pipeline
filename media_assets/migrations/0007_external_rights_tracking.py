from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("media_assets", "0006_carousel")]
    operations = [
        # Leave existing declarations in the database for historical recovery.
        # New imports omit this column and never imply a legal determination.
        migrations.AlterField("source", "rights", models.CharField(max_length=16, null=True)),
        migrations.SeparateDatabaseAndState(
            state_operations=[migrations.RemoveField("source", "rights")],
        ),
    ]
