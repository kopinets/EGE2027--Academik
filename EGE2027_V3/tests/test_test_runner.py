import tempfile
import unittest
from pathlib import Path

from tools.test_runner import run_one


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


if __name__ == "__main__":
    unittest.main()
