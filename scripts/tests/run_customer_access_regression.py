"""FP01 targeted native checks. Never creates, migrates, drops or commits a site."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

import frappe

from evidence import code_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--baseline-security", type=Path)
    args = parser.parse_args()
    if not args.site.startswith("shd-test.fp01-") or args.output.exists():
        parser.error("Existing dedicated FP01 synthetic site and a new output directory required")
    args.output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    frappe.init(site=args.site, sites_path=".")
    # Native Frappe test mode executes User contact creation synchronously.
    frappe.flags.in_test = True
    frappe.in_test = True
    frappe.connect()
    try:
        def fingerprint():
            digest = hashlib.sha256()
            for table in ("User", "Has Role", "SHD Access Grant", "Customer", "SHD Site", "SHD Request"):
                rows = frappe.db.sql("SELECT * FROM `tab"+table+"` ORDER BY name", as_dict=True)
                digest.update(json.dumps(rows, sort_keys=True, default=str).encode())
            return digest.hexdigest()
        before = fingerprint()
        from smart_helpdesk.tests.customer_access_grants import CustomerAccessGrants
        baseline = None
        if args.baseline_security:
            spec = importlib.util.spec_from_file_location("fp01_baseline_security", args.baseline_security)
            old = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(old)
            case = CustomerAccessGrants()
            try:
                case.setUp()
                case.legacy()
                frappe.set_user(case.portal)
                allowed = old.permits(case.requests[1])
                condition = old.query_conditions("SHD Request")
                rows = frappe.db.sql("SELECT name FROM `tabSHD Request` WHERE name IN (%s,%s) AND ("+
                    condition+")", tuple(r.name for r in case.requests))
                baseline = {"status": "REPRODUCED" if allowed and len(rows) == 2 else "NOT REPRODUCED",
                    "cross_customer_document_allowed": allowed, "visible_fixture_requests": len(rows),
                    "cross_customer_operation_authorized": old.permits(case.requests[1], "operate"),
                    "source_sha256": hashlib.sha256(args.baseline_security.read_bytes()).hexdigest(),
                    "method": "Pinned HEAD security module against transaction-local legacy wildcard fixture; actual MariaDB predicate"}
            finally:
                case.doCleanups()
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(CustomerAccessGrants)
        test_ids = [test.id() for test in suite]
        with (args.output/"tests.txt").open("w") as stream:
            outcome = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        frappe.db.rollback()
        preserved = before == fingerprint()
        success = outcome.wasSuccessful() and preserved
        code = code_reference(Path(__file__).resolve().parents[2]/"apps/smart_helpdesk")
        code["runner_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        report = {"run_id": args.output.name, "started_at": started,
            "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["FP01", "SEC-01"],
            "code_ref": code, "layer": "native", "environment": {"site": args.site,
                "frappe": frappe.__version__, "erpnext": __import__("erpnext").__version__,
                "mariadb": frappe.db.sql("select version()")[0][0]},
            "commands": [{"command": "run_customer_access_regression.py --site "+args.site,
                          "exit_code": int(not success), "log": "tests.txt"}],
            "baseline_reproduction": baseline,
            "preservation": {"tables": ["User", "Has Role", "SHD Access Grant", "Customer", "SHD Site", "SHD Request"],
                "sha256_before": before, "sha256_after": fingerprint(), "unchanged": preserved},
            "results": {"tests": outcome.testsRun, "failures": len(outcome.failures),
                        "errors": len(outcome.errors), "skipped": len(outcome.skipped)},
            "test_results": [{"test_id": test_id,
                "status": "FAIL" if test_id in {t.id() for t, _ in outcome.errors+outcome.failures} else
                          "NOT RUN" if test_id in {t.id() for t, _ in outcome.skipped} else "PASS"}
                for test_id in test_ids],
            "limitations": ["Native Python/API calls, not HTTP or browser sessions",
                "No provider invocation, tenant routing or concurrency verification",
                "Fixtures use unique synthetic principals and rollback; no changes to existing users or grants"],
            "overall_status": "PASS" if success else "FAIL"}
        (args.output/"result.json").write_text(json.dumps(report, indent=2)+"\n")
        print(json.dumps({"overall_status": report["overall_status"], "baseline": baseline,
                          **report["results"]}))
        return int(not success)
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    raise SystemExit(main())
