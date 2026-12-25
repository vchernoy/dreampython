"""Execute selected complete, ordered teaching snippets from both translations.

Run: python -m unittest discover -s tests
Unrelated partial snippets and deliberately failing examples are not executed.
"""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import re
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


def blocks(document: Path, language: str = "py") -> list[str]:
    text = document.read_text(encoding="utf-8")
    return [
        textwrap.dedent(match.group(1))
        for match in re.finditer(
            rf"^```{language}[ \t]*\n(.*?)^```[ \t]*$", text, re.M | re.S
        )
    ]


def execute(code: str, namespace: dict) -> None:
    exec(compile(code, "<chapter snippet>", "exec"), namespace)


class ChapterSnippets(unittest.TestCase):
    def test_squares(self) -> None:
        for folder in ("docs", "docs_en"):
            with self.subTest(folder=folder):
                source = blocks(ROOT / folder / "math.md")
                namespace: dict = {}
                for code in source:
                    if code.startswith("def "):
                        execute(code, namespace)
                for name in ("squares_of1", "squares_of2", "squares_of3", "squares_of4", "squares_of5"):
                    values = [-2.0, 3.0, 0.5]
                    self.assertEqual(namespace[name](values), [4.0, 9.0, 0.25])
                    self.assertEqual(values, [-2.0, 3.0, 0.5])
                for code in source:
                    if code.startswith("squares +=") or code.startswith("squares.extend("):
                        state = {"squares": [1.0], "num": 3.0}
                        execute(code, state)
                        self.assertEqual(state["squares"], [1.0, 9.0])

    def test_callables(self) -> None:
        for folder in ("docs", "docs_en"):
            with self.subTest(folder=folder):
                doc = ROOT / folder / "generators_iterables_callables.md"
                source = blocks(doc)
                start = next(i for i, code in enumerate(source) if code.startswith("import operator\nimport typing"))
                output = StringIO()
                namespace: dict = {}
                with redirect_stdout(output):
                    for code in source[start:]:
                        execute(code, namespace)
                expected = next(code for code in blocks(doc, "text") if code.startswith("callable(func)="))
                self.assertEqual(output.getvalue(), expected)
                self.assertEqual(len(namespace["tab"]), 10)
                self.assertTrue(all(func(12, 5) == 17 for func in namespace["tab"]))

    def test_words_occurring_once(self) -> None:
        for folder in ("docs", "docs_en"):
            with self.subTest(folder=folder):
                source = blocks(ROOT / folder / "solving_coding_problems.md")
                start = next(i for i, code in enumerate(source) if code.startswith("def find_unique(d: dict)"))
                end = max(i for i, code in enumerate(source) if code.startswith("def find_unique(d: dict)"))
                namespace: dict = {}
                output = StringIO()
                cases = [
                    ({1: "hello", 2: "hi", 3: "hi"}, {"hello"}),
                    ({10: "hello", 20: "hi", 30: {2: "hi", 7: "you"}}, {"hello", "you"}),
                    ({}, set()),
                ]
                with redirect_stdout(output):
                    for code in source[start:end + 1]:
                        execute(code, namespace)
                        if "def find_unique" in code and "..." not in code:
                            for data, expected in cases:
                                self.assertEqual(namespace["find_unique"](data), expected)

    def test_mortgage_models(self) -> None:
        for folder in ("docs", "docs_en"):
            with self.subTest(folder=folder):
                source = blocks(ROOT / folder / "mortgage_calculator.md")
                namespace: dict = {}
                # The post introduces usage before the class and function definitions.
                for prefix in ("from collections import namedtuple", "class Dollar(", "USD = Dollar(", "def payment(balance: \"Dollar\""):
                    execute(next(code for code in source if code.startswith(prefix)), namespace)
                with redirect_stdout(StringIO()):
                    for code in source[:3]:
                        execute(code, namespace)
                self.assertEqual(str(namespace["monthly_payment"]), "$2,120.22")
                dollar = namespace["Dollar"]
                self.assertEqual(dollar(500) / dollar(10), 50)
                self.assertEqual(dollar(500) / 50, dollar(10))
                self.assertEqual(namespace["payment"](dollar(1200), 12, 0), (dollar(0), dollar(100)))
                for prefix in ("import collections", "LoanPayments = collections.namedtuple", "loan_payments = LoanPayments", "def payment(balance: float"):
                    execute(next(code for code in source if code.startswith(prefix)), namespace)
                self.assertEqual(namespace["loan_payments"].balance_left, 98000)
                with redirect_stdout(StringIO()):
                    pay = namespace["payment"]
                    self.assertEqual(pay(1200, 12, 0, 12).balance_left, 0)
                    self.assertEqual(pay(1200, 12, 0, 1).paid, 100)
                    self.assertAlmostEqual(pay(100000, 360, 1.05 ** (1 / 12) - 1, 360).paid, 190819.87)
                    with self.assertRaises(ValueError):
                        pay(1000, 4, 0, 12)


if __name__ == "__main__":
    unittest.main()
