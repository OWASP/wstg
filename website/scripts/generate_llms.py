#!/usr/bin/env python3
"""Generate llms.txt and llms-full.txt for LLM agent discovery.

Creates two files:
- llms.txt: Structured guide to WSTG content with metadata
- llms-full.txt: Complete markdown concatenation for offline use
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from prepare_site import CHANNELS as _CHANNELS, CURRENT_STABLE

WEBSITE = Path(__file__).resolve().parents[1]
DOCUMENT = Path(__file__).resolve().parents[2] / "document"


def _channels() -> dict:
    out = {}
    for c in _CHANNELS:
        path = c["path"]
        if not c["tag"]:
            label, desc = "Latest", "Latest development version"
        elif path == CURRENT_STABLE:
            label, desc = f"{path} (Stable)", "Current stable release"
        else:
            label, desc = f"{path} (Archived)", "Previous release (archived)"
        out[path] = {
            "label": label,
            "url_prefix": f"https://wstg.owasp.org/{path}",
            "md_prefix": f"https://wstg.owasp.org/md/{path}",
            "description": desc,
        }
    return out


CHANNELS = _channels()

# Map README-style sections to meaningful category names
SECTION_NAMES = {
    "0-Foreword": "Foreword & Introduction",
    "1-About": "About WSTG",
    "2-Introduction": "Introduction",
    "3-The_OWASP_Testing_Framework": "Testing Framework",
    "4-Web_Application_Security_Testing": "Web Application Testing",
    "00-Foreword": "0. Foreword",
    "01-About": "1. About",
    "02-Introduction": "2. Introduction",
    "03-The_OWASP_Testing_Framework": "3. The OWASP Testing Framework",
    "19-Appendix": "Appendix",
}


def section_name_for(dirname: str) -> str:
    """Display name for a section folder, keeping the chapter number without its
    leading zero (e.g. "05-Information_Gathering" -> "5. Information Gathering")."""
    if dirname in SECTION_NAMES:
        return SECTION_NAMES[dirname]
    m = re.match(r"^(\d+)-(.*)$", dirname)
    if not m:
        return dirname.replace("_", " ")
    return f"{int(m.group(1))}. {m.group(2).replace('_', ' ')}"


def get_section_title(path: Path) -> str:
    """Extract first H1 from markdown file."""
    try:
        text = path.read_text(encoding="utf-8")
        # Skip front matter
        if text.startswith("---"):
            _, _, rest = text.split("---", 2)
            text = rest
        # Find first H1
        for line in text.split("\n"):
            if line.startswith("# "):
                # Drop a trailing heading id, e.g. "D. Fuzzing {#fuzzing}"
                return re.sub(r"\s*\{#[^}]*\}$", "", line[2:].strip())
    except Exception:
        pass
    return path.stem.replace("_", " ")


def gather_content_tree(channel_key: str) -> dict:
    """Scan channel directory and build content structure."""
    channel_dir = WEBSITE / channel_key
    if not channel_dir.is_dir():
        return {}

    tree = {}
    for section_dir in sorted(channel_dir.iterdir()):
        if not section_dir.is_dir() or section_dir.name.startswith("_"):
            continue

        section_name = section_name_for(section_dir.name)
        docs = []

        for md_file in sorted(section_dir.rglob("*.md")):
            # Skip README and index files at section root
            if md_file.name in ("README.md", "index.md") and md_file.parent == section_dir:
                continue
            # prepare_site.py turns a README next to an index into a redirect
            if md_file.name == "README.md" and (md_file.parent / "index.md").is_file():
                continue

            # Get path relative to channel root (not section root)
            rel_path = md_file.relative_to(channel_dir)
            title = get_section_title(md_file)

            # Build URL path with full directory structure
            url_path = str(rel_path.with_suffix("")).replace("README", "")
            if url_path.endswith("/"):
                url_path = url_path[:-1]

            docs.append({
                "title": title,
                "url": f"{url_path}/",
                "path": str(rel_path),
            })

        if docs:
            tree[section_name] = docs

    return tree


def generate_llms_txt() -> str:
    """Generate main llms.txt discovery file."""
    lines = [
        "# OWASP Web Security Testing Guide",
        "",
        "> Comprehensive testing resource for web application security",
        "",
    ]

    for channel_key, channel_info in CHANNELS.items():
        lines.append(f"## {channel_info['label']}")
        lines.append("")
        lines.append(f"{channel_info['description']}")
        lines.append("")

        tree = gather_content_tree(channel_key)
        if not tree:
            continue

        lines.append(f"- [Interactive Guide]({channel_info['url_prefix']}/)")
        lines.append(f"- [Markdown Version]({channel_info['md_prefix']}/index.txt)")
        lines.append("")

        for section_name, docs in tree.items():
            lines.append(f"### {section_name}")
            lines.append("")
            for doc in docs:
                # copy_markdown_for_agents.py publishes each .md file as .txt
                path = Path(doc["path"]).with_suffix(".txt").as_posix()
                lines.append(f"- [{doc['title']}]({channel_info['md_prefix']}/{path})")
            lines.append("")

    lines.append("## Resources")
    lines.append("")
    lines.append("- [GitHub Repository](https://github.com/OWASP/wstg)")
    lines.append("- [Contribution Guide](https://github.com/OWASP/wstg/blob/master/CONTRIBUTING.md)")
    lines.append("- [Code of Conduct](https://github.com/OWASP/wstg/blob/master/CODE_OF_CONDUCT.md)")
    lines.append("")

    return "\n".join(lines)


def section_markdown_files(section_dir: Path) -> list[Path]:
    """Section landing page first, then the remaining chapters in path order."""
    pages = sorted(
        section_dir.rglob("*.md"),
        key=lambda path: path.relative_to(section_dir).as_posix(),
    )
    landing: list[Path] = []
    chapters: list[Path] = []
    for md_file in pages:
        if md_file.name == "README.md" and (md_file.parent / "index.md").is_file():
            continue
        if md_file.parent == section_dir and md_file.name in ("index.md", "README.md"):
            landing.append(md_file)
        else:
            chapters.append(md_file)
    return landing + chapters


def generate_llms_full_txt(channel_key: str = "latest") -> str:
    """Generate comprehensive markdown concatenation."""
    if not DOCUMENT.is_dir():
        return ""

    lines = [
        f"# OWASP Web Security Testing Guide - {CHANNELS[channel_key]['label']}",
        "",
        "> Complete markdown reference for LLM consumption.",
        ">",
        "> This file is large (about 2 MB). If you only need certain topics, start with https://wstg.owasp.org/llms.txt and fetch individual chapters. Every chapter is available as plain text at `https://wstg.owasp.org/md/latest/<section>/<chapter>.txt`.",
        "",
    ]

    for section_dir in sorted(DOCUMENT.iterdir()):
        if not section_dir.is_dir() or not re.match(r"^\d+-", section_dir.name):
            continue

        files = section_markdown_files(section_dir)
        if not files:
            continue

        section_name = section_name_for(section_dir.name)
        lines.append(f"## {section_name}")
        lines.append("")

        for md_file in files:
            text = md_file.read_text(encoding="utf-8").strip()
            if text:
                lines.append(text)
                lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    # Generate main llms.txt
    llms_txt = generate_llms_txt()
    llms_path = WEBSITE / "llms.txt"
    llms_path.write_text(llms_txt, encoding="utf-8")
    print(f"Generated {llms_path.relative_to(WEBSITE)}")

    # Generate comprehensive llms-full.txt for latest channel
    llms_full = generate_llms_full_txt("latest")
    if llms_full:
        llms_full_path = WEBSITE / "llms-full.txt"
        llms_full_path.write_text(llms_full, encoding="utf-8")
        print(f"Generated {llms_full_path.relative_to(WEBSITE)}")


if __name__ == "__main__":
    main()
