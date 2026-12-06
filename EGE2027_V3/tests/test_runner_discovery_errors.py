import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from tools.test_runner import run_all


class GuardedRunnerDiscoveryErrorTests(unittest.TestCase):
    def test_import_error_is_reported_before_failed_test_placeholder_runs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tests = root / "tests"
            tests.mkdir()
            (tests / "__init__.py").write_text("", encoding="utf-8")
            (tests / "test_broken_import.py").write_text(
                "import definitely_missing_ege2027_test_dependency\\n",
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


if __name__ == "__main__":
    unittest.main()
