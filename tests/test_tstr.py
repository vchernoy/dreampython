"""Compare TStr and each documented join variant with native strings."""
from collections.abc import Iterable, Iterator
import itertools
from pathlib import Path
import re
import textwrap
import unittest

from string_internals.tstr import TStr

ROOT = Path(__file__).resolve().parents[1]
STRINGS = [
    "".join(chars)
    for length in range(4)
    for chars in itertools.product("aб", repeat=length)
]


def documented_classes() -> Iterator[tuple[str, type]]:
    for folder in ("docs", "docs_en"):
        text = (ROOT / folder / "string_internals.md").read_text(encoding="utf-8")
        code = [
            textwrap.dedent(match.group(1))
            for match in re.finditer(r"^```py[ \t]*\n(.*?)^```[ \t]*$", text, re.M | re.S)
        ]
        source = next(block for block in reversed(code) if block.startswith("class TStr:"))
        joins = [block for block in code if block.startswith("def join(")]
        if len(joins) != 3:
            raise AssertionError(f"{folder}: expected 3 join variants, got {len(joins)}")
        for index, join in enumerate(joins):
            namespace = {"Iterable": Iterable, "Iterator": Iterator, "itertools": itertools}
            exec(source + "\n" + textwrap.indent(join, "    "), namespace)
            yield f"{folder}-{index + 1}", namespace["TStr"]


class TStrTests(unittest.TestCase):
    def check_class(self, cls: type) -> None:
        for value in STRINGS:
            s = cls(value)
            self.assertEqual(str(s), value)
            self.assertEqual(len(s), len(value))
            self.assertFalse(s == value)
            self.assertFalse(s == None)
            self.assertEqual(hash(s), hash(cls(value)))
            self.assertEqual({s: 1}[cls(value)], 1)
            for index in (-1, 0, 1):
                if -len(value) <= index < len(value):
                    self.assertEqual(str(s[index]), value[index])
            for part in (slice(None), slice(None, None, -1), slice(1, 2)):
                self.assertEqual(str(s[part]), value[part])
            for pattern in STRINGS:
                other = cls(pattern)
                self.assertEqual(s == other, value == pattern)
                self.assertEqual(s.find(other), value.find(pattern))
                self.assertEqual(other in s, pattern in value)
                self.assertEqual(s.startswith(other), value.startswith(pattern))
                self.assertEqual(s.endswith(other), value.endswith(pattern))
                for new in ("", "x", "аб"):
                    self.assertEqual(str(s.replace(other, cls(new))), value.replace(pattern, new))
            for words in ([], [""], ["", ""], ["", "a"], ["a", ""], ["", "a", ""], ["а", "б"]):
                self.assertEqual(str(s.join(cls(word) for word in words)), value.join(words))

    def test_module(self) -> None:
        self.check_class(TStr)

    def test_bilingual_join_variants(self) -> None:
        for name, cls in documented_classes():
            with self.subTest(name=name):
                self.check_class(cls)


if __name__ == "__main__":
    unittest.main()
