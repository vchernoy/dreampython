"""Run published algorithm variants from both translations against small oracles."""
from collections import Counter
from functools import cache
from itertools import combinations, product
from math import comb
from pathlib import Path
import re
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]


def snippets(folder: str, chapter: str) -> list[str]:
    text = (ROOT / folder / (chapter + ".md")).read_text(encoding="utf-8")
    return [textwrap.dedent(m[1]) for m in re.finditer(
        r"^```py[ \t]*\n(.*?)^```[ \t]*$", text, re.M | re.S)]


def methods(folder: str, chapter: str, name: str, initial: dict | None = None):
    for source in snippets(folder, chapter):
        if f"def {name}(" not in source or "..." in source and "        ...\n" in source:
            continue
        namespace = dict(initial or {})
        exec(source, namespace)
        yield namespace[name]


def interleave(s: str, t: str, u: str) -> bool:
    @cache
    def go(i: int, j: int) -> bool:
        k = i + j
        if k == len(u):
            return i == len(s) and j == len(t)
        return (i < len(s) and s[i] == u[k] and go(i+1, j)
                or j < len(t) and t[j] == u[k] and go(i, j+1))
    return len(s) + len(t) == len(u) and go(0, 0)


STRINGS = ["".join(chars) for n in range(4) for chars in product("ab", repeat=n)]


class Algorithms(unittest.TestCase):
    def test_recursion_and_dynamic_programming(self) -> None:
        for folder in ("docs", "docs_en"):
            for f in methods(folder, "dynamic_programming", "JN"):
                for words in ([], [""], ["", ""], ["", "x"], ["x", ""]):
                    self.assertEqual(f(words), ",".join(words))
            variants = list(methods(folder, "dynamic_programming", "combine"))
            self.assertEqual(len(variants), 7)
            for f in variants:
                for n in range(1, 9):
                    for k in range(n+1):
                        self.assertEqual(sorted(map(tuple, f(n, k))), list(combinations(range(1, n+1), k)))
            for f in methods(folder, "dynamic_programming", "num_distinct"):
                for s in STRINGS:
                    for t in STRINGS:
                        self.assertEqual(f(s,t), sum("".join(s[i] for i in inds) == t
                                                    for inds in combinations(range(len(s)), len(t))))
            for f in methods(folder, "dynamic_programming", "is_interleave"):
                for s in STRINGS:
                    for t in STRINGS:
                        for vals in product("ab", repeat=len(s)+len(t)):
                            u = "".join(vals)
                            self.assertEqual(f(s,t,u), interleave(s,t,u))
            for f in methods(folder, "dynamic_programming", "num_trees"):
                for n in range(10):
                    self.assertEqual(f(n), comb(2*n,n)//(n+1))

    def test_coding_problem_examples(self) -> None:
        for folder in ("docs", "docs_en"):
            ch = "solving_coding_problems"
            f = next(methods(folder,ch,"is_anagram"))
            self.assertTrue(f("abc","cba"))
            self.assertFalse(f("ab","ac"))
            f = next(methods(folder,ch,"majority_element"))
            self.assertIsNone(f([1,2]))
            self.assertEqual(f([1,2,1]),1)
            for f in methods(folder,ch,"contains_dup"):
                for n in range(5):
                    for nums in product(range(3),repeat=n):
                        self.assertEqual(f(list(nums)), len(set(nums)) != len(nums))
            f=next(methods(folder,ch,"intersect"))
            self.assertIsInstance(f([1,1],[1,2]),list)
            self.assertEqual(Counter(f([1,2,2],[2,2,3])),Counter({2:2}))
            for f in methods(folder,ch,"combination_sum"):
                self.assertEqual(sorted(sorted(x) for x in f([2,3,6,7],7)),[[2,2,3],[7]])
                self.assertTrue(all(isinstance(x,list) for x in f([2,3,6,7],7)))
            for f in methods(folder,ch,"find_klargest"):
                for nums in product(range(-2,3),repeat=4):
                    for k in range(1,5):
                        self.assertEqual(f(list(nums),k), sorted(nums)[-k])
            # Strict comparator test and ordered tie behavior for all word variants.
            source=next(x for x in snippets(folder,ch) if "class O:" in x)
            namespace={}
            exec(source,namespace)
            O=namespace["O"]
            self.assertFalse(O("a",1) < O("a",1))
            for f in methods(folder,ch,"top_kfrequent_words",namespace):
                words=["z","b","a","c","z","c","b","a","z"]
                expected=sorted(set(words),key=lambda w:(-words.count(w),w))
                for k in range(1,len(expected)+1):
                    self.assertEqual(f(words,k),expected[:k])

    def test_sliding_window_variants(self) -> None:
        for folder in ("docs", "docs_en"):
            chapter="leetcode_239"
            namespace={}
            for source in snippets(folder,chapter):
                if "class " in source:
                    exec(source,namespace)
            variants=list(methods(folder,chapter,"max_sliding_window",namespace))
            self.assertEqual(len(variants),3)
            for f in variants:
                for n in range(1,6):
                    for vals in product(range(-1,2),repeat=n):
                        nums=list(vals)
                        for k in range(1,n+1):
                            expected=[max(nums[i:i+k]) for i in range(n-k+1)]
                            self.assertEqual(f(nums,k),expected)
            for cls_name in ("MaxArray","SortedArray","MaxHeap","MaxCount","BucketCount"):
                cls=namespace[cls_name]
                window=cls()
                values=[-10000,10000,0,-10000,10000]
                for x in values:
                    window.add(x)
                for x in values[:-1]:
                    self.assertEqual(window.max(),max(values))
                    window.remove(x)
                    values=values[1:]
                self.assertEqual(window.max(),values[-1])


if __name__ == "__main__":
    unittest.main()
