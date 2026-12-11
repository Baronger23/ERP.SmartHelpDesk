"""Domain validation must fail before any services or database are touched."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(REPO / "infra/deploy"), str(REPO / "infra/provisioning-executor")]
import platform_local


class ShowcaseDomains(unittest.TestCase):
    def test_rejects_external_and_malformed_names_without_creating_runtime(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(platform_local.os,"geteuid",return_value=1000), patch.object(Path,"home",return_value=Path(temporary)):
            for suffix,label in [("example.com","console"),("../bad.localhost","console"),
                                 ("bad..localhost","console"),("ok.localhost","../console"),
                                 ("ok.localhost","a;whoami"),("*.localhost","console"),
                                 ("-bad.localhost","console"),("a"*64+".localhost","console")]:
                with self.subTest(suffix=suffix,label=label), self.assertRaises(ValueError):
                    platform_local.setup("guard",suffix,label)
            self.assertFalse((Path(temporary)/".local/share/shd-platform").exists())

    def test_existing_domain_cannot_be_renamed_and_default_still_reuses(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(platform_local.os,"geteuid",return_value=1000), patch.object(Path,"home",return_value=Path(temporary)):
            root=Path(temporary)/".local/share/shd-platform/guard"
            root.mkdir(parents=True)
            marker={"root":str(root),"operator_home":temporary,"run_id":"guard","repo":str(REPO),
                    "domain_suffix":"p2-guard.localhost","control_site":"platform.p2-guard.localhost","setup_complete":True}
            path=root/"owner.json"
            path.write_text(json.dumps(marker))
            before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,"immutable"):
                platform_local.setup("guard","smarthelpdesk.localhost","console")
            self.assertEqual(before,path.read_bytes())
            self.assertEqual(root,platform_local.setup("guard"))
            self.assertEqual(root,platform_local.setup("guard","p2-guard.localhost","platform"))


if __name__=="__main__":
    unittest.main()
