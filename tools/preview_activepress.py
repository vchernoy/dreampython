"""Research-only local preview generator. Never writes to the source checkout."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
PYTHON_FENCE = re.compile(r"^```(?:py|python)[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)
CURRENCY = re.compile(r"(?<!\\)\$(?=\d)")
OPENING_FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
SOURCE_LINK = "https://github.com/vchernoy/dreampython/blob/main/string_internals/tstr.py"
# During the public ActivePress rollout, keep the original Jekyll copy preferred for search.
# These are the original deployed .html paths, not the new hyphenated slugs.
LEGACY_ORIGIN = "https://dreampython.vchernoy.xyz"


def convert(source: str, chapter: str) -> str:
    """Only known, reviewed differences for this corpus; not a general Markdown converter."""
    output: list[str] = []
    fence: str | None = None
    for line in source.splitlines(keepends=True):
        marker = OPENING_FENCE.match(line)
        if marker:
            run, suffix = marker.groups()
            if fence is None:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip():
                fence = None
        elif fence is None:
            if chapter == "leetcode_239":
                line = line.replace("k << n", "k &lt;&lt; n")
            if chapter in ("mortgage_calculator", "bootcamps_job_search"):
                line = CURRENCY.sub(r"\\$", line)
            if chapter == "string_internals":
                line = line.replace("../string_internals/tstr.py", SOURCE_LINK)
        output.append(line)
    converted = "".join(output)
    if PYTHON_FENCE.findall(source) != PYTHON_FENCE.findall(converted):
        raise ValueError(f"Python code changed during conversion: {chapter}")
    return converted


def build_preview(output: Path, *, raw: bool = False) -> None:
    # Explicit output outside this repo; the published content is intentionally not registered.
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("preview output must be outside the DreamPython checkout")
    output.mkdir(parents=True, exist_ok=False)
    (output / "config").mkdir()
    (output / "config/sources.yaml").write_text(
        "customers:\n  - id: dream-research\n    sources:\n      - self: true\n", encoding="utf-8"
    )
    for language, source_dir, readme, slug, title in (
        ("en", "docs_en", "README_EN.md", "dream-python", "Dream on Python"),
        ("ru", "docs", "README_RU.md", "dream-python-ru", "Dream on Python — русский"),
    ):
        directory = output / "content" / "sites" / slug
        pages = directory / "pages"
        pages.mkdir(parents=True)
        index_title = "Home" if language == "en" else "Главная"
        nav = [{"title": index_title, "page": "index"}]
        settings = {"index": {"canonical": f"{LEGACY_ORIGIN}/{Path(readme).stem}.html"}}
        chapter_links = re.findall(r"\[([^\]]+)\]\(" + source_dir + r"/([^/)]+\.md)\)", (ROOT / readme).read_text())
        found = {name for _, name in chapter_links}
        if found != {p.name for p in (ROOT / source_dir).glob("*.md")} or len(chapter_links) != len(found):
            raise ValueError(f"{readme} must list each chapter exactly once")
        for chapter_title, filename in chapter_links:
            source = (ROOT / source_dir / filename).read_text(encoding="utf-8")
            chapter = Path(filename).stem
            page = chapter.replace("_", "-")
            nav.append({"title": chapter_title, "page": page})
            settings[page] = {"canonical": f"{LEGACY_ORIGIN}/{source_dir}/{chapter}.html"}
            (pages / f"{page}.mdx").write_text(source if raw else convert(source, chapter), encoding="utf-8")
        meta: dict = {"title": title, "visibility": "public", "language": language,
                      "navigation": nav, "pages": settings}
        public_base = "/s/dream-python" if language == "en" else "/s/dream-python/ru"
        other = "[Русский](/s/dream-python/ru)" if language == "en" else "[English](/s/dream-python)"
        if language == "ru":
            meta["mount"] = "dream-python/ru"
            meta["mountTranslations"] = [item["page"] for item in nav[1:]]
        # JSON is valid YAML and preserves deterministic ordering without another library.
        (directory / "site.yaml").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (pages / "index.mdx").write_text(
            f"# {title}\n\n{other}\n\n" +
            "\n".join(f"- [{item['title']}]({public_base}/{item['page']})" for item in nav[1:]) + "\n",
            encoding="utf-8",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new folder outside the checkout")
    parser.add_argument("--raw", action="store_true", help="raw Markdown baseline (expected MDX errors)")
    args = parser.parse_args()
    build_preview(args.output, raw=args.raw)
    print(f"LOCAL ONLY: generated two language sites under {args.output.resolve()}")


if __name__ == "__main__":
    main()
