"""Append only this synthetic run's loopback names. Called by WSL root."""
import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--run-id", required=True)
args = parser.parse_args()
if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,23}", args.run_id):
    raise SystemExit("Run ID must contain 1-24 lowercase ASCII letters/digits/hyphens")
path = Path("/etc/hosts")
text = path.read_text()
for label in ("ais", "bms"):
    host = f"shd-test.p1-{args.run_id}-{label}.localhost"
    existing = [line.split("#")[0].split() for line in text.splitlines() if line.split("#")[0].strip()]
    matches = [parts[0] for parts in existing if host in parts[1:]]
    if matches and any(address != "127.0.0.1" for address in matches):
        raise SystemExit("Hostname already maps elsewhere; select a new run ID")
    if not matches:
        text += f"\n127.0.0.1 {host} # shd-p1-{args.run_id}\n"
path.write_text(text)
print("Synthetic loopback hostname entries verified")
