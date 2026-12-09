"""Регрессионные тесты нормализации, лексикона и канонического TaskIR."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

from ege2027.engine import classify_task_ir, detect_task, solve_text
from ege2027.lexicon import (
    SYNONYM_GROUPS,
    find_groups,
    groups_by_domain,
    has_group,
    lemma_token,
)
from ege2027.normalize import normalize_text


class TextNormalizationTests(unittest.TestCase):
    def test_operator_symbols_are_canonicalized(self) -> None:
        result = normalize_text("F(x) = 2 × 3 · 4 − 5 ≤ 20 ≥ 1 ≠ 0")
        self.assertIn("2 * 3 * 4 - 5 <= 20 >= 1 != 0", result.text)

    def test_superscript_is_converted_to_explicit_power(self) -> None:
        result = normalize_text("Вычислите 2⁵ × 3.")
        self.assertIn("2**5 * 3", result.text)

    def test_narrow_and_nonbreaking_spaces_are_normalized(self) -> None:
        result = normalize_text("Число\u00a0разрядов\u202fбольше\u20099")
        self.assertEqual(result.text, "число разрядов больше 9")

    def test_yo_and_russian_number_words_are_normalized(self) -> None:
        result = normalize_text("Найдите число цифр, значение которых превышает девять.")
        self.assertIn("превышает 9", result.text)
        self.assertNotIn("ё", result.text)

    def test_explicit_numeric_base_is_recorded(self) -> None:
        result = normalize_text("Число записано в системе счисления с основанием 16.")
        self.assertEqual(result.number_system_base, 16)
        self.assertEqual(normalize_text("Число записано при основании 16.").number_system_base, 16)

    def test_named_base_is_recorded(self) -> None:
        self.assertEqual(normalize_text("Запись в двоичной системе").number_system_base, 2)
        self.assertEqual(normalize_text("Запись в десятичной системе").number_system_base, 10)

    def test_unit_scale_is_not_guessed_from_raw_byte_count(self) -> None:
        binary_count = normalize_text("Размер данных равен 1024 байта.")
        decimal_count = normalize_text("Размер данных равен 1000 байт.")
        self.assertEqual(binary_count.unit_system, "unspecified")
        self.assertEqual(decimal_count.unit_system, "unspecified")
        self.assertIsNone(binary_count.unit_power_base)
        self.assertIsNone(decimal_count.unit_power_base)

    def test_explicit_binary_and_decimal_unit_rules_are_recorded(self) -> None:
        binary = normalize_text("1 Кбайт = 2**10 байт.")
        decimal = normalize_text("1 Кбайт = 10**3 байт.")
        self.assertEqual((binary.unit_system, binary.unit_power_base), ("binary", 2))
        self.assertEqual((decimal.unit_system, decimal.unit_power_base), ("decimal", 10))

    def test_conflicting_unit_rules_are_not_silently_resolved(self) -> None:
        result = normalize_text("Кбайт: 2**10 байт, а также 10**3 байт.")
        self.assertEqual(result.unit_system, "unspecified")
        self.assertIsNone(result.unit_power_base)
        self.assertTrue(any("одновременно" in warning for warning in result.ambiguous_slots))

    def test_compound_russian_numerals_are_composed(self) -> None:
        result = normalize_text("Количество цифр больше двадцати одного.")
        self.assertIn("больше 21", result.text)
        self.assertIn("21", result.numbers)
        ir = classify_task_ir("Количество цифр, значение которых больше двадцати одного.", exam="approved2027")
        self.assertEqual(ir.task_number, 14)
        self.assertEqual(ir.slots["threshold"], 21)

        result_hundreds = normalize_text("Количество цифр больше ста двадцати трёх.")
        self.assertIn("больше 123", result_hundreds.text)
        self.assertIn("123", result_hundreds.numbers)

    def test_ocr_underscore_is_reported_not_guessed(self) -> None:
        result = normalize_text("F_10 = 2")
        self.assertTrue(any("OCR" in warning for warning in result.ambiguous_slots))


class RussianLexiconTests(unittest.TestCase):
    def test_lexicon_has_at_least_120_semantic_groups(self) -> None:
        self.assertGreaterEqual(len(SYNONYM_GROUPS), 120)

    def test_lexicon_covers_expected_domains(self) -> None:
        domains = groups_by_domain()
        for domain in ("quantity", "comparison", "number_system", "table", "text", "network", "logic", "algorithm", "unit"):
            with self.subTest(domain=domain):
                self.assertIn(domain, domains)
                self.assertTrue(domains[domain])

    def test_russian_ending_stemming_recognizes_inflected_word(self) -> None:
        self.assertEqual(lemma_token("разрядов"), "разряд")
        self.assertTrue(has_group("В числе разрядов нужно найти ответ.", "number.place"))

    def test_group_matching_returns_domains(self) -> None:
        found = find_groups("Найдите количество строк таблицы, которые делятся на 2.")
        keys = {group.key for group in found}
        self.assertIn("quantity.count_rows", keys)
        self.assertIn("comparison.divisible", keys)
        self.assertIn("table.row", keys)


class CanonicalTaskIRTests(unittest.TestCase):
    PREFIX = (
        "Значение арифметического выражения "
        "15*16**5+14*16**4+13*16**3+12*16**2+11*16+10 "
        "записали в системе счисления с основанием 16. "
    )

    PARAPHRASES = (
        "Сколько цифр больше 9?",
        "Сколько раз встречаются цифры, числовое значение которых превышает девять?",
        "Найдите число разрядов, значение которых больше 9.",
        "Определите количество цифр со значением выше девяти.",
        "Сколько разрядов имеют значение свыше девяти?",
    )

    def test_five_digit_count_paraphrases_have_one_semantic_ir(self) -> None:
        irs = [classify_task_ir(self.PREFIX + phrase, exam="approved2027") for phrase in self.PARAPHRASES]
        self.assertTrue(all(ir.task_number == 14 for ir in irs))
        self.assertTrue(all(ir.subtype == "count_digits_by_value" for ir in irs))
        self.assertEqual(len({ir.semantic_key() for ir in irs}), 1)
        self.assertEqual(irs[0].slots["threshold"], 9)
        self.assertEqual(irs[0].slots["base"], 16)
        self.assertIsNone(irs[0].to_dict()["unit_power_base"])

    def test_five_paraphrases_produce_the_same_solver_answer_and_verified_code(self) -> None:
        results = [solve_text(self.PREFIX + phrase, exam="approved2027") for phrase in self.PARAPHRASES]
        self.assertTrue(all(result.status == "solved" for result in results))
        self.assertEqual({result.answer for result in results}, {6})
        self.assertTrue(all(result.code_verified is True for result in results))

    def test_digit_threshold_without_base_requests_exact_missing_slots(self) -> None:
        ir = classify_task_ir("Количество цифр, значение которых больше девяти.", exam="approved2027")
        self.assertEqual(ir.task_number, 14)
        self.assertEqual(ir.subtype, "count_digits_by_value")
        self.assertIn("Основание системы счисления", ir.missing)
        self.assertIn("Исходное число или арифметическое выражение", ir.missing)

    def test_similar_process_count_does_not_become_task_14(self) -> None:
        self.assertIsNone(detect_task("Определите количество процессов, число которых больше девяти.", exam="approved2027"))

    def test_task7_mixed_domains_require_subtype_clarification(self) -> None:
        ir = classify_task_ir(
            "В задаче №7 сравниваются частота дискретизации аудио и размер растрового изображения.", exam="approved2027")
        self.assertEqual(ir.task_number, 7)
        self.assertIsNone(ir.subtype)
        self.assertTrue(any("Уточните подтип №7" in item for item in ir.missing))

    def test_legacy_game_follow_up_detection_uses_original_number_words(self) -> None:
        text = "Для игры, описанной в задании 19, найдите два наименьших значения S."
        self.assertEqual(detect_task(text, exam="approved2027"), 20)
        ir = classify_task_ir(text, exam="approved2027")
        self.assertEqual(ir.task_number, 20)

    def test_existing_ip_mask_detection_is_preserved(self) -> None:
        text = "Сеть задана IP-адресом 192.168.1.12 и маской 255.255.255.0."
        self.assertEqual(detect_task(text, exam="approved2027"), 13)
        self.assertEqual(classify_task_ir(text, exam="approved2027").subtype, "ipv4_network_address")

    def test_explicit_task_hint_is_kept_and_conflict_is_reported(self) -> None:
        ir = classify_task_ir("Сеть задана IP-адресом 192.168.1.12 и маской 255.255.255.0.", task_hint=14, exam="approved2027")
        self.assertEqual(ir.task_number, 14)
        self.assertTrue(any("обнаружены признаки №13" in warning for warning in ir.warnings))

    def test_ir_is_json_serializable(self) -> None:
        ir = classify_task_ir(self.PREFIX + self.PARAPHRASES[0], exam="approved2027")
        encoded = json.dumps(ir.to_dict(), ensure_ascii=False)
        self.assertIn('"schema": "ege2027.task-ir.v2"', encoded)

    def test_cli_show_parse_prints_canonical_ir(self) -> None:
        root = Path(__file__).resolve().parents[1]
        text = self.PREFIX + self.PARAPHRASES[0]
        completed = subprocess.run(
            [
                sys.executable,
                str(root / "EGE2027.py"),
                "solve",
                "--task",
                "AUTO",
                "--text",
                text,
                "--exam",
                "approved2027",
                "--show-parse",
            ],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, (completed.stderr or "") + (completed.stdout or ""))
        self.assertIn("ege2027.task-ir.v2", completed.stdout)
        self.assertNotIn("V3-heuristic-parser", completed.stdout)


if __name__ == "__main__":
    unittest.main()
