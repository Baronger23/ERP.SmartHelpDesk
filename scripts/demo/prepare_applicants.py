"""Opt in the owned local showcase to native applicant email registration.

Run with the Bench Python as root. Makes an additive backup before installing
User metadata; never recreates a site or changes any tenant business data.
"""
import argparse
import json
import os
import signal
import pwd
import grp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from saas import database, load
from localio import atomic_json


def prepare(runtime):
    root, marker, _, _ = load(runtime)
    site = marker["control_site"]
    with database(root, marker, "control", site) as f:
        from frappe.utils.backups import new_backup
        new_backup(ignore_files=False, force=True)
        from shd_platform.applicants import sync
        sync()
        # Frappe validates these native settings. No role is granted on signup.
        if f.get_single_value("Portal Settings", "default_role"):
            raise ValueError("CONTROL_SIGNUP_ROLE_REQUIRES_REVIEW")
        website = f.get_single("Website Settings")
        website.disable_signup = 0
        website.save()
        f.db.commit()
        f.clear_cache()
    path = root / "control/sites" / site / "site_config.json"
    config = json.loads(path.read_text())
    atomic_json(path, {**config, "shd_applicant_signup": True})
    os.chown(path, pwd.getpwnam(marker["identities"]["control"]).pw_uid,
             grp.getgrnam(marker["groups"]["control"]).gr_gid)
    path.chmod(0o640)
    # New workers load the User extension without interrupting other services.
    pid = int((root / "control-web.pid").read_text())
    args = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ")
    if str(root).encode() not in args or b"gunicorn" not in args:
        raise ValueError("CONTROL_PROCESS_OWNERSHIP_MISMATCH")
    os.kill(pid, signal.SIGHUP)
    print("Owned Control Plane backed up; additive applicant metadata installed; graceful web reload requested")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    args = parser.parse_args()
    root, _, _, _ = load(args.runtime)
    try:
        prepare(args.runtime)
    except Exception:
        import traceback
        (root / "operator/applicant-prepare-failure-private.txt").write_text(traceback.format_exc())
        print("Applicant preparation failed; inspect operator/applicant-prepare-failure-private.txt", file=sys.stderr)
        sys.exit(1)
