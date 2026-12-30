import unittest

from generate_checklist_json import extract_test_objectives


class ExtractTestObjectivesTests(unittest.TestCase):
    def test_simple_dash_bullets(self):
        doc = (
            "# Sample Test\n\n"
            "## Test Objectives\n\n"
            "- First objective.\n"
            "- Second objective.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            ["First objective.", "Second objective."],
        )

    def test_wrapped_continuation_lines_wstg_injt_13(self):
        doc = (
            "# Insecure Deserialization\n\n"
            "## Test Objectives\n\n"
            "- Identify entry points where the application accepts serialized objects from untrusted\n"
            "  sources (for example, HTTP headers, parameters, or cookies).\n"
            "- Determine the serialization format used by the application.\n"
            "- Assess whether serialized input is validated or restricted prior to deserialization.\n"
            "- Evaluate whether manipulation of serialized data leads to unsafe behavior or security\n"
            "  impact.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            [
                "Identify entry points where the application accepts serialized objects from untrusted sources (for example, HTTP headers, parameters, or cookies).",
                "Determine the serialization format used by the application.",
                "Assess whether serialized input is validated or restricted prior to deserialization.",
                "Evaluate whether manipulation of serialized data leads to unsafe behavior or security impact.",
            ],
        )

    def test_nested_bullet_preserved_as_separate_entry_wstg_busl_09(self):
        doc = (
            "# Upload of Malicious Files\n\n"
            "## Test Objectives\n\n"
            "- Identify the file upload functionality.\n"
            "- Review the project documentation to identify what file types are considered acceptable, and what types would be considered dangerous or malicious.\n"
            "    - If documentation is not available then consider what would be appropriate based on the purpose of the application.\n"
            "- Determine how the uploaded files are processed.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            [
                "Identify the file upload functionality.",
                "Review the project documentation to identify what file types are considered acceptable, and what types would be considered dangerous or malicious.",
                "If documentation is not available then consider what would be appropriate based on the purpose of the application.",
                "Determine how the uploaded files are processed.",
            ],
        )

    def test_alternate_unordered_and_ordered_list_markers(self):
        doc = (
            "## Test Objectives\n\n"
            "* Asterisk bullet.\n"
            "+ Plus bullet.\n"
            "1. First ordered item.\n"
            "10. Tenth ordered item.\n"
            "2) Parenthesis ordered item.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            [
                "Asterisk bullet.",
                "Plus bullet.",
                "First ordered item.",
                "Tenth ordered item.",
                "Parenthesis ordered item.",
            ],
        )

    def test_lazy_continuation_and_loose_list_continuation(self):
        doc = (
            "## Test Objectives\n\n"
            "- Lazy wrapped line\n"
            "continues here.\n"
            "- Loose list item\n\n"
            "  indented continuation.\n\n"
            "Standalone note after blank line.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            [
                "Lazy wrapped line continues here.",
                "Loose list item indented continuation.",
                "Standalone note after blank line.",
            ],
        )

    def test_standalone_prose_paragraphs_not_truncated(self):
        doc = (
            "## Test Objectives\n\n"
            "Assess authentication controls\n"
            "across all endpoints.\n\n"
            "Verify lockout thresholds.\n\n"
            "## How to Test\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            [
                "Assess authentication controls across all endpoints.",
                "Verify lockout thresholds.",
            ],
        )

    def test_missing_or_empty_section_returns_single_empty_string(self):
        self.assertEqual(extract_test_objectives("# Title\n\n## Summary\n\nText.\n"), [""])
        self.assertEqual(
            extract_test_objectives("## Test Objectives\n\n   \n## How to Test\n"),
            [""],
        )
        self.assertEqual(extract_test_objectives("## Test Objectives\n-   \n\n## How to Test\n"), [""])

    def test_crlf_and_internal_whitespace_normalized(self):
        doc = (
            "## Test Objectives\r\n\r\n"
            "- Check\tinput   handling\r\n"
            "  on\t\tall   parameters.\r\n\r\n"
            "## How to Test\r\n"
        )
        self.assertEqual(
            extract_test_objectives(doc),
            ["Check input handling on all parameters."],
        )


if __name__ == "__main__":
    unittest.main()
