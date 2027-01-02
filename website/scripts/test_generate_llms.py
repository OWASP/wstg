import re
import tempfile
import unittest
from pathlib import Path

import generate_llms


class FullTextTests(unittest.TestCase):
    def build_document(self, root: Path) -> Path:
        document = root / "document"
        section = document / "05-Information_Gathering"
        section.mkdir(parents=True)
        (section / "README.md").write_text(
            "# 5. Information Gathering\n\nSection overview.\n",
            encoding="utf-8",
        )
        (section / "02-Fingerprint.md").write_text(
            "# Fingerprint Web Server\n\nChapter two.\n",
            encoding="utf-8",
        )
        (section / "01-Search.md").write_text(
            "# Conduct Search Engine Reconnaissance\n\nChapter one.\n",
            encoding="utf-8",
        )
        extra = document / "search"
        extra.mkdir()
        (extra / "index.md").write_text(
            '<div id="wstg-search-page">Search</div>\n',
            encoding="utf-8",
        )
        return document

    def render(self, root: Path) -> str:
        old_document = generate_llms.DOCUMENT
        old_channels = generate_llms.CHANNELS
        generate_llms.DOCUMENT = root / "document"
        generate_llms.CHANNELS = {"latest": {"label": "Latest"}}
        try:
            return generate_llms.generate_llms_full_txt("latest")
        finally:
            generate_llms.DOCUMENT = old_document
            generate_llms.CHANNELS = old_channels

    def test_includes_landing_page_then_chapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_document(root)

            text = self.render(root)

            self.assertIn("# 5. Information Gathering", text)
            self.assertIn("Section overview.", text)
            self.assertIn("Chapter one.", text)
            self.assertIn("Chapter two.", text)
            self.assertLess(text.index("Section overview."), text.index("Chapter one."))
            self.assertLess(text.index("Chapter one."), text.index("Chapter two."))

    def test_skips_non_chapter_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_document(root)

            text = self.render(root)

            self.assertNotIn("wstg-search-page", text)

    def test_does_not_truncate_long_guides(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            document = root / "document"
            section = document / "11-Injection"
            section.mkdir(parents=True)
            body = "# SQL Injection\n\n" + ("payload " * 75000) + "\nTHE-END\n"
            (section / "01-SQL_Injection.md").write_text(body, encoding="utf-8")

            text = self.render(root)

            self.assertIn("THE-END", text)
            self.assertNotIn("truncated", text)

    def test_notes_size_and_smaller_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.build_document(root)

            text = self.render(root)

            self.assertIn("> Complete markdown reference for LLM consumption.", text)
            self.assertIn("about 2 MB", text)
            self.assertIn("https://wstg.owasp.org/llms.txt", text)
            self.assertIn(
                "https://wstg.owasp.org/md/latest/<section>/<chapter>.txt",
                text,
            )


class SummaryTests(unittest.TestCase):
    def render(self, files: dict[str, str]) -> str:
        """llms.txt for a prepared "latest" channel with these files."""
        old_website = generate_llms.WEBSITE
        old_channels = generate_llms.CHANNELS
        with tempfile.TemporaryDirectory() as tmp:
            generate_llms.WEBSITE = Path(tmp)
            generate_llms.CHANNELS = {
                "latest": {
                    "label": "Latest",
                    "description": "Latest development version",
                    "url_prefix": "https://wstg.owasp.org/latest",
                    "md_prefix": "https://wstg.owasp.org/md/latest",
                }
            }
            for name, text in files.items():
                path = Path(tmp) / "latest" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            try:
                return generate_llms.generate_llms_txt()
            finally:
                generate_llms.WEBSITE = old_website
                generate_llms.CHANNELS = old_channels

    def test_lists_every_chapter(self):
        files = {f"11-Injection/{n:02}-Test.md": f"# Test {n}\n" for n in range(1, 13)}

        text = self.render(files)

        for n in range(1, 13):
            self.assertIn(
                f"- [Test {n}](https://wstg.owasp.org/md/latest/11-Injection/{n:02}-Test.txt)",
                text,
            )

    def test_links_only_to_published_files(self):
        files = {
            "README.md": "redirect\n",
            "index.md": "# 0. Foreword\n",
            "4-Testing/00-Introduction/README.md": "redirect\n",
            "4-Testing/00-Introduction/index.md": "# Introduction\n",
            "4-Testing/01-Gathering/01-Search.md": "# Search\n",
        }

        text = self.render(files)

        links = re.findall(r"\(https://wstg\.owasp\.org/md/latest/([^)]*)\)", text)
        self.assertEqual(
            links,
            [
                "index.txt",
                "4-Testing/00-Introduction/index.txt",
                "4-Testing/01-Gathering/01-Search.txt",
            ],
        )

    def test_keeps_chapter_order_and_drops_heading_ids(self):
        files = {
            "05-Information_Gathering/01-Search.md": "# Search\n",
            "10-Session_Management/01-Schema.md": "# Schema\n",
            "19-Appendix/D-Fuzzing.md": "# D. Fuzzing {#fuzzing}\n",
        }

        text = self.render(files)

        self.assertLess(
            text.index("### 5. Information Gathering"),
            text.index("### 10. Session Management"),
        )
        self.assertIn("- [D. Fuzzing](", text)


if __name__ == "__main__":
    unittest.main()
