"""Behavior checks for documentation rules, using disposable repositories."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[1] / "docs/check_docs.py"
spec = importlib.util.spec_from_file_location("docs_checker", CHECKER)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class DocumentationChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="shd-docs-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "docs/product").mkdir(parents=True)
        self.write("docs/product/baseline.md", "# Scope\n\nStatus: Active\n")
        self.manifest = {"schema_version": 1, "managed_roots": ["docs/product"],
                         "documents": [{"id": "scope", "path": "docs/product/baseline.md",
                         "kind": "scope", "status": "Active", "scope": "product"}],
                         "authorities": [{"topic": "scope", "path": "docs/product/baseline.md"}]}

    def write(self, path, content):
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")

    def errors(self):
        self.write("docs/manifest.json", json.dumps(self.manifest))
        return checker.validate(self.root)[0]

    def test_valid_document_and_anchor_only_or_remote_links(self):
        self.write("docs/product/baseline.md", "# Scope\n\nStatus: Active\n[local](#scope) [web](https://example.invalid/missing)\n")
        self.assertEqual([], self.errors())

    def test_broken_navigation_is_rejected(self):
        self.write("docs/product/baseline.md", "# Scope\n\nStatus: Active\n[missing](missing.md#section)\n")
        self.assertTrue(any("broken local link" in e for e in self.errors()))

    def test_new_scattered_document_requires_registration(self):
        self.write("docs/product/another-final.md", "# Another copy\n")
        self.assertTrue(any("unregistered" in e for e in self.errors()))

    def test_duplicate_ids_and_authorities_are_rejected(self):
        self.manifest["documents"].append(dict(self.manifest["documents"][0]))
        self.manifest["authorities"].append(dict(self.manifest["authorities"][0]))
        errors = self.errors()
        self.assertTrue(any("duplicate document id" in e for e in errors))
        self.assertTrue(any("duplicate authority topic" in e for e in errors))

    def test_redirect_chain_and_stale_authority_are_rejected(self):
        for name, target in (("a", "b"), ("b", "baseline")):
            self.write(f"docs/product/{name}.md", f"# Moved\n\nStatus: Redirect\n[go]({target}.md)\n")
            self.manifest["documents"].append({"id": name, "path": f"docs/product/{name}.md",
                "kind": "redirect", "status": "Redirect", "scope": "product",
                "target": f"docs/product/{target}.md"})
        self.manifest["authorities"][0]["path"] = "docs/product/a.md"
        errors = self.errors()
        self.assertTrue(any("point directly" in e for e in errors))
        self.assertTrue(any("authority must be" in e for e in errors))

    def test_path_outside_repository_is_rejected(self):
        self.manifest["documents"][0]["path"] = "../private.md"
        self.assertTrue(any("escapes repository" in e for e in self.errors()))

    def test_wrong_status_header_is_rejected(self):
        self.write("docs/product/baseline.md", "# Scope\n\nStatus: Archived\n")
        self.assertTrue(any("status header" in e for e in self.errors()))

    def test_empty_or_malformed_manifest_cannot_report_success(self):
        self.manifest["documents"] = []
        self.assertTrue(self.errors())
        self.manifest["documents"] = [{"id": "scope", "path": 42, "kind": "scope",
            "status": "Active", "scope": "product"}]
        self.assertTrue(any("invalid document" in e for e in self.errors()))

    def test_fenced_example_is_not_a_navigation_link(self):
        self.write("docs/product/baseline.md", "# Scope\n\nStatus: Active\n```md\n[example](missing.md)\n```\n")
        self.assertEqual([], self.errors())


if __name__ == "__main__":
    unittest.main()
