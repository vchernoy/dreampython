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

    def test_external_canonical_for_every_public_page(self) -> None:
        origin = "https://dreampython.vchernoy.xyz"
        seen: set[str] = set()
        for site, language, folder, readme in (
            ("dream-python", "en", "docs_en", "README_EN.html"),
            ("dream-python-ru", "ru", "docs", "README_RU.html"),
        ):
            directory = ROOT / "content/sites" / site
            meta = json.loads((directory / "site.yaml").read_text(encoding="utf-8"))
            self.assertEqual(meta["visibility"], "public")
            self.assertEqual(meta["language"], language)
            expected = {"index": {"canonical": f"{origin}/{readme}"}}
            for chapter in (ROOT / folder).glob("*.md"):
                slug = chapter.stem.replace("_", "-")
                expected[slug] = {"canonical": f"{origin}/{folder}/{chapter.stem}.html"}
            self.assertEqual(meta["pages"], expected)
            self.assertEqual(set(expected), {p.stem for p in (directory / "pages").glob("*.mdx")})
            # Original underscores and language directory are significant.
            self.assertEqual(meta["pages"]["string-internals"]["canonical"],
                             f"{origin}/{folder}/string_internals.html")
            seen.update(page["canonical"] for page in expected.values())
        self.assertEqual(len(seen), 34)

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
