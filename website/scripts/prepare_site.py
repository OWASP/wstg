#!/usr/bin/env python3
"""Prepare website channel trees (latest, versioned) and redirect aliases.

Versions are discovered from git release tags (vMAJOR.MINOR); the newest tag is
stable. Canonical version URLs use a period (v4.1, v4.2). /stable/ is a floating
pointer: path-preserving redirects to the current stable version (not a second
content tree). Legacy no-period paths (v41, v42) from the old owasp.org deploy
also get static redirect pages. Data/nav keys stay dot-free (v41, v42) because
Jekyll _data / include names dislike dots.
"""

from __future__ import annotations

import argparse
import io
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEBSITE = REPO_ROOT / "website"
DOCUMENT = REPO_ROOT / "document"
GENERATE_NAV = Path(__file__).resolve().parent / "generate_nav.py"

STABLE_ALIAS = "stable"
MIN_VERSION = (4, 1)  # oldest release published on this site

# Legacy no-period paths from the old owasp.org deploy -> canonical path.
LEGACY_ALIASES = {"v4.2": "v42", "v4.1": "v41"}


def release_tags() -> list[tuple[tuple[int, int], str]]:
    """Release tags (vMAJOR.MINOR, MIN_VERSION or newer), oldest first."""
    out = subprocess.run(
        ["git", "tag", "-l", "v[0-9]*.[0-9]*"],
        cwd=REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.split()
    found = []
    for tag in out:
        m = re.fullmatch(r"v(\d+)\.(\d+)", tag)
        if m and (int(m[1]), int(m[2])) >= MIN_VERSION:
            found.append(((int(m[1]), int(m[2])), tag))
    return sorted(found)


def tag_date(tag: str) -> str:
    return subprocess.run(
        ["git", "for-each-ref", "--format=%(creatordate:short)", f"refs/tags/{tag}"],
        cwd=REPO_ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def build_channels() -> tuple[dict, ...]:
    """latest (working tree) plus one channel per release tag, newest first.

    The newest tag is stable. Data/nav keys drop the dot (v4.2 -> v42) because
    Jekyll _data / include names dislike dots.
    """
    channels = [
        {
            "path": "latest", "key": "latest", "title": "WSTG Contents",
            "label": "Latest", "tag": None, "search_example": "WSTG-INJT-05",
        }
    ]
    for (major, _), tag in reversed(release_tags()):
        channels.append(
            {
                "path": tag, "key": tag.replace(".", ""),
                "title": f"WSTG Contents ({tag})", "label": tag, "tag": tag,
                # 5.x+ IDs follow the latest scheme (WSTG-INJT-*), 4.x the old one.
                "search_example": "WSTG-INJT-05" if major >= 5 else "WSTG-INPV-05",
            }
        )
    return tuple(channels)


CHANNELS = build_channels()
CURRENT_STABLE = next((c["path"] for c in CHANNELS if c["tag"]), "")

# Alias path -> canonical path (path-preserving redirects)
PATH_REDIRECTS = (
    (STABLE_ALIAS, CURRENT_STABLE),
    *((alias, path) for path, alias in LEGACY_ALIASES.items()
      if any(c["path"] == path for c in CHANNELS)),
)

# Old content directory → new directory (within a channel). Applied only when the
# new path exists and the old path does not (working-tree /latest/). Versioned
# tag channels keep historical names (e.g. Frontispiece, "Table of Contents").
# /stable/ follows whatever CURRENT_STABLE points at.
CONTENT_RENAMES = (
    ("1-Frontispiece", "1-About"),
)


def front_matter(
    key: str,
    label: str,
    path: str,
    *,
    title: str | None = None,
    extra: tuple[str, ...] = (),
) -> str:
    lines = [
        "---",
        "layout: document",
        f"title: {title or f'WSTG - {label}'}",
        f"collection_name: {key}",
        f"channel_label: {label}",
        f"channel_path: {path}",
        "render_with_liquid: false",
        *extra,
        "---",
    ]
    return "\n".join(lines) + "\n\n"


SEARCH_PAGE_HTML = """<div id="wstg-search-page" class="wstg-search-page" data-search-page>
  <form class="wstg-search-form" role="search" method="get" action="">
    <label class="sr-only" for="wstg-search-page-input">Search the guide</label>
    <input id="wstg-search-page-input" class="wstg-search-input" type="search" name="search" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Search topics or IDs (XSS, sqli, __EXAMPLE_ID__)">
    <button type="submit" class="wstg-search-submit">Search</button>
  </form>
  <h1 id="wstg-search-page-heading" class="wstg-search-page-heading">Search</h1>
  <p id="wstg-search-page-status" class="wstg-search-status" role="status" aria-live="polite"></p>
  <ol id="wstg-search-page-results" class="wstg-search-page-results"></ol>
  <noscript><p>Search needs JavaScript. Use the contents menu instead.</p></noscript>
</div>
"""


def write_search_page(
    channel_root: Path, key: str, label: str, path: str, example_id: str
) -> None:
    """Search results page at /<channel>/search/ (same document layout as the guide;
    results rendered by search.js). The placeholder shows an ID valid for this channel."""
    out = channel_root / "search" / "index.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    matter = front_matter(
        key, label, path, title="Search", extra=("sitemap: false",)
    )
    out.write_text(
        matter + SEARCH_PAGE_HTML.replace("__EXAMPLE_ID__", example_id),
        encoding="utf-8",
    )


def prepend_front_matter(path: Path, matter: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n") or text.startswith("---\r\n"):
        return
    path.write_text(matter + text, encoding="utf-8")


# Markdown hrefs that should not be rewritten (scheme / fragment-only / protocol-relative).
_SKIP_HREF = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|//)", re.IGNORECASE)
_MD_LINK = re.compile(r"\]\(([^)]+)\)")
# Real file assets keep their extension; dotted scenario names (05.1-foo) do not.
_ASSET_EXT = re.compile(
    r"\.(?:png|jpe?g|gif|svg|webp|pdf|html?|css|js)$", re.IGNORECASE
)


def rewrite_site_href(href: str, md_path: Path) -> str:
    """Adapt repo-relative markdown/image hrefs for Jekyll pretty permalinks."""
    href = href.strip()
    if not href:
        return href

    # Same-page anchors: kramdown ids are lowercase.
    if href.startswith("#"):
        return "#" + href[1:].lower()

    if _SKIP_HREF.match(href):
        return href

    frag = ""
    if "#" in href:
        href, frag_raw = href.split("#", 1)
        frag = "#" + frag_raw.lower()

    if href.endswith(".md"):
        href = href[:-3]

    if href == "README" or href.endswith("/README"):
        href = href[: -len("README")] or "./"

    # Leaf pages render as /path/Page/ (one directory deeper than the .md file's
    # folder). Every repo-relative href needs one extra ../ - same-folder
    # siblings (01-foo.md, images/x.png) and existing ../cross/folder links.
    if md_path.name.lower() not in ("readme.md", "index.md"):
        if href.startswith("./"):
            href = href[2:]
        if href and not href.startswith("/"):
            href = "../" + href

    # Pretty permalinks expect a trailing slash on directory-style paths.
    # Do not treat dotted scenario slugs (05.1-foo) as file assets.
    if href and not href.endswith("/") and not _ASSET_EXT.search(href):
        href += "/"

    return href + frag


def rewrite_markdown_file_links(path: Path) -> None:
    """Rewrite ](…) targets outside fenced code blocks."""
    text = path.read_text(encoding="utf-8")
    out: list[str] = []
    in_fence = False
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue

        def repl(match: re.Match[str]) -> str:
            return "](" + rewrite_site_href(match.group(1), path) + ")"

        out.append(_MD_LINK.sub(repl, line))
    path.write_text("".join(out), encoding="utf-8")


def readme_to_index(root: Path) -> None:
    for readme in root.rglob("README.md"):
        shutil.copy2(readme, readme.with_name("index.md"))


def convert_readmes_to_redirects(channel_root: Path, channel_path: str) -> None:
    """Replace README.md with redirects to the directory index URL."""
    for readme in list(channel_root.rglob("README.md")):
        rel = readme.parent.relative_to(channel_root)
        suffix = "/" if str(rel) == "." else f"/{rel.as_posix()}/"
        write_redirect_page(readme, f"/{channel_path}{suffix}")


def set_root_index_to_foreword(channel_root: Path) -> None:
    # "00-Foreword" in the current layout, "0-Foreword" in older tagged releases.
    foreword = None
    for folder in ("00-Foreword", "0-Foreword"):
        for name in ("index.md", "README.md"):
            candidate = channel_root / folder / name
            if candidate.is_file():
                foreword = candidate
                break
        if foreword:
            break
    if foreword is None:
        raise SystemExit(f"Missing Foreword under {channel_root}")
    shutil.copy2(foreword, channel_root / "index.md")


def extract_document_from_tag(tag: str, dest: Path) -> None:
    """Extract document/ from a git tag into dest (contents of document/)."""
    proc = subprocess.run(
        ["git", "archive", "--format=tar", tag, "document"],
        cwd=REPO_ROOT,
        check=True,
        stdout=subprocess.PIPE,
    )
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(proc.stdout), mode="r:") as tar:
        for member in tar.getmembers():
            if not member.name.startswith("document/"):
                continue
            rel = member.name[len("document/") :]
            if not rel:
                continue
            member.name = rel
            tar.extract(member, path=dest)


def copy_working_document(dest: Path) -> None:
    if not DOCUMENT.is_dir():
        raise SystemExit(f"Missing document source: {DOCUMENT}")
    shutil.copytree(
        DOCUMENT,
        dest,
        ignore=shutil.ignore_patterns(".git", ".DS_Store"),
    )


def run_generate_nav(
    *,
    toc: Path,
    title: str,
    key: str,
    url_prefix: str,
    doc_root: Path,
    search_example: str,
) -> None:
    subprocess.run(
        [
            sys.executable,
            str(GENERATE_NAV),
            str(toc),
            "--title",
            title,
            "--collection",
            key,
            "--url-prefix",
            url_prefix,
            "--doc-root",
            str(doc_root),
            "--search-example",
            search_example,
            "--search-out-dir",
            str(WEBSITE / "assets" / "search"),
            "--yaml-out",
            str(WEBSITE / "_data" / f"{key}.yaml"),
            "--html-out",
            str(WEBSITE / "_includes" / f"nav-tree-{key}.html"),
        ],
        check=True,
    )


def prepare_channel(channel: dict) -> Path:
    path = channel["path"]
    key = channel["key"]
    title = channel["title"]
    label = channel["label"]
    tag = channel["tag"]
    dest = WEBSITE / path

    if dest.exists():
        shutil.rmtree(dest)

    if tag is None:
        copy_working_document(dest)
    else:
        extract_document_from_tag(tag, dest)

    toc = dest / "README.md"
    if not toc.is_file():
        raise SystemExit(f"Missing ToC at {toc}")

    run_generate_nav(
        toc=toc,
        title=title,
        key=key,
        url_prefix=path,
        doc_root=dest,
        search_example=channel["search_example"],
    )
    readme_to_index(dest)
    for md in dest.rglob("*.md"):
        rewrite_markdown_file_links(md)
    convert_readmes_to_redirects(dest, path)
    set_root_index_to_foreword(dest)
    add_content_renames(dest, path)
    matter = front_matter(key, label, path)
    for md in dest.rglob("*.md"):
        prepend_front_matter(md, matter)
    write_search_page(dest, key, label, path, channel["search_example"])

    print(f"Prepared {dest} (key={key}, tag={tag or 'working-tree'})")
    return dest


def write_redirect_page(path: Path, redirect_path: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # redirect_path is site-absolute from baseurl (e.g. /v4.1/0-Foreword/).
    path.write_text(
        "---\n"
        "layout: redirect\n"
        f"redirect_path: {redirect_path}\n"
        "sitemap: false\n"
        "---\n",
        encoding="utf-8",
    )


def add_content_renames(channel_root: Path, channel_path: str) -> None:
    """Redirect renamed content paths when the channel has the new name only."""
    for old, new in CONTENT_RENAMES:
        old_dir = channel_root / old
        new_dir = channel_root / new
        if not new_dir.is_dir() or old_dir.exists():
            continue
        target = f"/{channel_path}/{new}/"
        write_redirect_page(old_dir / "index.md", target)
        write_redirect_page(old_dir / "README.md", target)
        print(f"  redirect /{channel_path}/{old}/ → {target}")


def prepare_path_redirects(canonical_path: str, alias_path: str) -> None:
    """Mirror every page under canonical_path as a redirect under alias_path."""
    canonical = WEBSITE / canonical_path
    if not canonical.is_dir():
        raise SystemExit(
            f"Need /{canonical_path}/ prepared before redirects for /{alias_path}/"
        )
    alias_root = WEBSITE / alias_path
    if alias_root.exists():
        shutil.rmtree(alias_root)

    for md in canonical.rglob("*.md"):
        rel = md.relative_to(canonical)
        # Directory landing pages (index + README alias) → canonical directory URL.
        if rel.name in ("index.md", "README.md"):
            rel_dir = rel.parent
            suffix = "/" if str(rel_dir) == "." else f"/{rel_dir.as_posix()}/"
        else:
            suffix = f"/{rel.with_suffix('').as_posix()}/"
        redirect_path = f"/{canonical_path}{suffix}"
        out = alias_root / rel
        write_redirect_page(out, redirect_path)

    print(f"Prepared redirects {alias_root} → /{canonical_path}/")


# A page's own WSTG ID, as the ID table row directly under its title
# (e.g. "|WSTG-INFO-02|"). Prose mentions of other IDs are not matched.
WSTG_ID_ROW = re.compile(r"^\|\s*(WSTG-[A-Z]+-\d+)\s*\|\s*$", re.IGNORECASE | re.MULTILINE)


def channel_rel_url(md: Path, channel_root: Path) -> str:
    """Channel-relative pretty URL path for a prepared channel markdown file."""
    rel = md.relative_to(channel_root)
    if rel.name in ("index.md", "README.md"):
        d = rel.parent
        return "/" if str(d) == "." else f"/{d.as_posix()}/"
    return f"/{rel.with_suffix('').as_posix()}/"


# Retitled test pages: old title key -> current title key.
TITLE_ALIASES = {
    "conductsearchenginediscoveryreconnaissanceinformationleakage":
        "conductsearchenginereconnaissanceinformationleakage",
    "filepermission": "filepermissions",
    "weakencryption": "weakcryptographicprimitives",
    "weakpasswordpolicy": "weakauthenticationmethods",
    "weakssltlsciphersinsufficienttransportlayerprotection": "weaktransportlayersecurity",
    "webpagecommentsandmetadatainformationleakage": "webpagecontentinformationleakage",
}


def title_key(rel_url: str) -> str:
    """Comparable page title from a URL slug, ignoring numbering and filler words."""
    slug = rel_url.strip("/").split("/")[-1].lower()
    slug = re.sub(r"^[\d.]+-", "", slug)
    slug = re.sub(r"^(testing_for_|testing_|test_|review_)", "", slug)
    slug = re.sub(r"(^|_)(for|the)(?=_)", "", slug)
    key = re.sub(r"[^a-z0-9]", "", slug)
    return TITLE_ALIASES.get(key, key)


def write_version_map() -> None:
    """Emit _data/version_map.yaml for the per-page version switcher.

    by_channel: channel key → {channel-relative URL: title key or ""}
    by_title:   title key → {channel key: site-absolute URL}
    Test pages (those with a WSTG ID row) are matched across channels by title,
    because IDs are renumbered between releases. Titles used by more than one
    page in a channel are not matched.
    Only real pages are recorded, so the switcher never invents a target.
    """
    by_channel: dict[str, dict[str, str]] = {}
    by_title: dict[str, dict[str, str]] = {}
    for channel in CHANNELS:
        root = WEBSITE / channel["path"]
        if not root.is_dir():
            continue
        key = channel["key"]
        pages: dict[str, str] = {}
        for md in sorted(root.rglob("*.md")):
            rel_url = channel_rel_url(md, root)
            match = WSTG_ID_ROW.search(
                md.read_text(encoding="utf-8", errors="ignore")
            )
            title = title_key(rel_url) if match else ""
            # index.md carries the content; a same-URL README redirect has no ID.
            if pages.get(rel_url, "") == "" and title:
                pages[rel_url] = title
            else:
                pages.setdefault(rel_url, title)
        # A title shared by several pages cannot identify a match, so drop it.
        titles = list(pages.values())
        pages = {u: t if titles.count(t) == 1 else "" for u, t in pages.items()}
        by_channel[key] = pages
        for rel_url, title in pages.items():
            if title:
                by_title.setdefault(title, {}).setdefault(
                    key, f"/{channel['path']}{rel_url}"
                )

    out = [
        "# Generated by website/scripts/prepare_site.py - do not edit.",
        "by_channel:",
    ]
    for key, pages in by_channel.items():
        out.append(f"  {key}:")
        for rel_url, title in pages.items():
            out.append(f'    "{rel_url}": "{title}"')
    out.append("by_title:")
    for title, targets in sorted(by_title.items()):
        out.append(f'  "{title}":')
        for key, url in targets.items():
            out.append(f"    {key}: {url}")
    data_dir = WEBSITE / "_data"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "version_map.yaml").write_text("\n".join(out) + "\n", encoding="utf-8")
    print(
        f"Wrote version map ({sum(len(p) for p in by_channel.values())} pages, "
        f"{len(by_title)} titles)"
    )


def write_versions() -> None:
    """Emit _data/versions.yaml: the single version list used by templates."""
    out = [
        "# Generated by website/scripts/prepare_site.py - do not edit.",
        f"stable: {CURRENT_STABLE}",
        "archived:",
    ]
    out += [f"  - {c['path']}" for c in CHANNELS if c["tag"] and c["path"] != CURRENT_STABLE]
    out.append("list:")
    for c in CHANNELS:
        kind = "latest" if not c["tag"] else "stable" if c["path"] == CURRENT_STABLE else "archived"
        out += [
            f"  - path: {c['path']}",
            f"    key: {c['key']}",
            f"    label: {c['label']}",
            f"    kind: {kind}",
        ]
        if c["tag"]:
            out.append(f"    date: {tag_date(c['tag'])}")
        if c["path"] in LEGACY_ALIASES:
            out.append(f"    legacy_alias: {LEGACY_ALIASES[c['path']]}")
    data_dir = WEBSITE / "_data"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "versions.yaml").write_text("\n".join(out) + "\n", encoding="utf-8")


def remove_stable_content_artifacts() -> None:
    """Drop generated nav/data from when /stable/ was a full content channel."""
    for path in (
        WEBSITE / "_data" / "stable.yaml",
        WEBSITE / "_includes" / "nav-tree-stable.html",
    ):
        if path.is_file():
            path.unlink()
            print(f"Removed {path.relative_to(WEBSITE)}")


def prepare(channels: list[str] | None = None) -> None:
    if not CURRENT_STABLE:
        raise SystemExit(
            f"No release tags (v{MIN_VERSION[0]}.{MIN_VERSION[1]} or newer) found. "
            "Fetch them first: git fetch --tags"
        )
    wanted = set(channels) if channels else None
    alias_names = {a for a, _ in PATH_REDIRECTS}
    if wanted is not None:
        selected = tuple(
            c for c in CHANNELS if c["path"] in wanted or c["key"] in wanted
        )
        if not selected and not (wanted & alias_names):
            raise SystemExit(f"No matching channels for {channels}")
    else:
        selected = CHANNELS

    for channel in selected:
        prepare_channel(channel)

    prepared_paths = {c["path"] for c in selected}
    for alias, canonical in PATH_REDIRECTS:
        want_alias = wanted is None or alias in wanted or canonical in prepared_paths
        if not want_alias:
            continue
        if not (WEBSITE / canonical).is_dir():
            if wanted is not None and alias in wanted:
                raise SystemExit(
                    f"Need /{canonical}/ prepared before redirects for /{alias}/"
                )
            continue
        prepare_path_redirects(canonical, alias)

    remove_stable_content_artifacts()
    write_version_map()
    write_versions()


def generate_llms_files() -> None:
    """Generate llms.txt and llms-full.txt after channel preparation."""
    generate_llms = Path(__file__).resolve().parent / "generate_llms.py"
    subprocess.run([sys.executable, str(generate_llms)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "channels",
        nargs="*",
        help="Optional subset (latest, v4.1, v4.2, stable). Default: all.",
    )
    args = parser.parse_args()
    prepare(args.channels or None)
    generate_llms_files()


if __name__ == "__main__":
    main()
