"""Сквозные тесты классификатора, решателей и учебного кода V4."""
from __future__ import annotations

import subprocess
import sys
import unittest

from ege2027.engine import classify_task_ir, solve_text


class Task13NetworkEndToEndTests(unittest.TestCase):
    """Проверяет пять формулировок №13 с одним фиксированным IPv4-входом."""

    CASES = (
        "В задании №13 по IP-адресу узла 95.106.135.150 и маске 255.255.255.0 "
        "найдите адрес сети и сумму четырёх октетов.",
        "Для задания №13 определите сетевой адрес узла 95.106.135.150; "
        "маска подсети 255.255.255.0. Сложите октеты сети.",
        "Задание №13: вычислите адрес подсети для IP 95.106.135.150 "
        "при маске сети 255.255.255.0 и найдите сумму октетов.",
        "В условии задания №13 указан IPv4 95.106.135.150 и маска "
        "255.255.255.0. Определите адрес сети и сумму его октетов.",
        "По адресу узла 95.106.135.150 и сетевой маске 255.255.255.0 "
        "в задании №13 найдите сумму октетов адреса подсети.",
    )

    def test_five_paraphrases_have_one_ir_answer_and_executable_code(self) -> None:
        irs = [classify_task_ir(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(all(ir.task_number == 13 for ir in irs), [ir.to_dict() for ir in irs])
        self.assertTrue(
            all(ir.subtype == "ipv4_network_address" for ir in irs),
            [ir.to_dict() for ir in irs],
        )
        self.assertEqual(len({ir.semantic_key() for ir in irs}), 1)

        results = [solve_text(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(all(result.status == "solved" for result in results))
        self.assertEqual({result.answer for result in results}, {336})
        self.assertEqual(
            {result.parameters["network"] for result in results},
            {"95.106.135.0"},
        )
        for result in results:
            with self.subTest(answer=result.answer, network=result.parameters["network"]):
                self.assertTrue(result.code)
                completed = subprocess.run(
                    [sys.executable, "-c", result.code],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=5,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout.strip(), str(result.answer))


class Task23ExecutorEndToEndTests(unittest.TestCase):
    """Проверяет пять вариантов задания исполнителя «Прибавь 1 / Поменяй местами»."""

    CASES = (
        "В задании №23 сколько программ исполнителя переводят число из 100 в 141? "
        "Команды: «Прибавь 1» и «Поменяй местами десятки и единицы».",
        "Для задания №23 подсчитайте программы перехода из 100 в 141 "
        "при командах «Прибавить 1» и «Переставить две последние цифры».",
        "Задание №23: определите число программ, переводящих 100 до 141. "
        "Используются команды «Поменяй местами десятки и единицы» и «Прибавь 1».",
        "В формулировке задания №23 найдите количество программ из числа 100 "
        "в число 141. Исполнитель может добавить 1 и переставить цифры.",
        "Сколько различных программ задания №23 переводят число из 100 в 141? "
        "Разрешены увеличение числа на 1 и перестановка десятков и единиц.",
    )

    def test_five_paraphrases_have_one_ir_answer_and_executable_code(self) -> None:
        irs = [classify_task_ir(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(all(ir.task_number == 23 for ir in irs), [ir.to_dict() for ir in irs])
        self.assertTrue(
            all(ir.subtype == "executor_program_count" for ir in irs),
            [ir.to_dict() for ir in irs],
        )
        self.assertEqual(len({ir.semantic_key() for ir in irs}), 1)

        results = [solve_text(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(
            all(result.status == "solved" for result in results),
            [(text, result.status, result.missing, result.warnings) for text, result in zip(self.CASES, results)],
        )
        self.assertEqual({result.answer for result in results}, {16})
        for result in results:
            with self.subTest(answer=result.answer):
                self.assertTrue(result.code)
                completed = subprocess.run(
                    [sys.executable, "-c", result.code],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=5,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(completed.stdout.strip(), str(result.answer))


class Task15DivisibilityEndToEndTests(unittest.TestCase):
    # «максимальное/минимальное» — допустимые синонимы направления оптимизации.
    """Проверяет пять формулировок логической задачи на одном точном интервале."""

    CASES = (
        "В задаче №15 на отрезке B = [70; 90] выражение "
        "ДЕЛ(x, A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x, 22)) "
        "должно быть истинно для любого положительного x. Найдите наибольшее A.",
        "Для задания №15 требуется наибольшее натуральное A: "
        "ДЕЛ(x, A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x, 22)), "
        "где B = [70; 90], условие выполняется для всех положительных x.",
        "Задание №15. Пусть B = [70; 90]. Определите максимальное A, "
        "при котором ДЕЛ(x,A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x,22)) "
        "истинно для каждого положительного x.",
        "В условии №15 задан интервал B = [70; 90]. Найдите наибольшее A "
        "для выражения ДЕЛ(x,A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x,22)) "
        "при любом положительном x.",
        "Для всех положительных x на отрезке B = [70; 90] должно выполняться "
        "ДЕЛ(x,A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x,22)). "
        "В задании №15 определите максимальное натуральное A.",
    )

    def test_five_paraphrases_have_one_ir_answer_and_executable_code(self) -> None:
        irs = [classify_task_ir(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(all(ir.task_number == 15 for ir in irs), [ir.to_dict() for ir in irs])
        self.assertTrue(
            all(ir.subtype == "divisibility_interval_predicate" for ir in irs),
            [ir.to_dict() for ir in irs],
        )
        self.assertEqual(len({ir.semantic_key() for ir in irs}), 1)

        results = [solve_text(text, exam="approved2027") for text in self.CASES]
        self.assertTrue(
            all(result.status == "solved" for result in results),
            [(text, result.status, result.missing, result.warnings) for text, result in zip(self.CASES, results)],
        )
        self.assertEqual({result.answer for result in results}, {88})
        for result in results:
            completed = subprocess.run(
                [sys.executable, "-c", result.code],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=5,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(completed.stdout.strip(), str(result.answer))


class Task16RecurrenceEndToEndTests(unittest.TestCase):
    """Проверяет одинаковый ответ и целочисленный код рекуррентного решателя."""

    RECURRENCE = (
        "F(n)=1 при n=1; F(n)=n*F(n-1), если n>1. "
        "Вычислить значение выражения (F(3038)+5*F(3037))/F(3036)."
    )
    PREFIXES = (
        "В задании №16 дана рекуррентная функция. ",
        "Для задачи №16 определена функция F(n). ",
        "Условие задания 16 содержит следующие правила для F(n). ",
        "Рассмотрите задание №16 с указанными базовым и рекуррентным случаями. ",
        "Требуется решить задачу 16 по рекуррентному определению функции. ",
    )

    def test_five_paraphrases_have_one_ir_answer_and_executable_code(self) -> None:
        cases = tuple(prefix + self.RECURRENCE for prefix in self.PREFIXES)
        irs = [classify_task_ir(text, exam="approved2027") for text in cases]
        self.assertTrue(all(ir.task_number == 16 for ir in irs), [ir.to_dict() for ir in irs])
        self.assertTrue(
            all(ir.subtype == "recurrence_evaluation" for ir in irs),
            [ir.to_dict() for ir in irs],
        )
        self.assertEqual(len({ir.semantic_key() for ir in irs}), 1)

        results = [solve_text(text, exam="approved2027") for text in cases]
        self.assertTrue(
            all(result.status == "solved" for result in results),
            [(text, result.status, result.missing, result.warnings) for text, result in zip(cases, results)],
        )
        self.assertEqual({result.answer for result in results}, {9241591})
        for result in results:
            self.assertIn("//", result.code)
            completed = subprocess.run(
                [sys.executable, "-c", result.code],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=5,
                check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(completed.stdout.strip(), str(result.answer))


if __name__ == "__main__":
    unittest.main()
