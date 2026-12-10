import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from tools.test_runner import run_all, run_one


class GuardedRunnerTests(unittest.TestCase):
    def _root(self, source):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        (root / "tests").mkdir()
        (root / "tests" / "test_demo.py").write_text(source, encoding="utf-8")
        self.addCleanup(temp.cleanup)
        return root

    def test_pass_result_is_reported(self):
        root = self._root("import unittest\nclass Demo(unittest.TestCase):\n def test_ok(self): self.assertEqual(2+2,4)\n")
        status, _, output = run_one("test_demo.Demo.test_ok", root, 5)
        self.assertEqual(status, "PASS", output)

    def test_assertion_failure_is_reported(self):
        root = self._root("import unittest\nclass Demo(unittest.TestCase):\n def test_bad(self): self.assertEqual(2+2,5)\n")
        status, _, _ = run_one("test_demo.Demo.test_bad", root, 5)
        self.assertEqual(status, "FAIL")

    def test_exception_is_reported_as_error(self):
        root = self._root("import unittest\nclass Demo(unittest.TestCase):\n def test_error(self): raise RuntimeError('x')\n")
        status, _, _ = run_one("test_demo.Demo.test_error", root, 5)
        self.assertEqual(status, "ERROR")

    def test_hung_test_is_terminated_and_marked_timeout(self):
        root = self._root("import time,unittest\nclass Demo(unittest.TestCase):\n def test_wait(self): time.sleep(3)\n")
        status, elapsed, _ = run_one("test_demo.Demo.test_wait", root, 0.8)
        self.assertEqual(status, "TIMEOUT")
        self.assertLess(elapsed, 2)


    def test_run_all_exposes_green_red_and_timeout_modules(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        tests = root / "tests"
        tests.mkdir()
        (tests / "__init__.py").write_text("", encoding="utf-8")
        (tests / "test_green.py").write_text(
            "import unittest\n"
            "class Demo(unittest.TestCase):\n"
            " def test_green(self): self.assertEqual(2 + 2, 4)\n",
            encoding="utf-8",
        )
        (tests / "test_red.py").write_text(
            "import unittest\n"
            "class Demo(unittest.TestCase):\n"
            " def test_red(self): self.assertEqual(2 + 2, 5)\n",
            encoding="utf-8",
        )
        (tests / "test_slow.py").write_text(
            "import time,unittest\n"
            "class Demo(unittest.TestCase):\n"
            " def test_slow(self): time.sleep(10)\n",
            encoding="utf-8",
        )
        output = StringIO()
        with redirect_stdout(output):
            exit_code = run_all(root=root, timeout=8, workers=1)
        report = output.getvalue()
        self.assertEqual(exit_code, 1, report)
        self.assertIn("test_green.Demo.test_green ... pass", report)
        self.assertIn("test_red.Demo.test_red ... fail", report)
        self.assertIn("test_slow.Demo.test_slow ... timeout", report)
        self.assertIn("failures=1", report)
        self.assertIn("timeouts=1", report)


    def test_run_all_adds_project_root_for_project_imports(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        tests = root / "tests"
        tests.mkdir()
        (tests / "__init__.py").write_text("", encoding="utf-8")
        package = root / "ege2027"
        package.mkdir()
        (package / "__init__.py").write_text("ROOT_MARKER = 'loaded'\n", encoding="utf-8")
        (tests / "test_project_import.py").write_text(
            "import unittest\n"
            "from ege2027 import ROOT_MARKER\n"
            "class Demo(unittest.TestCase):\n"
            " def test_project_import(self): self.assertEqual(ROOT_MARKER, 'loaded')\n",
            encoding="utf-8",
        )
        output = StringIO()
        with redirect_stdout(output):
            exit_code = run_all(root=root, timeout=5, workers=1)
        report = output.getvalue()
        self.assertEqual(exit_code, 0, report)
        self.assertIn("test_project_import.Demo.test_project_import ... pass", report)

    def test_run_all_progress_callback_reports_real_events_and_durations(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        tests = root / "tests"
        tests.mkdir()
        (tests / "__init__.py").write_text("", encoding="utf-8")
        (tests / "test_progress.py").write_text(
            "import unittest\n"
            "class Demo(unittest.TestCase):\n"
            " def test_fast(self): self.assertEqual(2 + 2, 4)\n"
            " def test_second(self): self.assertTrue(True)\n",
            encoding="utf-8",
        )
        events = []
        output = StringIO()
        with redirect_stdout(output):
            exit_code = run_all(
                root=root, timeout=5, workers=1,
                progress_callback=events.append,
            )
        report = output.getvalue()
        self.assertEqual(exit_code, 0, report)
        self.assertEqual(events[0]["event"], "init")
        starts = [event for event in events if event["event"] == "start"]
        completed = [event for event in events if event["event"] == "complete"]
        summary = events[-1]
        self.assertEqual(len(starts), 2)
        self.assertEqual(len(completed), 2)
        self.assertEqual(summary["event"], "summary")
        self.assertEqual(summary["completed"], 2)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(len(summary["durations"]), 2)
        self.assertTrue(all(duration >= 0 for _, duration in summary["durations"]))

if __name__ == "__main__":
    unittest.main()
