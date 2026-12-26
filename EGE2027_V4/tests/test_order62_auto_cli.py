from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path


QUESTION3 = (
    "В файле приведён фрагмент базы данных «Кондитерские изделия» о поставках "
    "конфет и печенья в магазины районов города. Используя информацию из базы, "
    "определите общую выручку, полученную от продажи всех видов шоколадного зайца "
    "и овсяного печенья в магазинах Прибрежного района за период с 9 по 15 августа."
)
QUESTION10 = (
    "С помощью текстового редактора определите, сколько раз встречается "
    "сочетание букв «вы» или «Вы» только в составе других слов, "
    "в том числе в сложных словах, соединённых дефисом, но не как отдельное "
    "слово, в тексте главы 7 повести А. И. Куприна «Поединок»."
)


class Order62AutoCliTests(unittest.TestCase):
    def _run(self, task: int, filename: str, question: str) -> subprocess.CompletedProcess[str]:
        root = Path(__file__).resolve().parents[1]
        script = root / "EGE2027.py"
        data = root / "data" / "Faily_IN11" / filename
        command = [
            sys.executable, str(script), "auto",
            "--task", str(task), "--exam", "approved2027",
            "--file", str(data), "--question", question, "--plain",
        ]
        return subprocess.run(
            command, cwd=root, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )

    def test_auto_task3_real_ods_matches_direct_solver(self):
        completed = self._run(3, "3.ods", QUESTION3)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("ОТВЕТ: 1115318", completed.stdout)

    def test_auto_task10_real_odt_matches_direct_solver(self):
        completed = self._run(10, "10.odt", QUESTION10)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("ОТВЕТ: 40", completed.stdout)

    def test_auto_without_question_reads_one_line_from_stdin(self):
        question = (
            "Задание №4. По условию Фано известны коды: "
            "Белый=0, Зелёный=11101, Синий=110, Чёрный=10. "
            "Найдите минимальную сумму длин кодов Жёлтый, Фиолетовый и Красный."
        )
        root = Path(__file__).resolve().parents[1]
        script = root / "EGE2027.py"
        data = root / "data" / "Faily_IN11" / "3.ods"
        completed = subprocess.run(
            [sys.executable, str(script), "auto", "--task", "4", "--file", str(data), "--plain"],
            cwd=root, input=question + "\n", capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("ОТВЕТ: 15", completed.stdout)


if __name__ == "__main__":
    unittest.main()
