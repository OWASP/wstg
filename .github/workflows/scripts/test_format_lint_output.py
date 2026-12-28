import unittest

from format_lint_output import (
    generate_formatted_output,
    parse_error_line,
    parse_lint_output,
)


class FormatterTests(unittest.TestCase):
    def test_single_alias_with_column(self):
        line = "demo.md:5:5 error MD009/no-trailing-spaces Trailing spaces"

        self.assertEqual(parse_error_line(line), {
            "line": "5",
            "col": "5",
            "rule": "MD009/no-trailing-spaces",
            "message": "Trailing spaces",
        })

    def test_multiple_aliases_without_column(self):
        line = (
            "demo.md:3 error MD025/single-title/single-h1 "
            "Multiple headings"
        )

        self.assertEqual(parse_error_line(line), {
            "line": "3",
            "col": None,
            "rule": "MD025/single-title/single-h1",
            "message": "Multiple headings",
        })

    def test_empty_alias_is_invalid(self):
        self.assertIsNone(
            parse_error_line("demo.md:3 error MD025//single-h1 Invalid")
        )

    def test_mixed_files(self):
        content = """Finding: demo.md
Linting: 1 file
Summary: 2 issues in 1 file
demo.md:3 error MD025/single-title/single-h1 Multiple headings
demo.md:5:5 error MD009/no-trailing-spaces Trailing spaces
Finding: other.md
Linting: 1 file
Summary: 1 issue in 1 file
other.md:2 error MD009/no-trailing-spaces Trailing spaces"""

        blocks, total = parse_lint_output(content)

        self.assertEqual(
            [(block["file"], block["count"]) for block in blocks],
            [("demo.md", 2), ("other.md", 1)],
        )

        output = generate_formatted_output(blocks, total)

        self.assertIn("**Total Errors:** 3", output)
        self.assertIn("**Errors:** 2", output)
        self.assertIn("**Errors:** 1", output)
        self.assertIn("`MD025/single-title/single-h1`", output)
        self.assertEqual(output.count("`MD009/no-trailing-spaces`"), 2)


if __name__ == "__main__":
    unittest.main()