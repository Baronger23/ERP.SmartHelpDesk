"""Refresh content-addressed asset URLs only for C workspace/detail loaders.

Run after editing C assets, then clear Frappe site cache and use Desk Ctrl+Shift+R.
Frappe v16 detects asset type using the final suffix, so keep .js/.css in v.
"""
import hashlib
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
app = root / "apps/smart_helpdesk/smart_helpdesk"
public = app / "public"
assets = ["js/c_ui.js", "js/c_reconciliation.js", "css/delivery.css", "js/custody_detail.js", "js/demand_detail.js",
          "js/finance_detail.js", "js/c_records.js", "js/delivery.js"]


def refresh(path, references):
    original = path.read_text(encoding="utf-8")
    text = original
    for asset in references:
        digest = hashlib.sha256((public / asset).read_bytes()).hexdigest()[:12]
        suffix = Path(asset).suffix
        prefix = "/assets/smart_helpdesk/" + asset
        text = re.sub(re.escape(prefix) + r"\?v=[^']+", prefix + "?v=c-ux-" + digest + suffix, text)
    if text != original:
        path.write_text(text, encoding="utf-8")
        print(path.relative_to(root))


if __name__ == "__main__":
    refresh(public / "js/operations.js", assets)
    for page in ["shd_materials", "shd_purchasing", "shd_finance", "shd_knowledge_catalog"]:
        refresh(app / "smart_helpdesk/page" / page / (page + ".js"), assets + ["js/operations.js"])
