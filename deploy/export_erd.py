"""Export the implemented domain ERD through Django's loaded model metadata.

Run with: python manage.py shell -c "exec(open('deploy/export_erd.py').read())"
"""
from pathlib import Path

from django.apps import apps
from django.contrib.auth import get_user_model


def export_erd():
    """Describe actual column names and foreign keys without reading application records."""
    labels = ("listings", "localarea", "siteprofile", "reports", "inquiries")
    models = [get_user_model(), *(model for label in labels for model in apps.get_app_config(label).get_models())]
    known = set(models)
    lines = ["erDiagram"]
    for model in models:
        lines.append(f"    {model._meta.db_table} {{")
        fields = model._meta.fields
        # Django's auth subsystem remains outside this domain diagram.
        if model == get_user_model():
            fields = [field for field in fields if field.name in ("id", "username", "first_name", "last_name", "email", "is_active")]
        for field in fields:
            kind = field.get_internal_type().replace("Field", "").lower()
            key = " PK" if field.primary_key else " FK" if field.is_relation else ""
            note = ' "nullable"' if field.null else ""
            lines.append(f"        {kind} {field.column}{key}{note}")
        lines.append("    }")
    for model in models:
        for field in model._meta.fields:
            if field.is_relation and field.related_model in known:
                parent = "|o" if field.null else "||"
                lines.append(f"    {field.related_model._meta.db_table} {parent}--o{{ {model._meta.db_table} : {field.name}")
    diagram = "\n".join(lines) + "\n"
    root = Path(__file__).resolve().parent.parent if "__file__" in globals() and Path(__file__).name == "export_erd.py" else Path.cwd()
    (root / "markdown/CURRENT_ERD.mmd").write_text(diagram, encoding="utf-8")
    text = """# Current application data model

I updated this ERD from the Django models to document the integrated application, building on Cole's original data model. The standalone SQL remains the original reference; Django migrations define the running database.

The LISTING table includes editable City at creation and the JSON features list. Latitude and longitude were removed by migration 0003_remove_map_pin. The administrator and last modifier reference Django's auth_user table. The diagram includes failed-inquiry recovery and its optional resend administrator.

The auth_user box shows identity fields only. Django also owns its password, group, permission, session and migration tables. Audit entity_name/entity_id is a descriptive reference, not a database foreign key. A nullable parent link is shown as zero-or-one. All database column names in the domain boxes come from Django metadata.

```mermaid
""" + diagram + """```

LISTING has a positive-price constraint and a conditional unique constraint permitting one featured listing. LISTING_PHOTO has unique listing/display_order pairs and permits only slots 1 through 4; the form requires exactly four photos. Price bands include the lower bound and exclude the upper bound. Deactivation preserves listings and their photographs.

Regenerate after model changes:

```bash
python manage.py shell -c "exec(open('deploy/export_erd.py').read())"
```

This is documentation only. Use migrations to initialize or update the database; do not run the original reference SQL against the Django database.
"""
    (root / "markdown/CURRENT_ERD.md").write_text(text, encoding="utf-8")


export_erd()
