"""Exercise a coherent DB/files backup and restore on a disposable test site.

Run with Bench's Python from its sites directory. Database dumps and configs
remain in the site's private backup directory; only hashes/references enter Git.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import frappe
from evidence import code_reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--bench", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--db-root-username", default="shd_bench")
    parser.add_argument("--db-root-password-file", type=Path, required=True)
    parser.add_argument("--restore", action="store_true")
    parser.add_argument("--app-path", type=Path, default=Path(__file__).resolve().parents[2] / "apps/smart_helpdesk")
    args = parser.parse_args()
    if not args.site.startswith("shd-test.") or Path.cwd().resolve() != (args.bench / "sites").resolve():
        parser.error("Dedicated shd-test.* site and Bench sites cwd required")
    args.output.mkdir(parents=True, exist_ok=True)
    import smart_helpdesk
    if Path(smart_helpdesk.__file__).resolve().parent.parent != args.app_path.resolve():
        raise RuntimeError("Imported app does not match the source selected for the restore drill")
    started = datetime.now(timezone.utc).isoformat()
    manifest_path = args.output / "backup.json"
    bench = shutil.which("bench")
    commands = []

    def run(command, label, env=None):
        process = subprocess.run(command, cwd=args.bench, capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL, env=env)
        secret = args.db_root_password_file.read_text().strip()
        (args.output / (label + ".txt")).write_text((process.stdout + process.stderr).replace(secret, "[REDACTED]"), encoding="utf-8")
        commands.append({"operation": label, "exit_code": process.returncode, "log": label + ".txt"})
        if process.returncode:
            raise RuntimeError(label + " failed; inspect sanitized log")

    if not args.restore:
        frappe.init(site=args.site, sites_path=".")
        frappe.connect()
        frappe.set_user("Administrator")
        try:
            from frappe.utils.file_manager import save_file
            wo = frappe.db.get_value("SHD Work Order", {}, "name")
            if not wo:
                raise RuntimeError("Synthetic work order required before backup")
            files = []
            for private in (0, 1):
                content = ("Synthetic restore sentinel " + str(private)).encode()
                doc = save_file("shd-restore-sentinel-" + str(private) + ".txt", content,
                               "SHD Work Order" if private else None, wo if private else None,
                               is_private=private)
                files.append({"name": doc.name, "url": doc.file_url, "sha256": hashlib.sha256(content).hexdigest(),
                              "private": bool(private)})
            frappe.db.commit()
        finally:
            frappe.destroy()
        capture = args.output / "before.json"
        # check_upgrade requires sites cwd rather than the bench cwd used by the CLI.
        process = subprocess.run([str(args.bench / "env/bin/python"), str(Path(__file__).with_name("check_upgrade.py")),
                                  "--site", args.site, "--capture", str(capture)], cwd=Path.cwd(), capture_output=True, text=True)
        if process.returncode:
            raise RuntimeError(process.stderr)
        run([bench, "--site", args.site, "backup", "--with-files"], "backup")
        folder = args.bench / "sites" / args.site / "private/backups"
        database = max(folder.glob("*-database.sql.gz"), key=lambda p: p.stat().st_mtime)
        prefix = str(database)[:-len("-database.sql.gz")]
        paths = {"database": str(database), "public": prefix + "-files.tar", "private": prefix + "-private-files.tar"}
        manifest = {"site": args.site, "created_at": started, "backup_paths": paths,
                    "files": files, "row_snapshot": str(capture)}
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"scope": "restore_backup_prepared", "success": True, "files": len(files)}))
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["site"] != args.site:
        raise RuntimeError("Backup site mismatch")
    for value in manifest["backup_paths"].values():
        path = Path(value).resolve()
        if not path.is_relative_to((args.bench / "sites" / args.site / "private/backups").resolve()) or not path.is_file():
            raise RuntimeError("Backup must belong to this isolated site's private backup directory")
    # Prove restoration repairs changes made after the snapshot, rather than
    # merely comparing an untouched site with itself.
    frappe.init(site=args.site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        row = frappe.db.get_value("SHD Site", {}, "name")
        frappe.db.set_value("SHD Site", row, "title", "Synthetic post-backup mutation")
        for entry in manifest["files"]:
            doc = frappe.get_doc("File", entry["name"])
            Path(doc.get_full_path()).write_bytes(b"Synthetic post-backup mutation")
        frappe.db.commit()
        (args.output / "pre_restore_mutation.json").write_text(json.dumps({"site": args.site,
            "mutated_site_record": row, "mutated_files": [e["name"] for e in manifest["files"]]}) + "\n", encoding="utf-8")
    finally:
        frappe.destroy()
    secret = args.db_root_password_file.read_text().strip()
    run([bench, "--site", args.site, "restore", manifest["backup_paths"]["database"],
         "--db-root-username", args.db_root_username, "--db-root-password", secret,
         "--with-public-files", manifest["backup_paths"]["public"],
         "--with-private-files", manifest["backup_paths"]["private"]], "restore")
    compare = subprocess.run([str(args.bench / "env/bin/python"), str(Path(__file__).with_name("check_upgrade.py")),
                              "--site", args.site, "--compare", manifest["row_snapshot"],
                              "--output", str(args.output / "after.json")], cwd=Path.cwd(), capture_output=True, text=True)
    commands.append({"operation": "compare_rows", "exit_code": compare.returncode, "artifact": "after.json"})
    frappe.init(site=args.site, sites_path=".")
    frappe.connect()
    frappe.set_user("Administrator")
    try:
        checks = []
        for entry in manifest["files"]:
            doc = frappe.get_doc("File", entry["name"])
            value = Path(doc.get_full_path()).read_bytes()
            checks.append({"file": entry["name"], "private": entry["private"],
                "success": hashlib.sha256(value).hexdigest() == entry["sha256"] and bool(doc.is_private) == entry["private"]})
    finally:
        frappe.destroy()
    success = compare.returncode == 0 and all(c["success"] for c in checks)
    report = {"run_id": args.output.name, "started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
              "task_ids": ["C01", "C02", "C03", "C04", "C05", "C06"], "layer": "restore",
              "code_ref": code_reference(args.app_path),
              "environment": {"site": args.site, "bench": str(args.bench)}, "commands": commands,
              "results": [{"test_id": "T45", "status": "PASS" if success else "FAIL", "files": checks,
                           "row_comparison": "after.json"}], "limitations": ["Synthetic isolated site; no production HA or retention drill."],
              "overall_status": "PASS" if success else "FAIL"}
    (args.output / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"scope": "database_files_restore", "success": success, "files": checks}))
    if not success:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
