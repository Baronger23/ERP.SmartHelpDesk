"""Operator-only migration of this owned Control Plane, never an HTTP action."""
import argparse
import os
from localio import atomic_json, owned

parser = argparse.ArgumentParser()
parser.add_argument("--runtime", required=True)
args = parser.parse_args()
root, marker = owned(args.runtime)
os.chdir(root / "control/sites")
os.environ["FRAPPE_BENCH_ROOT"] = str(root / "control")
from frappe.migrate import SiteMigration
SiteMigration(skip_search_index=True).run(marker["control_site"])
atomic_json(root / "registry/control-migration.json", {"status": "Succeeded", "site": marker["control_site"]})
