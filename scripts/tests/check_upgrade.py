"""Fingerprint SHD business rows before/after migration on a dedicated test site.

Run using Bench's env/bin/python from its sites directory. Snapshots contain
column names, record IDs and hashes, never database credentials or raw payloads.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import frappe


def fingerprint(doctype, columns=None, names=None):
    if not re.fullmatch(r"SHD [A-Za-z0-9 ]+", doctype):
        raise ValueError("Unexpected table")
    fields = columns or frappe.db.get_table_columns(doctype)
    if any(not re.fullmatch(r"[A-Za-z0-9_]+", field) for field in fields):
        raise ValueError("Unexpected column")
    rows = frappe.db.sql("SELECT " + ",".join("`" + f + "`" for f in fields) +
                         " FROM `tab" + doctype + "` ORDER BY name", as_dict=True)
    if names is not None:
        rows = [r for r in rows if r.name in names]
    content = json.dumps(rows, sort_keys=True, separators=(",", ":"), default=str).encode()
    return {"columns": fields, "names": [r.name for r in rows], "count": len(rows),
            "sha256": hashlib.sha256(content).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.site.startswith("shd-test.") or bool(args.capture) == bool(args.compare):
        parser.error("A dedicated shd-test.* site and exactly one capture/compare required")
    frappe.init(site=args.site, sites_path=".")
    frappe.connect()
    try:
        if args.capture:
            names = frappe.get_all("DocType", filters={"name": ["like", "SHD %"]}, pluck="name")
            report = {"site": args.site, "observed_at": datetime.now(timezone.utc).isoformat(),
                      "tables": {name: fingerprint(name) for name in sorted(names)}}
            args.capture.parent.mkdir(parents=True, exist_ok=True)
            args.capture.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            print(json.dumps({"scope": "upgrade_capture", "tables": len(names), "success": True}))
        else:
            before = json.loads(args.compare.read_text(encoding="utf-8"))
            checks = []
            for name, baseline in before["tables"].items():
                after = fingerprint(name, baseline["columns"], set(baseline["names"]))
                checks.append({"doctype": name, "expected_count": baseline["count"], "actual_count": after["count"],
                               "success": after["sha256"] == baseline["sha256"]})
            report = {"scope": "upgrade_preserves_existing_rows", "site": args.site,
                      "observed_at": datetime.now(timezone.utc).isoformat(), "checks": checks,
                      "success": all(c["success"] for c in checks)}
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(report))
            if not report["success"]:
                raise SystemExit(1)
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
