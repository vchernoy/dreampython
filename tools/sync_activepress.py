"""Check or regenerate the committed ActivePress projection from canonical chapters.

The legacy book remains canonical; this command never edits docs/, docs_en/ or site registration.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import tempfile

from preview_activepress import ROOT, build_preview

SITES = ("dream-python", "dream-python-ru")
# Check the complete fence bytes (opening label, original source, closing fence).
FENCES = re.compile(rb"^\x60\x60\x60(?:py|python)[ \t]*\n.*?^\x60\x60\x60[ \t]*(?:\n|$)", re.M | re.S)


def expected_files() -> dict[Path, bytes]:
    with tempfile.TemporaryDirectory(prefix="dream-projection-") as tmp:
        preview = Path(tmp) / "preview"
        build_preview(preview)
        return {
            p.relative_to(preview): p.read_bytes()
            for site in SITES
            for p in sorted((preview / "content/sites" / site).rglob("*"))
            if p.is_file()
        }


def validate_fences(files: dict[Path, bytes]) -> None:
    for site, folder in zip(SITES, ("docs_en", "docs")):
        for chapter in (ROOT / folder).glob("*.md"):
            target = Path("content/sites") / site / "pages" / (chapter.stem.replace("_", "-") + ".mdx")
            if FENCES.findall(chapter.read_bytes()) != FENCES.findall(files[target]):
                raise ValueError(f"Python fence bytes changed in {target}")


def sync(*, write: bool) -> None:
    files = expected_files()
    validate_fences(files)
    # Do not overwrite symlinks or silently delete anything. An obsolete generated
    # chapter should be removed explicitly as part of its canonical-source change.
    actual: set[Path] = set()
    for ancestor in (ROOT / "content", ROOT / "content/sites"):
        if ancestor.is_symlink():
            raise ValueError(f"Refusing generated path symlink: {ancestor}")
    for site in SITES:
        directory = ROOT / "content/sites" / site
        if directory.is_symlink():
            raise ValueError(f"Refusing generated path symlink: {directory}")
        for p in directory.rglob("*"):
            if p.is_symlink():
                raise ValueError(f"Refusing generated path symlink: {p}")
            if p.is_file():
                actual.add(p.relative_to(ROOT))
    extra = actual - files.keys()
    if extra:
        raise ValueError("Unexpected generated files; review and remove obsolete files explicitly: "
                         + ", ".join(str(p) for p in sorted(extra)))
    differing = [p for p, data in files.items()
                 if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != data]
    if differing and not write:
        raise ValueError("Regenerate with python3 tools/sync_activepress.py --write: "
                         + ", ".join(str(p) for p in differing))
    if write:
        for p in differing:
            dest = ROOT / p
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(files[p])
    print(f"ActivePress projection: {len(files)} files; all canonical Python fences exact.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sync(write=args.write)


if __name__ == "__main__":
    main()
