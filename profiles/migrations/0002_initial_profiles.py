from django.db import migrations


def seed(apps, schema_editor):
    profiles = apps.get_model("profiles", "Profile").objects.using(schema_editor.connection.alias)
    profiles.create(pk=1, name="Bailey Hayes")
    profiles.create(pk=3, name="Allison Bennett")


class Migration(migrations.Migration):
    dependencies = [("profiles", "0001_initial")]
    operations = [
        migrations.RunPython(seed),
        migrations.RunSQL("""
            ALTER TABLE profiles_profile ALTER COLUMN id RESTART WITH 4;
            CREATE FUNCTION keep_profile_id() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'Profile identifiers are permanent' USING ERRCODE = '23514';
            END;
            $$;
            CREATE TRIGGER permanent_profile_id BEFORE UPDATE OF id ON profiles_profile
            FOR EACH ROW WHEN (OLD.id IS DISTINCT FROM NEW.id) EXECUTE FUNCTION keep_profile_id();
        """, reverse_sql="""
            DROP TRIGGER permanent_profile_id ON profiles_profile;
            DROP FUNCTION keep_profile_id();
        """),
    ]
