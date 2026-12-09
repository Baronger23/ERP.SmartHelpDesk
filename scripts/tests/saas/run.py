"""Reproduce the P0/P1 non-browser acceptance on an owned local pool."""
import argparse
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from pool import REPO, SOURCE, owned, setup, ports, start

parser = argparse.ArgumentParser()
parser.add_argument("--run-id", required=True)
parser.add_argument("--existing", action="store_true")
parser.add_argument("--port-offset", type=int, default=0)
args = parser.parse_args()
for executable in ("bench", "nginx", "redis-server", "openssl", "node"):
    if not shutil.which(executable):
        raise SystemExit("Missing prerequisite: " + executable)
if not (Path.home() / ".dbpass").is_file():
    raise SystemExit("Missing private MariaDB root password file ~/.dbpass")
if not args.existing:
    setup(args.run_id, args.port_offset)
root = owned(args.run_id)
start(root)
reports = REPO / "docs/evidence/runs"
group = datetime.now(timezone.utc).strftime("%Y-%m-%d-p1-%H%M%S-%f")
regression_site = f"shd-test.p1-{args.run_id}-regression.localhost"
if (root / "sites" / regression_site).exists():
    regression_site = f"shd-test.p1-{args.run_id}-regression-{datetime.now(timezone.utc):%H%M%S%f}.localhost"
commands = [
    [SOURCE / "env/bin/python", REPO / "scripts/tests/run_bench_checks.py", "--bench", root,
     "--site", regression_site, "--port", str(ports(root)["regression"]), "--delivery",
     "--output", reports / f"{group}-regression/business_validation.json"],
]
for module in ("verify", "operations", "transport", "boundary_checks", "readiness"):
    commands.append([SOURCE / "env/bin/python", Path(__file__).with_name(module + ".py"),
                     "--run-id", args.run_id, "--evidence", reports / f"{group}-{module}"])
for command in commands:
    subprocess.run([str(v) for v in command], cwd=REPO, check=True)
print("Runtime evidence written. Complete browser acceptance using browser.py on Windows.")
