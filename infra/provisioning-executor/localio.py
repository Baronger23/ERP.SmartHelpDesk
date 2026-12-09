"""Private runtime I/O shared by the operator and the pool-scoped executor."""
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RUN_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,15}$")


def atomic_json(path, value, mode=0o600):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, default=str)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(temporary, mode)
    temporary.replace(path)


def owned(root):
    root = Path(root).resolve()
    marker = json.loads((root / "owner.json").read_text())
    if not RUN_ID.fullmatch(marker["run_id"]) or marker["root"] != str(root):
        raise RuntimeError("OWNERSHIP_MISMATCH")
    expected = Path(marker["operator_home"]) / ".local/share/shd-platform" / marker["run_id"]
    if root != expected.resolve() or Path(marker["repo"]).resolve() != REPO:
        raise RuntimeError("OWNERSHIP_MISMATCH")
    return root, marker


def run(command, cwd, log, input_json=None, env=None, timeout=850, preexec_fn=None):
    with Path(log).open("a", encoding="utf-8") as stream:
        proc = subprocess.run([str(v) for v in command], cwd=cwd, stdout=stream, stderr=stream,
            input=json.dumps(input_json) if input_json is not None else None, text=True, encoding="utf-8",
            env=env, timeout=timeout, preexec_fn=preexec_fn)
    if proc.returncode:
        raise RuntimeError("ACTION_FAILED")


def source_digest():
    files = []
    for folder in (REPO / "apps/smart_helpdesk", REPO / "apps/shd_platform"):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and ".egg-info" not in str(path) and "public/console/" not in path.as_posix():
                files.append([path.relative_to(REPO).as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()])
    return hashlib.sha256(json.dumps(files, separators=(",", ":")).encode()).hexdigest()


def ensure_site_key(config, path):
    """Bootstrap a missing key before backends become read-only. Never rotate it."""
    if config.get("encryption_key"): return False
    import frappe
    from cryptography.fernet import Fernet
    if frappe.db.sql("SELECT COUNT(*) FROM `__Auth` WHERE encrypted=1")[0][0]:
        raise RuntimeError("ENCRYPTION_KEY_RECOVERY_REQUIRED")
    config["encryption_key"] = Fernet.generate_key().decode()
    atomic_json(path, config, 0o640)
    frappe.conf.encryption_key = config["encryption_key"]
    return True
