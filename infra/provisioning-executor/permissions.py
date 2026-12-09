"""Private local UID separation. Never follows Bench/source symlinks."""
import ctypes
import grp
import hashlib
import os
import pwd
import subprocess
from pathlib import Path

from localio import atomic_json, owned


def account(name, groups):
    try:
        pwd.getpwnam(name)
    except KeyError:
        subprocess.run(["useradd", "--system", "--no-create-home", "--gid", groups[0], "--shell", "/usr/sbin/nologin", name], check=True)
    subprocess.run(["usermod", "-g", groups[0], "-G", ",".join(groups), name], check=True)
    return pwd.getpwnam(name).pw_uid


def group(name):
    try: return grp.getgrnam(name).gr_gid
    except KeyError:
        subprocess.run(["groupadd", "--system", name], check=True)
        return grp.getgrnam(name).gr_gid


def traverse_home(home, uids):
    # Add only execute/traversal for the four runtime identities. Preserve the
    # operator's home mode and existing ACL, and do not grant directory listing.
    lib = ctypes.CDLL("libacl.so.1", use_errno=True)
    lib.acl_get_file.restype = ctypes.c_void_p
    lib.acl_get_file.argtypes = [ctypes.c_char_p, ctypes.c_int]
    lib.acl_to_text.restype = ctypes.c_void_p
    lib.acl_to_text.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    lib.acl_from_text.restype = ctypes.c_void_p
    lib.acl_from_text.argtypes = [ctypes.c_char_p]
    lib.acl_calc_mask.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
    lib.acl_set_file.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
    lib.acl_free.argtypes = [ctypes.c_void_p]
    acl = lib.acl_get_file(str(home).encode(), 0x8000)
    if not acl: raise OSError(ctypes.get_errno(), "Read home ACL")
    text = lib.acl_to_text(acl, None)
    original = ctypes.string_at(text).decode()
    lib.acl_free(text); lib.acl_free(acl)
    qualifiers = {str(uid) for uid in uids} | {pwd.getpwuid(uid).pw_name for uid in uids}
    lines = [line for line in original.splitlines() if not (line.startswith("user:") and line.split(":")[1] in qualifiers)]
    lines += [f"user:{uid}:--x" for uid in uids]
    acl = ctypes.c_void_p(lib.acl_from_text(("\n".join(lines) + "\n").encode()))
    try:
        if lib.acl_calc_mask(ctypes.byref(acl)) or lib.acl_set_file(str(home).encode(), 0x8000, acl):
            raise OSError(ctypes.get_errno(), "Set home traversal ACL")
    finally: lib.acl_free(acl)


def set_path(path, uid, gid, mode):
    path = Path(path)
    if path.is_symlink(): return
    if os.geteuid() and path.stat().st_uid != os.geteuid(): return
    os.chown(path, uid, gid)
    os.chmod(path, mode)


def tree(path, uid, gid, directory=0o750, file=0o640):
    path = Path(path)
    for current, dirs, files in os.walk(path, followlinks=False):
        set_path(current, uid, gid, directory)
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in files: set_path(Path(current) / name, uid, gid, file)


def site_permissions(root, site):
    """Executor owns policy; Data web/RQ can write only site working folders."""
    root, marker = owned(root)
    if not marker.get("identities"): return
    uid = pwd.getpwnam(marker["identities"]["executor"]).pw_uid
    gid = grp.getgrnam(marker["groups"]["data"]).gr_gid
    path = root / "data/sites" / site
    if path.is_symlink() or path.resolve().parent != root / "data/sites": raise RuntimeError("OWNERSHIP_MISMATCH")
    tree(path, uid, gid)
    for folder in ("private", "public", "logs", "locks"):
        if (path / folder).exists(): tree(path / folder, uid, gid, 0o2770, 0o660)


def harden(root):
    if os.geteuid() != 0: raise RuntimeError("Root operator required for UID separation")
    root, marker = owned(root)
    # Require all coordinated services stopped before changing credentials/UIDs.
    for pidfile in root.glob("*.pid"):
        pid = pidfile.read_text().strip()
        if pid and Path(f"/proc/{pid}/cwd").exists(): raise RuntimeError("Stop owned runtime before hardening")
    suffix = hashlib.sha256(marker["run_id"].encode()).hexdigest()[:10]
    groups = marker.get("groups") or {key: "shdp2" + suffix + key for key in ("control", "data", "provision")}
    gids = {key: group(value) for key, value in groups.items()}
    identities = marker.get("identities") or {key: "shdp2" + suffix + key for key in ("control", "data", "worker", "executor")}
    membership = {"control": [groups["control"]], "data": [groups["data"]],
        "worker": [groups["control"], groups["provision"]],
        "executor": list(groups.values())}
    uids = {key: account(value, membership[key]) for key, value in identities.items()}
    traverse_home(marker["operator_home"], list(uids.values()))
    marker.update(identities=identities, groups=groups)
    atomic_json(root / "owner.json", marker, 0o644)
    set_path(root, marker["operator_uid"], marker["operator_uid"], 0o711)
    for path in root.iterdir():
        if path.is_file() and not path.is_symlink() and path.name != "owner.json" and path.suffix != ".pid":
            set_path(path, uids["executor"], gids["provision"], 0o600)
    for folder in ("operator",): tree(root / folder, marker["operator_uid"], marker["operator_uid"], 0o700, 0o600)
    for folder in ("logs", "registry", "tls"):
        tree(root / folder, uids["executor"], gids["provision"], 0o700, 0o600)
    set_path(root / "tls", uids["executor"], gids["provision"], 0o755)
    set_path(root / "tls/ca.crt", uids["executor"], gids["provision"], 0o644)
    tree(root / "worker", uids["executor"], gids["provision"], 0o750, 0o640)
    tree(root / "broker", uids["executor"], gids["provision"], 0o700, 0o600)
    set_path(root / "broker", uids["executor"], gids["provision"], 0o750)
    for plane in ("control", "data"):
        bench, gid = root / plane, gids[plane]
        tree(bench, uids["executor"], gid)
        for folder in ("logs", "run", "redis"):
            (bench / folder).mkdir(exist_ok=True)
            tree(bench / folder, uids[plane], gid, 0o2770, 0o660)
        (bench / "config").mkdir(exist_ok=True)
        if plane == "control":
            site = bench / "sites" / marker["control_site"]
            for folder in ("logs", "locks", "private", "public"):
                tree(site / folder, uids["executor"], gid, 0o2770, 0o660)
        else:
            for site in (bench / "sites").glob("*.localhost"):
                site_permissions(root, site.name)
    homes = root / "homes"
    homes.mkdir(exist_ok=True); os.chmod(homes, 0o711)
    for key, uid in uids.items():
        (homes / key).mkdir(exist_ok=True)
        set_path(homes / key, uid, pwd.getpwnam(identities[key]).pw_gid, 0o700)
    atomic_json(root / "operator/uid-separation.json", {"identities": identities, "groups": groups}, 0o600)
    os.chown(root / "operator/uid-separation.json", marker["operator_uid"], marker["operator_uid"])
    return marker
