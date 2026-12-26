"""Проверки read-only виртуальных файлов в verify_code."""
from __future__ import annotations

import unittest

from ege2027.core import verify_code


class VerifyCodeVirtualFileTests(unittest.TestCase):
    def test_reads_only_declared_virtual_file(self) -> None:
        code = "with open('sequence.txt', encoding='utf-8-sig') as source:\n    print(source.read().strip())"
        ok, message = verify_code(code, "1 2 3", input_files={"sequence.txt": "\ufeff1 2 3\n"})
        self.assertTrue(ok, message)

    def test_rejects_undeclared_file(self) -> None:
        code = "with open('outside.txt') as source:\n    print(source.read())"
        ok, message = verify_code(code, "x", input_files={"inside.txt": "x"})
        self.assertFalse(ok)
        self.assertIn("виртуальном наборе", message)

    def test_rejects_write_mode(self) -> None:
        code = "with open('sequence.txt', 'w') as target:\n    target.write('x')\nprint('done')"
        ok, message = verify_code(code, "done", input_files={"sequence.txt": "seed"})
        self.assertFalse(ok)
        self.assertIn("только виртуальные файлы в режиме чтения", message)

    def test_open_rejected_without_virtual_file_map(self) -> None:
        code = "with open('sequence.txt') as source:\n    print(source.read())"
        ok, message = verify_code(code, "x")
        self.assertFalse(ok)
        self.assertIn("Запрещённое имя", message)


if __name__ == "__main__":
    unittest.main()
