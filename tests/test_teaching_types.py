"""Contextual execution of the final annotated teaching examples."""
from contextlib import redirect_stdout, chdir
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import ast
import re
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


def blocks(folder: str, filename: str) -> list[str]:
    return [textwrap.dedent(m[1]) for m in re.finditer(
        r"^```py[ \t]*\n(.*?)^```[ \t]*$", (ROOT/folder/filename).read_text(), re.M|re.S)]


class TeachingExamples(unittest.TestCase):
    def test_python_fence_types(self) -> None:
        for folder in ("docs", "docs_en"):
            for chapter in (ROOT/folder).glob("*.md"):
                for code in blocks(folder, chapter.name):
                    tree = ast.parse(code)
                    # A parsed snippet may still be part of a function/body, not standalone.
                    for fn in ast.walk(tree):
                        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            continue
                        with self.subTest(chapter=chapter.name, function=fn.name):
                            self.assertIsNotNone(fn.returns)
                            arguments = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
                            arguments += [arg for arg in (fn.args.vararg,fn.args.kwarg) if arg]
                            for arg in arguments:
                                if arg.arg not in ("self","cls"):
                                    self.assertIsNotNone(arg.annotation, arg.arg)

    def test_decorators(self) -> None:
        for folder in ("docs", "docs_en"):
            snippets = blocks(folder,"decorators.md")
            ns: dict = {}
            logger = next(code for code in snippets if "def log_call(" in code)
            memo = next(code for code in snippets if "def cache(" in code)
            decorated = next(code for code in snippets if "@cache\n@log_call\ndef test_func(" in code)
            exec(logger,ns);exec(memo,ns);exec(decorated,ns)
            out=StringIO()
            with redirect_stdout(out):
                self.assertEqual(ns["test_func"](10,"hi"),"done")
                self.assertEqual(ns["test_func"](10,"hi"),"done")
            self.assertEqual(out.getvalue().count("test_func(10,hi)"),1)
            indented = next(code for code in snippets if "depth = [0]" in code)
            fib_demo = next(code for code in snippets if "print(f'{fib(5)=}')" in code)
            exec(indented,ns)
            out=StringIO()
            with redirect_stdout(out):
                exec(fib_demo,ns)
            self.assertIn("\tfib(4)",out.getvalue())
            self.assertIn("\t\tfib(3)",out.getvalue())
            self.assertTrue(out.getvalue().endswith("fib(5)=5\nfib(5)=5\n"))
            # Exception must unwind indentation before the next call.
            def bad(n: int) -> int:
                if n==0:
                    raise ValueError("test")
                return n
            bad_wrapped=ns["log_call"](bad)
            out=StringIO()
            with redirect_stdout(out):
                with self.assertRaises(ValueError):
                    bad_wrapped(0)
                self.assertEqual(bad_wrapped(1),1)
            self.assertIn("\nbad(1)\n",out.getvalue())

    def test_iterables_examples(self) -> None:
        for folder in ("docs","docs_en"):
            source=blocks(folder,"generators_iterables_callables.md")
            i=next(i for i,code in enumerate(source) if "def print_iterable_or_not(" in code)
            stop=next(i for i,code in enumerate(source) if code.startswith("import operator\n"))
            ns: dict = {}
            out=StringIO()
            with TemporaryDirectory() as temporary, chdir(temporary), redirect_stdout(out):
                for code in source[i:stop]:
                    exec(code,ns)
                self.assertTrue(ns["f"].closed)
            self.assertIn("object:   gen_1_10_100()\ntype:     generator\niterable: True\nvalue(s): 1, 10, 100",out.getvalue())
            self.assertIn("object:   open('hello.txt', 'r')\ntype:     TextIOWrapper\niterable: True\nvalue(s): Hello, World",out.getvalue())
            self.assertIn("object:   None\ntype:     NoneType\niterable: False",out.getvalue())
            # Labels are not evaluated, and a one-shot generator is consumed once.
            out=StringIO()
            with redirect_stdout(out):
                ns["print_iterable_or_not"]([("not executable",iter([1,2]))])
            self.assertIn("value(s): 1, 2",out.getvalue())

    def test_comprehension_and_pig_latin(self) -> None:
        for folder in ("docs","docs_en"):
            values=[1,2,3,4,5]
            for code in blocks(folder,"list_tuple_generator_comprehensions.md"):
                if any(f"def {name}(" in code for name in ("square","odd_only","square_odd")):
                    ns={"values":values}
                    with redirect_stdout(StringIO()):
                        exec(code,ns)
                    if "square" in ns:
                        self.assertEqual(list(ns["square"](values)),[1,4,9,16,25])
                    if "odd_only" in ns:
                        self.assertEqual(list(ns["odd_only"](values)),[1,3,5])
                    if "square_odd" in ns:
                        self.assertEqual(list(ns["square_odd"](values)),[1,9,25])
            for code in blocks(folder,"solving_coding_problems.md"):
                if "def pig_it(" in code:
                    ns={"punctuation_marks":",.!?:;","suffix":"ay"}
                    exec(code,ns)
                    self.assertEqual(ns["pig_it"]("Pig latin is cool !"),"igPay atinlay siay oolcay !")
                    self.assertEqual(ns["pig_it"](""),"")


if __name__=="__main__":
    unittest.main()
