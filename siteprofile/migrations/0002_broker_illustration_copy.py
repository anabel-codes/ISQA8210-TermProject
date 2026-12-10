import re

from django.db import migrations


def update_demo_copy(apps, schema_editor):
    """Remove the original demo caption from saved bios and update its audit wording."""
    profile_model = apps.get_model("siteprofile", "SiteProfile")
    audit_model = apps.get_model("reports", "AuditLog")
    db = schema_editor.connection.alias
    notice = "AI-edited demo portrait of the fictional broker, based on an owner-supplied photograph."
    paragraph = re.compile(r"<p>\s*(?:<(?:small|em)>\s*)*" + re.escape(notice) + r"\s*(?:</(?:small|em)>\s*)*</p>")
    for profile in profile_model.objects.using(db).filter(biography__contains=notice):
        cleaned = paragraph.sub("", profile.biography).replace(notice, "").strip()
        profile_model.objects.using(db).filter(pk=profile.pk).update(biography=cleaned)
    audit_model.objects.using(db).filter(
        entity_name="SiteProfile", change_summary="Added the approved AI-edited demonstration portrait.",
    ).update(change_summary="Added the approved broker illustration.")


class Migration(migrations.Migration):
    dependencies = [("siteprofile", "0001_initial"), ("reports", "0001_initial")]
    operations = [migrations.RunPython(update_demo_copy, migrations.RunPython.noop)]
