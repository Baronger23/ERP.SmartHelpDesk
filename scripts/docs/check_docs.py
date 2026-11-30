"""Check the maintained documentation structure. No network or runtime claims."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
STATUSES = {"Active", "Reference", "Archived", "Redirect"}
LINK = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+\"[^\"]*\")?\)")


def inside(root, value):
    path = (root / value).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"path escapes repository: {value}")
    return path


def local_links(text):
    # Fenced examples may describe nonexistent paths and are not navigation.
    text = re.sub(r"^```[^\n]*\n.*?^```[^\n]*$", "", text, flags=re.M | re.S)
    for match in LINK.finditer(text):
        target = match.group(1).strip("<>")
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        yield unquote(parsed.path)


def validate(root):
    root = root.resolve()
    errors = []
    manifest_file = root / "docs/manifest.json"
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"manifest: {error}"], 0
    if not isinstance(manifest, dict):
        return ["manifest must be an object"], 0
    if manifest.get("schema_version") != 1:
        errors.append("unsupported manifest schema_version")
    entries = manifest.get("documents", [])
    if not isinstance(entries, list) or not entries:
        return errors + ["documents must be a non-empty array"], 0
    for field in ("managed_roots", "authorities"):
        if not isinstance(manifest.get(field), list) or not manifest[field]:
            return errors + [f"{field} must be a non-empty array"], 0
    by_path, ids = {}, set()
    checked = 0
    for entry in entries:
        if not isinstance(entry, dict) or not all(
            isinstance(entry.get(k), str) and entry[k] for k in ("id", "path", "kind", "status", "scope")
        ):
            errors.append(f"invalid document entry: {entry!r}")
            continue
        name = entry["path"]
        if entry["id"] in ids:
            errors.append(f"duplicate document id: {entry['id']}")
        ids.add(entry["id"])
        try:
            path = inside(root, name)
        except (ValueError, TypeError) as error:
            errors.append(str(error))
            continue
        normalized = path.relative_to(root).as_posix()
        if normalized != name:
            errors.append(f"use normalized repository-relative path: {name}")
        if normalized in by_path:
            errors.append(f"duplicate document path: {normalized}")
        by_path[normalized] = entry
        if entry["status"] not in STATUSES:
            errors.append(f"invalid status: {name}: {entry['status']}")
        if not path.is_file():
            errors.append(f"missing document: {name}")
            continue
        if not entry.get("managed", True):
            continue  # Adopted legacy documents: existence only, no bulk rewrite.
        checked += 1
        text = path.read_text(encoding="utf-8")
        if entry["kind"] != "agent" and f"Status: {entry['status']}" not in "\n".join(text.splitlines()[:12]):
            errors.append(f"missing/mismatched status header: {name}")
        for link in local_links(text):
            try:
                target = inside(root, path.parent / link)
            except ValueError as error:
                errors.append(f"{name}: {error}")
                continue
            if not target.exists():
                errors.append(f"broken local link: {name} -> {link}")
        if entry["status"] == "Redirect":
            target = entry.get("target")
            if not target:
                errors.append(f"redirect missing target: {name}")
            else:
                try:
                    expected = inside(root, target)
                    actual = {(path.parent / p).resolve() for p in local_links(text)}
                    if expected not in actual:
                        errors.append(f"redirect does not link target: {name}")
                except (ValueError, TypeError) as error:
                    errors.append(str(error))

    for name, entry in by_path.items():
        if entry["status"] == "Redirect":
            target = by_path.get(entry.get("target"))
            if not target or target["status"] in {"Redirect", "Archived"}:
                errors.append(f"redirect must point directly to maintained document: {name}")
        if entry["status"] == "Archived":
            replacement = by_path.get(entry.get("replaced_by"))
            if not replacement or replacement["status"] not in {"Active", "Reference"}:
                errors.append(f"archive missing maintained replacement: {name}")

    topics = set()
    for authority in manifest.get("authorities", []):
        if not isinstance(authority, dict) or not all(
            isinstance(authority.get(k), str) and authority[k] for k in ("topic", "path")
        ):
            errors.append("invalid authority entry")
            continue
        topic, name = authority.get("topic"), authority.get("path")
        if not topic or topic in topics:
            errors.append(f"missing/duplicate authority topic: {topic}")
        topics.add(topic)
        entry = by_path.get(name)
        if not entry or entry["status"] != "Active":
            errors.append(f"authority must be an Active registered document: {topic} -> {name}")
    for folder in manifest.get("managed_roots", []):
        try:
            directory = inside(root, folder)
        except (TypeError, ValueError) as error:
            errors.append(str(error))
            continue
        if not directory.is_dir():
            errors.append(f"missing managed root: {folder}")
            continue
        for path in directory.rglob("*.md"):
            if path.relative_to(root).as_posix() not in by_path:
                errors.append(f"unregistered maintained document: {path.relative_to(root).as_posix()}")

    return errors, checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    errors, checked = validate(args.root)
    if errors:
        for error in errors:
            print("ERROR:", error, file=sys.stderr)
        return 1
    print(f"Documentation checks passed: {checked} managed documents; manifest, local paths, authorities and redirects valid.")
    print("Scope: adopted legacy files checked for existence only; no remote URL, heading-anchor or runtime verification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
