"""Additional live ingress, pause/resume, cache and listener controls."""
import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import frappe

from pool import owned, write, ports
from verify import check, connect, login


def main(run_id, evidence):
    root = owned(run_id)
    meta = json.loads((root / "owner.json").read_text())
    evidence.mkdir(parents=True, exist_ok=True)
    results = []
    started = datetime.now(timezone.utc).isoformat()
    clients = []
    for site in meta["sites"]:
        base = "https://" + site + f":{ports(root)['tls']}"
        client = login(base, meta["password"], root / "tls/ca.crt", "manager@p1.example.invalid")
        clients.append((client, base))
        connect(root, site)
        cached = frappe.cache.get_value("p1-shared-cache")
        check(results, "P1-T3-cache-" + site, bool(cached) and cached["site"] == site,
              "Shared logical cache key retains own site state", {"site": cached.get("site") if cached else None})
        bad = client.get(base + "/socket.io/?EIO=4&transport=polling", headers={"Origin": "https://unknown.invalid"})
        good = client.get(base + "/socket.io/?EIO=4&transport=polling", headers={"Origin": base})
        native_poll = client.get(base + "/socket.io/?EIO=4&transport=polling")
        check(results, "P1-T1-origin-" + site, bad.status_code == 403 and good.status_code == 200 and native_poll.status_code == 200,
              "Both native same-origin polling and explicit origin work; foreign origin denied",
              {"bad": bad.status_code, "good": good.status_code, "native_no_origin": native_poll.status_code})
    path = root / "sites" / meta["sites"][0] / "site_config.json"
    config = json.loads(path.read_text())
    original = config.get("shd_tenant_paused", False)
    config["shd_tenant_paused"] = True
    write(path, config)
    try:
        paused = clients[0][0].get(clients[0][1] + "/api/method/frappe.auth.get_logged_user")
        active = clients[1][0].get(clients[1][1] + "/api/method/frappe.auth.get_logged_user")
        check(results, "P1-T4-http-pause", paused.status_code == 403 and active.status_code == 200,
              "Paused A denies HTTP admission while B works", {"A": paused.status_code, "B": active.status_code})
    finally:
        config["shd_tenant_paused"] = original
        write(path, config)
    resumed = clients[0][0].get(clients[0][1] + "/api/method/frappe.auth.get_logged_user")
    check(results, "P1-T4-http-resume", resumed.status_code == 200, "A resumes on its existing session", resumed.status_code)
    clients[0][0].post(clients[0][1] + "/api/method/logout")
    logged_out = clients[0][0].get(clients[0][1] + "/api/method/frappe.auth.get_logged_user")
    other = clients[1][0].get(clients[1][1] + "/api/method/frappe.auth.get_logged_user")
    check(results, "P1-T1-explicit-logout", logged_out.status_code in (401,403) and other.status_code == 200,
          "A logged out; B remains authenticated", {"A": logged_out.status_code, "B": other.status_code})
    for process in ("web", "realtime"):
        pid = int((root / (process + ".pid")).read_text())
        fds = []
        for path in Path(f"/proc/{pid}/fd").iterdir():
            try:
                fds.append(os.readlink(path))
            except FileNotFoundError:
                pass
        inodes = {fd[8:-1] for fd in fds if fd.startswith("socket:[")}
        listeners = []
        for table in ("/proc/net/tcp", "/proc/net/tcp6"):
            for row in Path(table).read_text().splitlines()[1:]:
                columns = row.split()
                if columns[3] == "0A" and columns[9] in inodes:
                    listeners.append(columns[1])
        check(results, "P1-T1-no-direct-tcp-" + process, not listeners and (root / (process + ".sock")).exists(),
              "Actual server process exposes Unix socket and zero TCP listeners", {"tcp_listeners": listeners})
    untrusted = subprocess.run(["curl", "--unix-socket", str(root / "web.sock"), "-s",
                               "-o", "/dev/null", "-w", "%{http_code}", "-H", "Host: " + meta["sites"][0],
                               "http://localhost/api/method/frappe.auth.get_logged_user"],
                              capture_output=True, text=True, check=True)
    check(results, "P1-T1-direct-untrusted-socket", untrusted.stdout == "403",
          "Even local direct web socket without trusted header is rejected", untrusted.stdout)
    state = json.loads((root / "scheduler-state.json").read_text())
    check(results, "P1-T4-periodic-scheduler", {s["site"] for s in state["sites"]} == set(meta["sites"]),
          "Live shared scheduler is restricted to both registered sites", state)
    frappe.destroy()
    write(evidence / "result.json", {"run_id": evidence.name, "started_at": started,
          "finished_at": datetime.now(timezone.utc).isoformat(), "task_ids": ["P1"], "layer": "http/native/network",
          "code_ref": {"base_sha": meta["base_sha"], "dirty": True}, "environment": {"sites": meta["sites"]},
          "commands": [{"command": "boundary_checks.py --run-id " + run_id, "exit_code": 0}],
          "results": results, "limitations": ["Local trusted host operator can access owned Unix sockets; tenant clients use ingress."],
          "overall_status": "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"})

    if any(item["status"] == "FAIL" for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args()
    main(args.run_id, args.evidence.resolve())
