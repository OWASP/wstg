import tempfile
import unittest
from pathlib import Path

import generate_llms

FRONT_MATTER = """---
layout: document
title: WSTG - Latest
---

"""


class FullTextTests(unittest.TestCase):
    def build_channel(self, root: Path) -> Path:
        channel = root / "latest"
        section = channel / "05-Information_Gathering"
        section.mkdir(parents=True)
        (section / "index.md").write_text(
            FRONT_MATTER + "# 5. Information Gathering\n\nSection overview.\n",
            encoding="utf-8",
        )
        (section / "README.md").write_text(
            "---\nlayout: redirect\nredirect_path: /latest/05-Information_Gathering/\n---\n",
            encoding="utf-8",
        )
        (section / "02-Fingerprint.md").write_text(
            FRONT_MATTER + "# Fingerprint Web Server\n\nChapter two.\n",
            encoding="utf-8",
        )
        (section / "01-Search.md").write_text(
            FRONT_MATTER + "# Conduct Search Engine Reconnaissance\n\nChapter one.\n",
            encoding="utf-8",
        )
        extra = channel / "search"
        extra.mkdir()
        (extra / "index.md").write_text(
            FRONT_MATTER + '<div id="wstg-search-page">Search</div>\n',
            encoding="utf-8",
        )
        return channel

    def render(self, root: Path) -> str:
        old_website = generate_llms.WEBSITE
        old_channels = generate_llms.CHANNELS
        generate_llms.WEBSITE = root
        generate_llms.CHANNELS = {"latest": {"label": "Latest"}}
        try:
            return generate_llms.generate_llms_full_txt("latest")
        finally:
            generate_llms.WEBSITE = old_website
            generate_llms.CHANNELS = old_channels

    def test_includes_landing_page_then_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_channel(root)

            text = self.render(root)

            self.assertIn("# 5. Information Gathering", text)
            self.assertIn("Section overview.", text)
            self.assertIn("Chapter one.", text)
            self.assertIn("Chapter two.", text)
            self.assertNotIn("redirect_path", text)
            self.assertLess(text.index("Section overview."), text.index("Chapter one."))
            self.assertLess(text.index("Chapter one."), text.index("Chapter two."))

    def test_skips_non_chapter_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_channel(root)

            text = self.render(root)

            self.assertNotIn("wstg-search-page", text)

    def test_does_not_truncate_long_guides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            channel = root / "latest"
            section = channel / "11-Injection"
            section.mkdir(parents=True)
            body = FRONT_MATTER + "# SQL Injection\n\n" + ("payload " * 75000) + "\nTHE-END\n"
            (section / "01-SQL_Injection.md").write_text(body, encoding="utf-8")

            text = self.render(root)

            self.assertIn("THE-END", text)
            self.assertNotIn("truncated", text)


if __name__ == "__main__":
    unittest.main()
