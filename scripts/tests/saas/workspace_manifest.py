"""P4 fingerprints: source plus all four independently built surfaces."""
import hashlib
import json
from types import SimpleNamespace
from pathlib import Path
from portal_browser_tools import PortalBrowser, ROOT


def manifest(root, label):
    root = Path(root)
    PortalBrowser.source_manifest(SimpleNamespace(root=root), label)
    path = root / ("source-manifest-" + label + ".json")
    value = json.loads(path.read_text(encoding="utf8"))
    for folder in ("ops", "tech"):
        for p in (ROOT / "apps/smart_helpdesk/smart_helpdesk/public" / folder).rglob("*"):
            if p.is_file():
                value["bundle_sha256"][p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    path.write_text(json.dumps(value, indent=2)+"\n", encoding="utf8")
