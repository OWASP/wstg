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


if __name__ == "__main__":
    unittest.main()
