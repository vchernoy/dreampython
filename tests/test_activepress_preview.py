"""Test deterministic, code-preserving generation without contacting a platform."""
from pathlib import Path
import json
import tempfile
import unittest

from tools.preview_activepress import build_preview, PYTHON_FENCE, ROOT


class LocalPreview(unittest.TestCase):
    def test_two_language_preview(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            first = Path(temporary) / "first"
            second = Path(temporary) / "second"
            build_preview(first)
            build_preview(second)
            expected = sorted(p.relative_to(first) for p in first.rglob("*") if p.is_file())
            self.assertEqual(len(expected), 37)  # 34 pages + 2 site metadata + local config
            for path in expected:
                self.assertEqual((first/path).read_bytes(), (second/path).read_bytes())
            for site, folder in (("dream-python", "docs_en"), ("dream-python-ru", "docs")):
                directory = first / "content/sites" / site
                meta = json.loads((directory/"site.yaml").read_text())
                self.assertEqual(len(meta["navigation"]), 17)
                for chapter in sorted((ROOT/folder).glob("*.md")):
                    source = chapter.read_text()
                    actual = (directory/"pages"/(chapter.stem.replace("_","-")+".mdx")).read_text()
                    self.assertEqual(PYTHON_FENCE.findall(source), PYTHON_FENCE.findall(actual))
                self.assertIn("k &lt;&lt; n", (directory/"pages/leetcode-239.mdx").read_text())
                self.assertIn(r"\$500,000", (directory/"pages/mortgage-calculator.mdx").read_text())
                self.assertIn("https://github.com/vchernoy/dreampython/blob/main/string_internals/tstr.py",
                              (directory/"pages/string-internals.mdx").read_text())
            with self.assertRaises(FileExistsError):
                build_preview(first)
            # No write can target the canonical repository.
            with self.assertRaises(ValueError):
                build_preview(ROOT/"content")


if __name__ == "__main__":
    unittest.main()
