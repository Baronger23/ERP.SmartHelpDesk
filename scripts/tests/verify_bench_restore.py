"""Backup and restore an existing test site into a new isolated test site."""
import argparse
import json
import os
import secrets
import shutil
import tempfile
from pathlib import Path

from run_bench_checks import bench_execute, ensure_redis, fail, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", type=Path, default=Path.home() / "frappe-bench")
    parser.add_argument("--source", default="shd-test.owner.localhost")
    parser.add_argument("--target", default="shd-test.restore.localhost")
    args = parser.parse_args()
    if not all(name.startswith("shd-test.") and "/" not in name and "\\" not in name and ".." not in name
               for name in (args.source, args.target)) or args.source == args.target:
        fail("Distinct, isolated shd-test.* site names required")
    bench_dir = args.bench.resolve()
    target = bench_dir / "sites" / args.target
    if target.exists():
        fail("Restore target already exists; choose a new target")
    password = os.environ.get("SHD_DB_ROOT_PASSWORD") or (Path.home() / ".dbpass").read_text().strip()
    bench = shutil.which("bench")
    redis = ensure_redis(bench_dir)
    backup_dir = Path(tempfile.mkdtemp(prefix="shd-restore-"))
    os.chmod(backup_dir, 0o700)
    try:
        expected = bench_execute(bench, bench_dir, args.source, "smart_helpdesk.recovery.prepare_probe")
        if "counts" not in expected:
            fail("Could not collect source manifest")
        run([bench, "--site", args.source, "backup", "--with-files", "--compress", "--backup-path", backup_dir], cwd=bench_dir)
        database = next(backup_dir.glob("*database.sql.gz"))
        private = next(backup_dir.glob("*private-files.tgz"))
        public = next(p for p in backup_dir.glob("*files.tgz") if "private" not in p.name)
        run([bench, "new-site", args.target, "--db-root-username", "root", "--db-root-password", password,
             "--admin-password", secrets.token_urlsafe(24)], cwd=bench_dir)
        run([bench, "--site", args.target, "restore", database, "--db-root-username", "root",
             "--db-root-password", password, "--with-public-files", public, "--with-private-files", private], cwd=bench_dir)
        source_config = json.loads((bench_dir / "sites" / args.source / "site_config.json").read_text())
        target_config = json.loads((target / "site_config.json").read_text())
        for key in ("encryption_key", "shd_scheduler_user", "shd_report_user", "shd_report_lookback_days"):
            if key in source_config:
                target_config[key] = source_config[key]
        (target / "site_config.json").write_text(json.dumps(target_config, indent=2) + "\n")
        run([bench, "--site", args.target, "migrate"], cwd=bench_dir)
        actual = bench_execute(bench, bench_dir, args.target, "smart_helpdesk.recovery.manifest")
        checks = {"manifest_matches": expected == actual,
                  "private_files_restored": bool(actual.get("private_files")),
                  "links_intact": not any(actual.get("broken_links", {"failed": [1]}).values()),
                  "credentials_decryptable": actual.get("credential_decryptable", False)}
        report = {"scope": "isolated_bench_restore", "source": args.source, "target": args.target,
                  "checks": checks, "success": all(checks.values()), "backup_directory": str(backup_dir)}
        output = Path(__file__).resolve().parents[2] / "output" / "owner-restore-validation.json"
        output.parent.mkdir(exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report))
        raise SystemExit(0 if report["success"] else 1)
    finally:
        for process in redis:
            process.terminate()


if __name__ == "__main__":
    main()
