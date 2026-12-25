import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from tools.test_runner import run_all, run_one


class GuardedRunnerDiscoveryErrorTests(unittest.TestCase):
    def test_import_error_is_reported_before_failed_test_placeholder_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").write_text("", encoding="utf-8")
            (tests / "test_broken_import.py").write_text(
                "import definitely_missing_ege2027_test_dependency\n",
                encoding="utf-8",
            )
            output = StringIO()
            with redirect_stdout(output):
                exit_code = run_all(root=root, timeout=1, workers=1)

        report = output.getvalue()
        self.assertEqual(exit_code, 2, report)
        self.assertIn("Test discovery/import errors: 1", report)
        self.assertIn("ModuleNotFoundError", report)
        self.assertNotIn("unittest.loader._FailedTest", report)


    def test_child_test_report_is_utf8_even_with_cyrillic_failure_message(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").write_text("", encoding="utf-8")
            (tests / "test_unicode_output.py").write_text(
                "import unittest\n"
                "class UnicodeOutputTests(unittest.TestCase):\n"
                "    def test_failure(self):\n"
                "        self.fail('Кириллица: ёж')\n",
                encoding="utf-8",
            )
            status, _, output = run_one(
                "test_unicode_output.UnicodeOutputTests.test_failure",
                root,
                timeout=3,
            )
        self.assertEqual(status, "FAIL", output)
        self.assertIn("Кириллица: ёж", output)
        self.assertNotIn("UnicodeEncodeError", output)


if __name__ == "__main__":
    unittest.main()
