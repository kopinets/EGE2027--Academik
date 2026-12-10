"""Дополнительные содержательные регрессии EGE2027 V4 по Ордеру №25."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

from ege2027.binary_transform import (
    BinaryRule, apply_binary_rules, find_binary_preimages, verify_binary_transform,
)
from ege2027.core import verify_code
from ege2027.engine import classify_task_ir
from ege2027.recurrence_system import (
    BaseCase, RecurrenceFunction, RecurrenceSystem, chain_product_ratio,
)
from ege2027.robot_grid import RobotPathResult, robot_grid_dp, verify_robot_paths_bruteforce
from ege2027.sequence_windows import (
    WindowCondition, WindowStats, analyze_windows, verify_windows_bruteforce,
)
from ege2027.solvers_v4_tasks import find_graph_isomorphism, verify_isomorphism
from ege2027.string_editor import EditorRule, parse_editor_program, run_editor, verify_editor_run
from ege2027.task3_relational import JoinQuery, relation_from_rows, solve_join_aggregate, verify_join_aggregate_bruteforce
from ege2027.turtle_geometry import execute_turtle, point_in_polygon, verify_turtle_count
from ege2027.solvers_v3 import (
    _bool_expr, _eval_bool, solve_task22_processes, solve_weighted_dag_helper,
    solve_task24_longest_expression, solve_task25_mask, solve_task25_semiprimes,
    solve_task26_server_log, solve_task27_particles,
)

ROOT = Path(__file__).resolve().parents[1]


class ExpandedGraphTests(unittest.TestCase):
    def test_isomorphism_of_relabelled_cycle(self):
        source = ((0, 1, 0, 1), (1, 0, 1, 0), (0, 1, 0, 1), (1, 0, 1, 0))
        target = ((0, 0, 1, 1), (0, 0, 1, 1), (1, 1, 0, 0), (1, 1, 0, 0))
        mapping = find_graph_isomorphism(source, target)
        self.assertIsNotNone(mapping)
        self.assertTrue(verify_isomorphism(source, target, mapping))

    def test_isolated_vertex_is_preserved(self):
        source = ((0, 1, 0, 0), (1, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 0))
        target = ((0, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 1), (0, 0, 1, 0))
        mapping = find_graph_isomorphism(source, target)
        self.assertIsNotNone(mapping)
        self.assertEqual(sorted(mapping), [0, 1, 2, 3])
        self.assertTrue(verify_isomorphism(source, target, mapping))

    def test_graph_with_different_degree_profile_is_not_isomorphic(self):
        path = ((0, 1, 0), (1, 0, 1), (0, 1, 0))
        triangle = ((0, 1, 1), (1, 0, 1), (1, 1, 0))
        self.assertIsNone(find_graph_isomorphism(path, triangle))


class ExpandedBooleanTests(unittest.TestCase):
    def test_ege_implication_precedence_truth_pair(self):
        expression = _bool_expr("A ∨ B → C")
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 1, "C": 0}), 0)
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 0, "C": 0}), 1)

    def test_negation_and_conjunction(self):
        expression = _bool_expr("¬A ∧ B")
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 1}), 1)
        self.assertEqual(_eval_bool(expression, {"A": 1, "B": 1}), 0)

    def test_equivalence_is_symmetric(self):
        expression = _bool_expr("A ≡ B")
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 0}), 1)
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 1}), 0)

    def test_disjunction_is_true_for_either_operand(self):
        expression = _bool_expr("A OR B")
        self.assertEqual(_eval_bool(expression, {"A": 0, "B": 1}), 1)
        self.assertEqual(_eval_bool(expression, {"A": 1, "B": 0}), 1)

    def test_malformed_boolean_expression_is_rejected(self):
        with self.assertRaises(ValueError):
            _bool_expr("A ∧ )")


class ExpandedRelationalTests(unittest.TestCase):
    def setUp(self):
        self.left = relation_from_rows("departments", ["dept_id", "name"], [[1, "A"], [2, "B"]])
        self.right = relation_from_rows(
            "sales", ["dept", "amount", "kind"],
            [[1, 10, "retail"], [1, 15, "retail"], [2, 7, "wholesale"], [3, 100, "retail"]],
        )

    def test_join_count_counts_only_matching_rows(self):
        query = JoinQuery("dept_id", "dept", "amount", "count")
        result = solve_join_aggregate(self.left, self.right, query)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "3")
        self.assertTrue(verify_join_aggregate_bruteforce(self.left, self.right, query, 3))

    def test_join_minimum_ignores_unmatched_right_row(self):
        query = JoinQuery("dept_id", "dept", "amount", "min")
        result = solve_join_aggregate(self.left, self.right, query)
        self.assertEqual(result.answer, "7")
        self.assertTrue(verify_join_aggregate_bruteforce(self.left, self.right, query, 7))

    def test_join_grouped_maximum_is_deterministic(self):
        query = JoinQuery("dept_id", "dept", "amount", "max", group_column="kind")
        result = solve_join_aggregate(self.left, self.right, query)
        self.assertEqual(result.parameters["groups"], {"retail": 15, "wholesale": 7})


class ExpandedBinaryTests(unittest.TestCase):
    def test_first_matching_rule_has_priority(self):
        rules = (BinaryRule(2, 0, "1"), BinaryRule(2, 0, "0"))
        self.assertEqual(apply_binary_rules(2, rules), 5)
        self.assertTrue(verify_binary_transform(2, rules, 1, 5))

    def test_zero_rounds_preserve_source_and_preimage_is_empty(self):
        rules = (BinaryRule(2, 0, "1"), BinaryRule(2, 1, "0"))
        self.assertEqual(apply_binary_rules(13, rules, rounds=0), 13)
        self.assertEqual(find_binary_preimages(99, rules, 0, 0, 20), [])


class ExpandedTurtleTests(unittest.TestCase):
    def test_full_turn_returns_to_original_heading(self):
        result = execute_turtle((("R", 360), ("F", 3)))
        self.assertEqual(result.position, (3, 0))
        self.assertEqual(result.heading, 0)

    def test_backward_motion_reverses_heading_direction(self):
        result = execute_turtle((("B", 4),))
        self.assertEqual(result.position, (-4, 0))
        self.assertEqual(result.steps, 4)

    def test_point_in_polygon_excludes_boundary(self):
        polygon = (
            (Fraction(0), Fraction(0)),
            (Fraction(4), Fraction(0)),
            (Fraction(4), Fraction(3)),
            (Fraction(0), Fraction(3)),
        )
        self.assertTrue(point_in_polygon((Fraction(2), Fraction(1)), polygon))
        self.assertFalse(point_in_polygon((Fraction(0), Fraction(1)), polygon))

    def test_independent_turtle_counter_verifies_rectangle(self):
        commands = (
            ("F", 4), ("R", 90), ("F", 3), ("R", 90),
            ("F", 4), ("R", 90), ("F", 3), ("R", 90),
        )
        self.assertTrue(verify_turtle_count(commands, 6))

    def test_non_right_angle_turn_is_rejected(self):
        with self.assertRaises(ValueError):
            execute_turtle((("R", 45),))


class ExpandedEditorTests(unittest.TestCase):
    def test_repeated_first_occurrence_replacements_finish(self):
        rules = (EditorRule("aa", "b"),)
        result = run_editor("aaaa", rules)
        self.assertEqual(result.value, "bb")
        self.assertEqual(result.replacements, 2)
        self.assertTrue(verify_editor_run("aaaa", rules, result))

    def test_later_rule_observes_output_of_earlier_rule(self):
        rules = (EditorRule("a", "b"), EditorRule("bb", "x"))
        result = run_editor("ab", rules)
        self.assertEqual(result.value, "x")
        self.assertTrue(verify_editor_run("ab", rules, result))

    def test_parser_handles_quoted_rule_arguments(self):
        rules = parse_editor_program("ПОКА нашлось('ab') ЗАМЕНИТЬ('ab', 'xy') КОНЕЦ ПОКА")
        self.assertEqual(rules, (EditorRule("ab", "xy"),))


class ExpandedRecurrenceTests(unittest.TestCase):
    def test_triangular_recurrence_matches_closed_form(self):
        system = RecurrenceSystem((
            RecurrenceFunction("F", (BaseCase(0, 0, 1),),
                               lambda n, get: get("F", n - 1) + n, (("F", 1),), start_n=0),
        ))
        results = system.cross_check((("F", 8),))
        self.assertEqual(results["window"].values[("F", 8)], 37)
        self.assertEqual(results["full"].values, results["window"].values)

    def test_three_function_chain_evaluates_in_dependency_order(self):
        h = RecurrenceFunction("H", (BaseCase(0, 0, 1),),
                               lambda n, get: get("H", n - 1) + 1, (("H", 1),), start_n=0)
        g = RecurrenceFunction("G", (), lambda n, get: 2 * get("H", n - 1),
                               (("H", 1),), start_n=1)
        f = RecurrenceFunction("F", (), lambda n, get: get("G", n - 1) + get("H", n - 1),
                               (("G", 1), ("H", 1)), start_n=2)
        system = RecurrenceSystem((f, g, h))
        self.assertEqual(system.topological_names, ("H", "G", "F"))
        self.assertEqual(system.compute((("F", 4),), "window").values[("F", 4)], 10)

    def test_fractional_recurrence_remains_exact(self):
        system = RecurrenceSystem((
            RecurrenceFunction("Q", (BaseCase(0, 0, Fraction(1, 7)),),
                               lambda n, get: get("Q", n - 1) + Fraction(1, 7),
                               (("Q", 1),), start_n=0),
        ))
        result = system.compute((("Q", 4),), "window")
        self.assertEqual(result.values[("Q", 4)], Fraction(5, 7))

    def test_unknown_dependency_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "неизвестная функция"):
            RecurrenceSystem((
                RecurrenceFunction("F", (), lambda n, get: 1, (("MISSING", 1),)),
            ))

    def test_chain_ratio_cancels_common_prefix_exactly(self):
        value = chain_product_ratio(12, 3, 3, lambda n: Fraction(n + 1, n))
        self.assertEqual(value, Fraction(455, 324))


class ExpandedSequenceTests(unittest.TestCase):
    def test_pair_windows_match_bruteforce_on_mixed_signs(self):
        values = [5, -2, 7, 4, -1, 6]
        condition = WindowCondition(2, 3, 0)
        self.assertEqual(analyze_windows(iter(values), condition),
                         verify_windows_bruteforce(values, condition))

    def test_no_matching_windows_have_none_extrema(self):
        result = analyze_windows([1, 1, 1, 1], WindowCondition(2, 7, 0))
        self.assertEqual(result, WindowStats(0, None, None))

    def test_non_integer_stream_value_is_rejected(self):
        with self.assertRaises(TypeError):
            analyze_windows([1, 2, 3.5], WindowCondition(2, 2, 0))


class ExpandedRobotTests(unittest.TestCase):
    def test_single_row_has_one_path(self):
        weights = ((2, 3, 4),)
        result = robot_grid_dp(weights)
        self.assertEqual(result, RobotPathResult(9, 9, 1))
        self.assertTrue(verify_robot_paths_bruteforce(weights, set(), set(), result))

    def test_blocked_start_has_no_path(self):
        weights = ((1, 2), (3, 4))
        result = robot_grid_dp(weights, blocked_cells={(0, 0)})
        self.assertEqual(result, RobotPathResult(None, None, 0))

    def test_non_rectangular_grid_is_rejected(self):
        with self.assertRaises(ValueError):
            robot_grid_dp(((1, 2), (3,)))


class ExpandedProcessTests(unittest.TestCase):
    def test_process_finishing_exactly_at_target_is_active(self):
        rows = [[1, 3, "0"], [2, 4, "1"], [3, 2, "0"]]
        result = solve_task22_processes(rows, 7)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 1)

    def test_process_dependency_cycle_is_rejected(self):
        rows = [[1, 3, "2"], [2, 4, "1"]]
        with self.assertRaisesRegex(ValueError, "цикл"):
            solve_task22_processes(rows, 5)

    def test_unknown_process_dependency_is_rejected(self):
        rows = [[1, 3, "99"]]
        with self.assertRaisesRegex(ValueError, "неизвестного процесса"):
            solve_task22_processes(rows, 2)


class ExpandedDagTests(unittest.TestCase):
    def test_shortest_path_chooses_lower_total(self):
        edges = [(1, 2, 2), (2, 4, 3), (1, 3, 1), (3, 4, 10)]
        result = solve_weighted_dag_helper(edges, 1, 4)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 5)

    def test_decimal_path_floor_is_mathematical(self):
        edges = [(1, 2, "0.1"), (2, 4, "1.1"), (1, 4, "2.9")]
        result = solve_weighted_dag_helper(edges, 1, 4)
        self.assertEqual(result.parameters["distance"], "6/5")
        self.assertEqual(result.answer, 1)

    def test_cycle_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "ациклическим"):
            solve_weighted_dag_helper([(1, 2, 1), (2, 1, 1)], 1, 2)

    def test_unreachable_finish_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "не найден"):
            solve_weighted_dag_helper([(1, 2, 1), (3, 4, 1)], 1, 4)

    def test_non_positive_edge_weight_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "положительными"):
            solve_weighted_dag_helper([(1, 2, 0)], 1, 2)


class ExpandedTask24Tests(unittest.TestCase):
    def test_valid_expression_with_both_operators(self):
        result = solve_task24_longest_expression("60*7-8")
        self.assertEqual(result.answer, 6)

    def test_zero_can_be_an_operand(self):
        result = solve_task24_longest_expression("0*0")
        self.assertEqual(result.answer, 3)

    def test_leading_zero_does_not_extend_fragment(self):
        result = solve_task24_longest_expression("00")
        self.assertEqual(result.answer, 1)

    def test_consecutive_operators_break_expression(self):
        result = solve_task24_longest_expression("6--7")
        self.assertEqual(result.answer, 1)

    def test_invalid_symbols_are_skipped_not_guessed(self):
        result = solve_task24_longest_expression("60A7")
        self.assertEqual(result.answer, 2)


class ExpandedMaskTests(unittest.TestCase):
    def test_single_wildcard_even_numbers_are_sorted(self):
        result = solve_task25_mask("1?", 2, 99)
        self.assertEqual(result.parameters["matches"], [10, 12, 14, 16, 18])
        self.assertEqual(result.answer.splitlines()[0], "10 5")

    def test_question_mark_matches_exactly_one_digit(self):
        result = solve_task25_mask("?5", 5, 99)
        self.assertEqual(result.parameters["matches"], list(range(15, 100, 10)))

    def test_star_can_match_empty_sequence(self):
        result = solve_task25_mask("*3", 3, 100)
        self.assertEqual(result.parameters["matches"], [3, 33, 63, 93])

    def test_zero_divisor_is_rejected(self):
        with self.assertRaises(ValueError):
            solve_task25_mask("1?", 0, 99)

    def test_invalid_mask_character_is_rejected(self):
        with self.assertRaises(ValueError):
            solve_task25_mask("1A?", 3, 999)

    def test_small_semiprime_search_returns_sorted_prime_pairs(self):
        result = solve_task25_semiprimes(0, how_many=3, max_factor=200)
        self.assertEqual(
            result.parameters["found"],
            [(26569, 163), (27221, 163), (27889, 167)],
        )



class ExpandedServerLogTests(unittest.TestCase):
    def test_backup_sizes_before_cutoff_are_summed(self):
        log = """4 100
01:00:00 10 60
02:00:00 20 50
03:00:00 20 60
13:00:00 10 70"""
        result = solve_task26_server_log(log)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "10 110")

    def test_client_total_tie_uses_smallest_identifier(self):
        log = """2 100
01:00:00 9 10
02:00:00 3 10"""
        result = solve_task26_server_log(log)
        self.assertEqual(result.answer, "3 0")

    def test_capacity_is_exceeded_only_when_sum_is_greater(self):
        log = """3 100
01:00:00 1 50
02:00:00 1 50
03:00:00 2 1"""
        result = solve_task26_server_log(log)
        self.assertEqual(result.parameters["backups_before_cutoff"], [100])

    def test_declared_record_count_must_match(self):
        log = """2 100
01:00:00 1 20"""
        with self.assertRaisesRegex(ValueError, "корректно прочитано"):
            solve_task26_server_log(log)

    def test_empty_server_log_is_rejected(self):
        with self.assertRaises(ValueError):
            solve_task26_server_log("")


class ExpandedClusteringTests(unittest.TestCase):
    def test_single_cluster_uses_unique_energy_median(self):
        rows = [
            [0, 0, 1, 0, 1, "II"],
            [3, 4, 2, 0, 1, "II"],
            [0, 4, 3, 0, 1, "I"],
        ]
        result = solve_task27_particles(rows, k=1, radius=10, feature="II")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "50000 20000")

    def test_unselected_feature_has_zero_pair_distance(self):
        rows = [
            [0, 0, 1, 0, 1, "I"],
            [3, 4, 2, 0, 1, "I"],
            [0, 4, 3, 0, 1, "I"],
        ]
        result = solve_task27_particles(rows, k=1, radius=10, feature="II")
        self.assertEqual(result.parameters["q1"], 0.0)

    def test_invalid_rows_without_six_columns_are_rejected(self):
        with self.assertRaises(ValueError):
            solve_task27_particles([[1, 2, 3, 4, 5]], k=1)

    def test_wrong_cluster_count_is_rejected(self):
        rows = [
            [0, 0, 1, 0, 1, "II"],
            [1, 0, 3, 0, 1, "II"],
            [2, 0, 5, 0, 1, "II"],
        ]
        with self.assertRaisesRegex(ValueError, "ожидалось 2 кластер"):
            solve_task27_particles(rows, k=2, radius=0.1)

    def test_non_unique_energy_median_is_rejected(self):
        rows = [
            [0, 0, 1, 0, 1, "II"],
            [1, 0, 1, 0, 1, "II"],
        ]
        with self.assertRaisesRegex(ValueError, "не единственен"):
            solve_task27_particles(rows, k=1, radius=1)


class ExpandedParaphraseTests(unittest.TestCase):
    def test_task2_truth_table_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №2: Построить таблицу истинности логической функции.", exam="approved2027")
        self.assertEqual(ir.subtype, "truth_table_column_order")

    def test_task4_fano_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №4: Проверить набор кодовых слов на выполнение условия Фано.", exam="approved2027")
        self.assertEqual(ir.subtype, "binary_prefix_code")

    def test_task7_audio_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №7: Рассчитать информационный объём аудиозаписи по частоте дискретизации.", exam="approved2027")
        self.assertEqual(ir.subtype, "audio_information_volume")

    def test_task8_word_index_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №8: Определить номер слова в алфавитном порядке.", exam="approved2027")
        self.assertEqual(ir.subtype, "word_index")

    def test_task9_spreadsheet_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №9: Отобрать записи электронной таблицы по натуральным числам в строках.", exam="approved2027")
        self.assertEqual(ir.subtype, "spreadsheet_row_filter")

    def test_task10_odt_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №10: В главе II ODT-файла подсчитать отдельное слово «и».", exam="approved2027")
        self.assertEqual(ir.subtype, "document_chapter_word_count")

    def test_task13_ipv4_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №13: По IPv4-адресу узла и маске подсети определить адрес сети.", exam="approved2027")
        self.assertEqual(ir.subtype, "ipv4_network_address")

    def test_task14_base_conversion_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №14: Перевести значение выражения в шестнадцатеричную систему счисления.", exam="approved2027")
        self.assertEqual(ir.subtype, "base_conversion")

    def test_task16_recurrence_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №16: Найдите значение рекуррентной функции при заданном n.", exam="approved2027")
        self.assertEqual(ir.subtype, "recurrence_evaluation")

    def test_task23_executor_paraphrase_classifies(self):
        ir = classify_task_ir("В формулировке задания №23: Исполнитель преобразует число командами «Прибавь 1» и «Поменяй местами цифры».", exam="approved2027")
        self.assertEqual(ir.subtype, "executor_program_count")


class ExpandedNegativeClassificationTests(unittest.TestCase):
    def test_mixed_task7_domains_require_clarification(self):
        ir = classify_task_ir("В задании №7 смешаны частота дискретизации аудио и размер растрового изображения.", exam="approved2027")
        self.assertIsNone(ir.subtype)

    def test_task13_executor_marker_does_not_override_ipv4_map(self):
        ir = classify_task_ir("В задании №13 исполнитель прибавляет 1 и меняет местами цифры.", exam="approved2027")
        self.assertIsNone(ir.subtype)

    def test_task8_truth_table_wording_does_not_claim_word_index(self):
        ir = classify_task_ir("В задании №8 слово встречается в таблице истинности логической функции.", exam="approved2027")
        self.assertIsNone(ir.subtype)

    def test_task4_truth_table_wording_does_not_claim_fano(self):
        ir = classify_task_ir("В задании №4 требуется таблица истинности логического выражения.", exam="approved2027")
        self.assertIsNone(ir.subtype)

    def test_task19_ip_marker_does_not_claim_game_solver(self):
        ir = classify_task_ir("В задании №19 указан IP-адрес узла и маска сети.", exam="approved2027")
        self.assertIsNone(ir.subtype)


class ExpandedCliTests(unittest.TestCase):
    def _run_cli(self, args, stdin=None):
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, str(ROOT / "EGE2027.py"), *args],
            cwd=ROOT, input=stdin, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, timeout=15,
        )

    def test_cli_help_exits_successfully(self):
        result = self._run_cli(["--help"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--smoke", result.stdout)

    def test_cli_smoke_uses_approved_ipv4_route(self):
        result = self._run_cli(["--smoke"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ответ 336", result.stdout)

    def test_cli_catalog_shows_approved_ipv4_title(self):
        result = self._run_cli(["catalog", "--exam", "approved2027"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("IPv4", result.stdout)

    def test_cli_solve_text_argument_returns_expected_answer(self):
        text = "Задание №13. Сеть задана IP-адресом узла 95.106.135.150 и маской 255.255.255.0. Найдите IP-адрес сети и сумму октетов."
        result = self._run_cli(["solve", "--task", "13", "--exam", "approved2027", "--text", text])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("336", result.stdout)

    def test_cli_reads_condition_from_stdin(self):
        text = "Задание №13. Сеть задана IP-адресом узла 95.106.135.150 и маской 255.255.255.0. Найдите IP-адрес сети и сумму октетов."
        result = self._run_cli(["solve", "--task", "13", "--exam", "approved2027"], stdin=text)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("336", result.stdout)


class ExpandedCrossCuttingTests(unittest.TestCase):
    def test_verify_code_accepts_matching_integer_output(self):
        ok, detail = verify_code("print(7 * 8)", "56")
        self.assertTrue(ok, detail)

    def test_verify_code_rejects_mismatching_output(self):
        ok, _ = verify_code("print(7 * 8)", "55")
        self.assertFalse(ok)

    def test_verify_code_rejects_dynamic_execution(self):
        ok, detail = verify_code("exec('print(1)')", "1")
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_verify_code_rejects_unsupported_import(self):
        ok, detail = verify_code("import os\nprint(1)", "1")
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_verify_code_rejects_malformed_python(self):
        ok, detail = verify_code("if True print(1)", "1")
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_verify_code_rejects_wrong_expected_output_type(self):
        ok, detail = verify_code("print('done')", "other")
        self.assertFalse(ok)
        self.assertTrue(detail)

    def test_task_ir_json_shape_is_stable(self):
        ir = classify_task_ir("Задание №13. IP-адрес и маска подсети.", exam="approved2027")
        data = ir.to_dict()
        self.assertEqual(data["schema"], "ege2027.task-ir.v2")
        self.assertEqual(data["task_number"], 13)
        self.assertEqual(data["subtype"], "ipv4_network_address")


if __name__ == "__main__":
    unittest.main()
