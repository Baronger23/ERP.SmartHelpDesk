"""Read-only final source/reference/credential audit of an owned local pool."""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "infra/provisioning-executor"))
from localio import owned

p = argparse.ArgumentParser(); p.add_argument("--runtime", required=True)
p.add_argument("--evidence", type=Path, required=True)
p.add_argument("--label", choices=("final", "post-rotation")); args = p.parse_args()
root, marker = owned(args.runtime)
if os.geteuid() != 0 or not marker["synthetic"]: raise RuntimeError("Owned synthetic root audit required")
args.evidence.mkdir(parents=True, exist_ok=True)
suffix = "-" + args.label if args.label else ""
target = args.evidence / ("credential-scan" + suffix + ".json")
if target.exists(): raise RuntimeError("Preserve previous audit; use a new run")
values = set()
def collect(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str) and any(term in key.lower() for term in ("password", "secret", "encryption_key", "api_key")) and len(item) >= 12:
                values.add(item.encode())
            elif isinstance(item, (dict, list)): collect(item)
    elif isinstance(value, list):
        for item in value: collect(item)
for folder in (root / "operator", root / "broker/secrets"):
    for path in folder.glob("*.json"): collect(json.loads(path.read_text()))
for path in [root / "broker/db-broker.json", root / "control/sites" / marker["control_site"] / "site_config.json",
        *list((root / "data/sites").glob("*.localhost/site_config.json"))]:
    collect(json.loads(path.read_text()))
for path in (root / "worker/executor.key", root / "registry/signing.key", root / "tls/site.key"):
    content = path.read_bytes().strip()
    values.update((content, content.hex().encode(), base64.b64encode(content)))
paths = subprocess.run(["git", "-c", "safe.directory=" + str(REPO), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
    cwd=REPO, capture_output=True, check=True).stdout.decode().split("\0")
suffixes = {".py", ".js", ".cjs", ".mjs", ".ts", ".tsx", ".css", ".json", ".md", ".txt", ".toml", ".yml", ".yaml", ".sh", ".ps1", ".html", ".svg", ".xml", ".ini", ".conf", ".template", ".env"}
findings, scanned, total = [], 0, 0
for name in sorted(set(paths)):
    path = REPO / name
    if not name or not path.is_file() or path.suffix.lower() not in suffixes: continue
    data = path.read_bytes(); scanned += 1; total += len(data)
    if any(value in data for value in values): findings.append(name)
report = {"scope": "Git tracked and untracked, non-ignored textual source/evidence/reference files",
    "files_scanned": scanned, "bytes_scanned": total, "private_value_variants": len(values),
    "matched_paths": findings, "status": "PASS" if not findings else "FAIL",
    "limitations": ["Exact matching of known runtime secrets >=12 characters and key encodings; not a general secret detector or OCR of screenshots. Private MCP/operator logs remain outside Git."]}
target.write_text(json.dumps(report, indent=2) + "\n")
reference = json.loads((REPO / "packages/ui/orbit-source.json").read_text())["reference_sha256"]
ref_root = REPO / "docs/ui-reference/orbit-v1.0.0"
changed = [name for name, expected in reference.items() if not (ref_root / name).is_file() or hashlib.sha256((ref_root / name).read_bytes()).hexdigest() != expected]
extras = [path.relative_to(ref_root).as_posix() for path in ref_root.rglob("*") if path.is_file() and path.relative_to(ref_root).as_posix() not in reference]
ref_report = {"files_compared": len(reference), "changed": changed, "extra_files": extras, "status": "PASS" if not changed and not extras else "FAIL"}
(args.evidence / ("orbit-reference-check" + suffix + ".json")).write_text(json.dumps(ref_report, indent=2) + "\n")
sites = []
for path in (root / "broker/resources").glob("*.json"):
    resource = json.loads(path.read_text())
    if not resource.get("binding_id"): continue
    cfg = json.loads((root / "data/sites" / resource["site_key"] / "site_config.json").read_text())
    verified = root / "broker/resources" / (resource["binding_id"] + "-verify-result.json")
    result = json.loads(verified.read_text()) if verified.exists() else {}
    sites.append({"tenant_id": resource["tenant_id"], "site_key": resource["site_key"],
        "db_identity": resource["db_name"], "binding_matches_config": cfg.get("shd_platform_tenant") == resource["tenant_id"],
        "paused": cfg.get("shd_tenant_paused"), "license_state": cfg.get("shd_platform_license_state"),
        "valid_until": cfg.get("shd_platform_valid_until"), "policy_version": cfg.get("shd_platform_policy_version"),
        "ai_disabled": cfg.get("shd_disable_ai"), "latest_verify_counts": result.get("business_counts"),
        "installed_apps_verified": result.get("installed_apps")})
(args.evidence / ("runtime-sites" + suffix + ".json")).write_text(json.dumps(sites, indent=2) + "\n")
if args.label in {"final", "post-rotation"}:
    prefixes = ("apps/shd_platform/", "apps/smart_helpdesk/", "frontends/", "packages/", "infra/provisioning-executor/", "scripts/tests/saas/")
    specific = {"package.json", "package-lock.json", "infra/deploy/platform_local.py", ".github/workflows/platform-checks.yml"}
    source = {name: hashlib.sha256((REPO / name).read_bytes()).hexdigest() for name in sorted(set(paths))
        if name and (name.startswith(prefixes) or name in specific) and (REPO / name).is_file()}
    bundle_root = REPO / "apps/shd_platform/shd_platform/public/console"
    bundle = {path.relative_to(REPO).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in bundle_root.rglob("*") if path.is_file()}
    upstream = {}
    for app in ("frappe", "erpnext"):
        directory = (Path(marker["source_bench"]) / "apps" / app).resolve()
        head = subprocess.run(["git", "-c", "safe.directory=" + str(directory), "rev-parse", "HEAD"], cwd=directory, capture_output=True, check=True).stdout.decode().strip()
        upstream[app] = {"head": head}
    manifest = {"source_sha256": source, "generated_bundle_sha256": bundle, "upstream": upstream,
        "source_set_digest": hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest(),
        "runtime_release_pin": marker.get("release_digest"),
        "limitation": "Shared-source synthetic pool; fingerprint is not an immutable image or proof of a fleet compatibility window."}
    name = "source-manifest-post-rotation.json" if args.label == "post-rotation" else "source-manifest.json"
    (args.evidence / name).write_text(json.dumps(manifest, indent=2) + "\n")
    changes = subprocess.run(["git", "-c", "safe.directory=" + str(REPO), "diff", "--name-only"], cwd=REPO, capture_output=True, check=True).stdout.decode().splitlines()
    name = "changed-files-post-rotation.json" if args.label == "post-rotation" else "changed-files.json"
    (args.evidence / name).write_text(json.dumps({"tracked_dirty": changes,
        "platform_source_set": sorted(source), "note": "Tracked dirty also contains preserved pre-existing user work; see protected-files evidence."}, indent=2) + "\n")
print(json.dumps({"credential_scan": report["status"], "files": scanned, "matched_paths": findings,
    "orbit_reference": ref_report["status"], "reference_files": len(reference)}))
raise SystemExit(int(bool(findings or changed or extras)))
