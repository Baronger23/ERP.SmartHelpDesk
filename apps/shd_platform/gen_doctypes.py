"""Regenerate standard DocType files from the maintained platform schema."""
import json
from pathlib import Path
from shd_platform.schema import MODELS, ROLES

base = Path(__file__).parent / "shd_platform/shd_platform"
base.mkdir(exist_ok=True)
(base / "__init__.py").touch()
for name, fields in MODELS.items():
    slug = name.lower().replace(" ", "_")
    folder = base / "doctype" / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder.parent / "__init__.py").touch()
    (folder / "__init__.py").touch()
    doc = {"doctype": "DocType", "name": name, "module": "SHD Platform", "autoname": "hash", "engine": "InnoDB",
           "track_changes": 0, "allow_rename": 0, "field_order": [v["fieldname"] for v in fields], "fields": fields,
           "permissions": [{"role": role, "read": 1, "report": 0, "export": 0, "print": 0} for role in ROLES[:2]],
           "sort_field": "modified", "sort_order": "DESC"}
    (folder / (slug + ".json")).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    (folder / (slug + ".py")).write_text("from frappe.model.document import Document\n\n\nclass " + name.replace(" ", "") + "(Document):\n    pass\n", encoding="utf-8")
