import tempfile
import unittest
from pathlib import Path

import copy_markdown_for_agents as copy_markdown


class CopyMarkdownTests(unittest.TestCase):
    def publish(self, files: dict[str, str]) -> dict[str, str]:
        """Published text files for a "latest" channel with these source files."""
        old_site = copy_markdown.SITE
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "document"
            for name, text in files.items():
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            copy_markdown.SITE = Path(tmp) / "_site"
            try:
                copy_markdown.copy_markdown(source, "latest")
                base = copy_markdown.SITE / "md" / "latest"
                return {
                    path.relative_to(base).as_posix(): path.read_text(encoding="utf-8")
                    for path in base.rglob("*.txt")
                }
            finally:
                copy_markdown.SITE = old_site

    def publish_line(self, line: str) -> str:
        pages = self.publish(
            {
                "10-Session/01-Schema.md": line,
                "10-Session/README.md": "# Session\n",
                "13-Crypto/02-Oracle.md": "# Oracle\n",
            }
        )
        return pages["10-Session/01-Schema.txt"]

    def test_publishes_source_without_changes_to_plain_text(self):
        pages = self.publish(
            {"README.md": "# Contents\n", "10-Session/01-Schema.md": "# Schema\n\nText.\n"}
        )

        self.assertEqual(
            pages,
            {"index.txt": "# Contents\n", "10-Session/01-Schema.txt": "# Schema\n\nText.\n"},
        )

    def test_links_point_to_text_files(self):
        for href, expected in (
            ("02-Cookies.md", "02-Cookies.txt"),
            ("../13-Crypto/02-Oracle.md#tools", "../13-Crypto/02-Oracle.txt#tools"),
            ("README.md", "index.txt"),
            ("../10-Session/", "../10-Session/index.txt"),
        ):
            with self.subTest(href=href):
                self.assertEqual(self.publish_line(f"[a]({href})\n"), f"[a]({expected})\n")

    def test_images_point_to_the_site(self):
        self.assertEqual(
            self.publish_line('![a](images/a.svg "Title")\n'),
            '![a](https://wstg.owasp.org/latest/10-Session/images/a.svg "Title")\n',
        )

    def test_keeps_other_links_and_code_blocks(self):
        for text in (
            "[a](https://example.org/a.md)\n",
            "[a](#summary)\n",
            "```text\n[a](02-Cookies.md)\n```\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.publish_line(text), text)


if __name__ == "__main__":
    unittest.main()
