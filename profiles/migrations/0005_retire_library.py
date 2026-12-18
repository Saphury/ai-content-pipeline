from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("profiles", "0004_profile_preferred_poses_settingsevent_instagramdraft_and_more")]
    # Keep the original table and its foreign key intact. Only Django's mapping changes.
    operations = [
        migrations.SeparateDatabaseAndState(state_operations=[
            migrations.AlterModelTable(name="savedtext", table="profiles_savedtext"),
            migrations.RenameModel(old_name="SavedText", new_name="ArchivedText"),
            migrations.AlterModelOptions(name="archivedtext", options={}),
            migrations.AlterField("archivedtext", "kind", models.CharField(max_length=10)),
            migrations.AlterField("archivedtext", "profile", models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, related_name="+", to="profiles.profile")),
        ]),
    ]
