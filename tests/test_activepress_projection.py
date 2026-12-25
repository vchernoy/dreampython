"""Committed generated pages are a reproducible, code-preserving projection."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tools.preview_activepress import ROOT


class Projection(unittest.TestCase):
    def test_committed_projection_current(self) -> None:
        subprocess.run([sys.executable, "-B", str(ROOT / "tools/sync_activepress.py"), "--check"],
                       cwd=ROOT, check=True)

    def test_chapter_names_mount_and_order(self) -> None:
        en = ROOT / "content/sites/dream-python"
        ru = ROOT / "content/sites/dream-python-ru"
        english = json.loads((en / "site.yaml").read_text(encoding="utf-8"))
        russian = json.loads((ru / "site.yaml").read_text(encoding="utf-8"))
        names = [item["page"] for item in english["navigation"]]
        self.assertEqual(names, [item["page"] for item in russian["navigation"]])
        self.assertEqual(russian["mount"], "dream-python/ru")
        self.assertEqual(russian["mountTranslations"], names[1:])
        for directory, base in ((en, "/s/dream-python"), (ru, "/s/dream-python/ru")):
            self.assertEqual(set(names), {p.stem for p in (directory / "pages").glob("*.mdx")})
            index = (directory / "pages/index.mdx").read_text(encoding="utf-8")
            for name in names[1:]:
                self.assertIn(f"]({base}/{name})", index)


if __name__ == "__main__":
    unittest.main()
