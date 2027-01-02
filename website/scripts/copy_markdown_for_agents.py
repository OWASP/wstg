#!/usr/bin/env python3
"""Publish the guide's markdown under _site/md/ for LLM agent access.

Creates text/plain versions of the source files (document/ for latest, the
release tag for the other channels) so agents can read the raw markdown without
HTML parsing overhead. README.md becomes index.txt, and relative links point to
the other text files.
"""

from __future__ import annotations

import posixpath
import re
import shutil
import tempfile
from pathlib import Path

from prepare_site import CHANNELS, DOCUMENT, extract_document_from_tag

WEBSITE = Path(__file__).resolve().parents[1]
SITE = WEBSITE / "_site"
SITE_URL = "https://wstg.owasp.org"

_LINK = re.compile(r"\]\(([^)\s]+)")
# Links with a scheme, same-page anchors and protocol-relative links stay as they are.
_KEEP = re.compile(r"[a-z][a-z0-9+.-]*:|#|//", re.IGNORECASE)


def text_path(path: str) -> str:
    """Published name of a markdown file."""
    if posixpath.basename(path) == "README.md":
        return posixpath.join(posixpath.dirname(path), "index.txt")
    return path.removesuffix(".md") + ".txt"


def rewrite_href(href: str, page: Path, source: Path, channel: str) -> str:
    """Point a relative link to the published text file, or to the site for images."""
    if _KEEP.match(href):
        return href
    path, hash_mark, fragment = href.partition("#")
    if path.endswith(".md"):
        return text_path(path) + hash_mark + fragment
    if (page.parent / path).is_dir():
        return posixpath.join(path, "index.txt") + hash_mark + fragment
    folder = page.parent.relative_to(source).as_posix()
    return f"{SITE_URL}/{posixpath.normpath(posixpath.join(channel, folder, path))}"


def rewrite_links(page: Path, source: Path, channel: str) -> str:
    """Text of a page with its links rewritten outside fenced code blocks."""
    out: list[str] = []
    in_fence = False
    for line in page.read_text(encoding="utf-8").splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        elif not in_fence:
            line = _LINK.sub(
                lambda m: "](" + rewrite_href(m[1], page, source, channel), line
            )
        out.append(line)
    return "".join(out)


def copy_markdown(source: Path, channel: str) -> int:
    """Write all .md files of a document tree to _site/md/{channel}/ as .txt files."""
    dest_base = SITE / "md" / channel
    if dest_base.exists():
        shutil.rmtree(dest_base)

    count = 0
    for md_file in source.rglob("*.md"):
        dest = dest_base / text_path(md_file.relative_to(source).as_posix())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(rewrite_links(md_file, source, channel), encoding="utf-8")
        count += 1

    print(f"Copied {count} markdown files to {dest_base.relative_to(SITE)}/ (as .txt)")
    return count


def main() -> None:
    if not SITE.is_dir():
        raise SystemExit(f"Build directory not found: {SITE}")

    total = 0
    for channel in CHANNELS:
        if not channel["tag"]:
            total += copy_markdown(DOCUMENT, channel["path"])
            continue
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "document"
            extract_document_from_tag(channel["tag"], source)
            total += copy_markdown(source, channel["path"])

    print(f"Total: {total} markdown files copied for agent access")


if __name__ == "__main__":
    main()
