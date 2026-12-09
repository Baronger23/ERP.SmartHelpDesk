"""One-time owned prototype reconciliation; refuses lost encrypted credentials."""
import argparse
import json
import os
import frappe
from localio import owned, ensure_site_key
from permissions import site_permissions

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", required=True)
args = parser.parse_args()
root, marker = owned(args.runtime)
sites = [("control", marker["control_site"])]
for path in (root / "broker/resources").glob("*.json"):
    item = json.loads(path.read_text())
    if item.get("binding_id") and path.name == item["binding_id"] + ".json":
        sites.append(("data", item["site_key"]))
changed = []
for plane, site in sites:
    path = root / plane / "sites" / site / "site_config.json"
    if not path.exists(): continue
    if path.parent.is_symlink() or path.resolve().parent.parent != root / plane / "sites": raise RuntimeError("OWNERSHIP_MISMATCH")
    os.chdir(root / plane / "sites")
    os.environ["FRAPPE_BENCH_ROOT"] = str(root / plane)
    config = json.loads(path.read_text())
    frappe.init(site, sites_path="."); frappe.connect(); frappe.set_user("Administrator")
    if ensure_site_key(config, path): changed.append(site)
    frappe.destroy()
    if plane == "data": site_permissions(root, site)
print(json.dumps({"created_missing_keys": changed, "rotated_keys": 0}))
