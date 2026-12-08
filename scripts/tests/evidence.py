"""Identify the exact dirty app and harness used by an isolated test run."""
import hashlib
from pathlib import Path
import re
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[2]


def code_reference(app_path):
    app_path = Path(app_path).resolve()
    git_command = ["git", "-c", "safe.directory=" + str(ROOT)]
    worktree = ROOT / ".git"
    windows_git = shutil.which("git.exe")
    # Git for Windows writes absolute drive paths to linked worktrees. Git
    # running under WSL cannot resolve that metadata with Linux paths.
    if windows_git and worktree.is_file() and re.match(
        r"gitdir: [A-Za-z]:[/\\]", worktree.read_text(encoding="utf-8")
    ):
        git_command = [windows_git]

    def git(*args):
        process = subprocess.run([*git_command, *args], cwd=ROOT,
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if process.returncode:
            raise RuntimeError("Cannot identify repository source for evidence: " + process.stderr[-500:])
        return process.stdout.strip()
    manifest = {}
    for path in sorted(app_path.rglob("*")):
        if path.is_file() and path.suffix in {".py", ".json", ".js", ".toml", ".txt"} and not any(
            p in {"__pycache__", "node_modules", ".git"} or p.endswith(".egg-info") for p in path.parts
        ):
            manifest[path.relative_to(app_path).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    digest = hashlib.sha256()
    for name, value in sorted(manifest.items()):
        digest.update(name.encode())
        digest.update(value.encode())
    return {"base_sha": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"),
            "dirty": bool(git("status", "--porcelain")), "app_source_sha256": digest.hexdigest(),
            "app_path": str(app_path), "file_sha256": manifest,
            "harness_sha256": hashlib.sha256(Path(__file__).with_name("run_bench_checks.py").read_bytes()).hexdigest()}
