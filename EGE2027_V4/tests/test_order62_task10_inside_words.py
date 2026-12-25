"""Order 62: task 10 inside-word matching tests."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from ege2027.engine import solve_text
from ege2027.solvers_v3 import (
    count_inside_word_occurrences,
    parse_task10_document,
)

CONDITION = (
    "С помощью текстового редактора определите, сколько раз встречается "
    "сочетание букв «вы» или «Вы» только в составе других слов, "
    "в том числе в сложных словах, соединённых дефисом, но не как отдельное "
    "слово, в тексте главы 7 повести А. И. Куприна «Поединок»."
)


def _run_cli(project_root: Path) -> subprocess.CompletedProcess[str]:
    data_file = project_root / "data" / "Faily_IN11" / "10.odt"
    command = [
        sys.executable, str(project_root / "EGE2027.py"), "solve",
        "--task", "10", "--exam", "approved2027",
        "--text", CONDITION, "--file", str(data_file), "--plain",
    ]
    return subprocess.run(
        command, cwd=project_root, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=45,
    )


class Task10InsideWordsTests(unittest.TestCase):
    def test_inside_matches_case_insensitive_and_hyphenated(self):
        text = "Выход, перевыбор, пред-Выбор, ВЫ-ВЫ. Вы и вы."
        total, tokens = count_inside_word_occurrences(text, "вы")
        self.assertEqual(total, 5)
        self.assertEqual(tokens, ["выход", "перевыбор", "пред-выбор", "вы-вы"])

    def test_standalone_pair_is_excluded(self):
        total, tokens = count_inside_word_occurrences("Вы вы ВЫ, вы.", "вы")
        self.assertEqual(total, 0)
        self.assertEqual(tokens, [])

    def test_multiple_occurrences_in_one_compound_are_counted(self):
        total, tokens = count_inside_word_occurrences("вы-выход-перевыбор", "вы")
        self.assertEqual(total, 3)
        self.assertEqual(tokens, ["вы-выход-перевыбор"])

    def test_missing_chapter_is_needs_input(self):
        paragraphs = [
            "А. И. Куприн", "Поединок",
            "ГЛАВА VI", "текст",
            "ГЛАВА VIII", "другой текст",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(CONDITION, "missing_chapter.odt")
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)
        self.assertTrue(any("главы VII" in warning or "главы 7" in warning for warning in result.warnings))

    def test_real_in2610201_odt_result(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "10.odt"
        self.assertTrue(data_file.is_file(), data_file)
        result = solve_text(CONDITION, task=10, exam="approved2027", data_file=str(data_file))
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 40)
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["chapters"], [7])
        self.assertTrue(result.parameters["include_hyphenated"])
        self.assertTrue(result.parameters["exclude_standalone"])

    def test_old_in2510301_task10_route_is_preserved(self):
        project_root = Path(__file__).resolve().parents[1]
        old_file = project_root / "data" / "variant_IN2510301" / "Копия - 10.odt"
        old_condition = (
            "С помощью текстового редактора определите, сколько раз встречается "
            "отдельное слово «Да» или «да» в тексте глав IX и XIV романа "
            "Л. Н. Толстого «Война и мир». Слова, соединённые дефисом, учитывать не следует."
        )
        result = solve_text(
            old_condition, task=10, exam="approved2027", data_file=str(old_file),
        )
        print("ORDER62_TASK10_OLD_RESULT", result.to_dict())
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 10, result.parameters)
        self.assertEqual(result.parameters["chapters"], [9, 14])
        self.assertEqual(result.parameters["target_words"], ["да"])
        self.assertTrue(result.parameters["exclude_hyphenated"])
        self.assertEqual(result.parameters["expected_title"], "Война и мир")
        self.assertEqual(result.parameters["expected_author"], "толст")


def test_real_task10_cli_stdout_is_visible_in_ci(capsys):
    project_root = Path(__file__).resolve().parents[1]
    completed = _run_cli(project_root)
    assert completed.returncode == 0, (completed.stdout or "") + (completed.stderr or "")
    assert "ОТВЕТ: 40" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK10_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK10_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
