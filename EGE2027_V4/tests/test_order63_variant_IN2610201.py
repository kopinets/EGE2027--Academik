from __future__ import annotations

import unittest

from ege2027.engine import solve_text
from ege2027.model import SolutionStatus
from ege2027.order63_variant_solvers import (
    load_order63_fixture, solve_order63_task1_mapping, solve_order63_task1_from_fixture,
    trace_order64_task12_inputs,
    solve_order63_task2_from_fixture, solve_order63_task11, solve_order63_task12_minimum_input,
    solve_order63_task12_from_fixture, verify_order63_task1_unique, verify_order63_task2,
    verify_order63_task11_bitstream, verify_order63_task12_no_preimage,
    _transitions_from_turing_table,
)


class Order63VariantTests(unittest.TestCase):
    def test_task1_actual_photo_reading_is_diagnostic_not_solved(self):
        result = solve_order63_task1_from_fixture()
        self.assertEqual(result.status, SolutionStatus.DIAGNOSTIC)
        self.assertIsNone(result.answer)
        self.assertEqual(result.parameters["table_degree_sequence"], [2,2,3,3,3,3,6])
        self.assertEqual(result.parameters["scheme_degree_sequence"], [3,3,3,3,3,3,6])
        self.assertEqual(result.parameters["table_edge_count"], 11)
        self.assertEqual(result.parameters["scheme_edge_count"], 12)
        self.assertEqual(result.parameters["scheme_edge_surplus"], 1)
        self.assertEqual(result.parameters["candidate_missing_table_edge_to_match_degrees"], [2,6])
        self.assertEqual(result.parameters["scheme_mismatch_count"], 2)
        self.assertIn("ребро 2–6", result.parameters["owner_question"])
        self.assertEqual(
            result.parameters["candidate_missing_scheme_perimeter_edges"],
            [["E","F"],["F","G"],["G","A"],["A","B"],["B","D"],["D","E"]],
        )
        self.assertEqual(result.parameters["asymmetric_printed_star_pairs"], [[7,2],[7,3]])
        self.assertEqual(result.parameters["valid_isomorphism_count"], 0)

    def test_task1_engine_reads_explicit_adjacency_and_scheme_edges(self):
        data = load_order63_fixture("task01_graph.json")
        lines = ["Задание №1. Матрица смежности:"]
        for number, row in zip(data["table_vertices"], data["table_adjacency"]):
            neighbors = " ".join(f"{i + 1}*" for i, value in enumerate(row) if value)
            lines.append(f"{number}: {neighbors}")
        lines.append("Рёбра схемы: " + ", ".join(f"{a}-{b}" for a,b in data["scheme_edges"]))
        lines.append("Вопрос: какие номера таблицы соответствуют E и F?")
        result = solve_text("\n".join(lines), 1)
        self.assertEqual(result.status, SolutionStatus.DIAGNOSTIC)
        self.assertIsNone(result.answer)
        self.assertEqual(result.parameters["table_edge_count"], 11)

    def test_task1_parser_symmetrizes_one_sided_stars_and_records_them(self):
        fixture = load_order63_fixture("task01_graph.json")
        lines = ["Задание №1. Матрица смежности:"]
        for number, neighbors in fixture["raw_printed_neighbors"].items():
            lines.append(f"{number}: " + " ".join(f"{n}*" for n in neighbors))
        lines.append("Рёбра схемы: " + ", ".join(f"{a}-{b}" for a,b in fixture["scheme_edges"]))
        lines.append("Вопрос: какие номера таблицы соответствуют E и F?")
        result = solve_text("\n".join(lines), 1)
        self.assertEqual(result.status, SolutionStatus.DIAGNOSTIC)
        self.assertEqual(result.parameters["asymmetric_printed_star_pairs"], [[7,2],[7,3]])
        self.assertEqual(result.parameters["table_degree_sequence"], [2,2,3,3,3,3,6])
        self.assertEqual(result.parameters["table_edge_count"], 11)

    def test_task1_candidate_matrix_edge_2_6_restores_isomorphism_but_not_unique_EF(self):
        fixture = load_order63_fixture("task01_graph.json")
        matrix = [list(row) for row in fixture["table_adjacency"]]
        matrix[1][5] = matrix[5][1] = 1
        result = solve_order63_task1_mapping(
            matrix, fixture["scheme_vertices"], fixture["scheme_edges"], ("E","F")
        )
        self.assertEqual(result.status, SolutionStatus.AMBIGUOUS)
        self.assertIsNone(result.answer)

    def test_task1_unique_requested_pair_even_when_mapping_is_symmetric(self):
        path = ((0,1,0),(1,0,1),(0,1,0))
        result = solve_order63_task1_mapping(path, ("A","B","C"),
                                             (("A","B"),("B","C")), ("A","C"))
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, "13")
        self.assertTrue(verify_order63_task1_unique(
            path, ("A","B","C"), (("A","B"),("B","C")), ("A","C"), "13"
        ))

    def test_task1_ambiguous_pair_and_invalid_matrix(self):
        path = ((0,1,0),(1,0,1),(0,1,0))
        ambiguous = solve_order63_task1_mapping(path, ("A","B","C"),
                                                (("A","B"),("B","C")), ("A","B"))
        self.assertEqual(ambiguous.status, SolutionStatus.AMBIGUOUS)
        invalid = solve_order63_task1_mapping(((0,1),(0,0)), ("A","B"), (("A","B"),), ("A","B"))
        self.assertEqual(invalid.status, SolutionStatus.NEEDS_INPUT)

    def test_task2_fixture_and_engine_return_unique_yzxw(self):
        fixture = load_order63_fixture("task02_boolean.json")
        result = solve_order63_task2_from_fixture()
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, "yzxw")
        self.assertTrue(verify_order63_task2(fixture["formula"], fixture["fragment"], "yzxw"))
        text = (
            "Задание №2.\n"
            f"F = {fixture['formula']}\n"
            "Таблица:\n"
            "0 0 0 _ | 1\n"
            "_ 1 0 0 | 0\n"
            "1 0 _ 1 | 0\n"
        )
        routed = solve_text(text, 2)
        self.assertEqual(routed.status, SolutionStatus.SOLVED)
        self.assertEqual(routed.answer, "yzxw")

    def test_task2_ambiguous_and_malformed_fragments_do_not_guess(self):
        from ege2027.solvers_v3 import solve_task2_truth_table
        expression = "x ∨ (y → z) ∧ ¬(w ≡ x)"
        ambiguous_rows = [[None,None,None,None,0] for _ in range(3)]
        with self.assertRaises(ValueError):
            solve_task2_truth_table(expression, ambiguous_rows, variables=["w","x","y","z"])
        with self.assertRaises(ValueError):
            solve_task2_truth_table(expression, [[0,0,1]], variables=["w","x","y","z"])

    def test_task11_both_storage_interpretations_are_explicit(self):
        result = solve_order63_task11(8300, 3452, 131)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, 21)
        self.assertEqual(result.parameters["bits_per_symbol"], 14)
        self.assertEqual(result.parameters["bytes_per_serial_at_primary_answer"], 37)
        self.assertEqual(result.parameters["total_bytes_at_primary_answer"], 127724)
        self.assertEqual(result.parameters["total_bytes_at_next_length"], 134628)
        self.assertEqual(result.parameters["alternative_continuous_bitstream_max_length"], 22)
        self.assertEqual(result.parameters["alternative_bitstream_used_bits"], 1063216)
        self.assertTrue(verify_order63_task11_bitstream(8300, 3452, 131, 22))
        self.assertFalse(verify_order63_task11_bitstream(8300, 3452, 131, 23))

    def test_task11_engine_keeps_primary_contract(self):
        text = (
            "Задание №11. Серийный номер составляется из 8300 символов. "
            "Хранится 3452 номера, память — 131 Кбайт. "
            "Найдите максимальную длину серийного номера."
        )
        result = solve_text(text, 11)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, 21)
        self.assertEqual(result.parameters["alternative_continuous_bitstream_max_length"], 22)

    def test_task12_fixture_1028_has_no_valid_positive_preimage(self):
        result = solve_order63_task12_from_fixture()
        self.assertEqual(result.status, SolutionStatus.CONTRADICTION)
        self.assertIsNone(result.answer)
        self.assertEqual(result.parameters["target_decimal"], 1028)
        self.assertEqual(result.parameters["target_binary"], "10000000100")
        self.assertEqual(result.parameters["valid_preimage_count"], 0)
        self.assertEqual(
            result.parameters["critical_cells_to_verify"],
            ["q1/1", "q2/0", "q2/1", "q3/0", "q3/1"],
        )
        self.assertIn("q1/1", result.parameters["owner_question"])
        fixture = load_order63_fixture("task12_turing.json")
        self.assertTrue(verify_order63_task12_no_preimage(
            1028, _transitions_from_turing_table(fixture)
        ))

    def test_task12_trace_five_neighbouring_inputs_and_parity(self):
        traces = trace_order64_task12_inputs()
        self.assertEqual(
            [(x["source_decimal"], x["source_binary"], x["raw_tape"], x["compacted_decimal"], x["contiguous"])
             for x in traces],
            [
                (1026, "10000000010", "1000000001λ1", 1027, False),
                (1027, "10000000011", "10000000011", 1027, True),
                (1028, "10000000100", "1000000010λ1", 1029, False),
                (1029, "10000000101", "10000000101", 1029, True),
                (1030, "10000000110", "1000000011λ1", 1031, False),
            ],
        )
        self.assertEqual([x["steps"] for x in traces], [3,1,3,1,3])
        self.assertEqual([x["halt_state"] for x in traces], ["q3","q1","q3","q1","q3"])
        self.assertTrue(all(int(x["compacted_decimal"]) % 2 == 1 for x in traces))
        self.assertTrue(all((x["continuous_binary_output"] is not None) == (x["source_decimal"] % 2 == 1)
                            for x in traces))

    def test_task12_critical_cells_and_global_parity_rule(self):
        fixture = load_order63_fixture("task12_turing.json")
        self.assertEqual(
            fixture["critical_cells_to_verify"],
            ["q1/1", "q2/0", "q2/1", "q3/0", "q3/1"],
        )
        traces = trace_order64_task12_inputs(range(1, 257))
        for trace in traces:
            self.assertEqual(
                int(trace["compacted_decimal"]) % 2,
                1,
                f"Input {trace['source_decimal']} produced a non-odd compacted tape",
            )

    def test_task12_boundary_target_1025_has_minimum_source_1025(self):
        fixture = load_order63_fixture("task12_turing.json")
        fixture["target_decimal"] = 1025
        fixture["target_binary"] = "10000000001"
        result = solve_order63_task12_minimum_input(fixture)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, 1025)
        self.assertEqual(result.parameters["source_binary"], "10000000001")

    def test_task12_incomplete_transition_table_stays_needs_input(self):
        fixture = load_order63_fixture("task12_turing.json")
        del fixture["transition_table"]["q1"]["0"]
        result = solve_order63_task12_minimum_input(fixture)
        self.assertEqual(result.status, SolutionStatus.NEEDS_INPUT)
        self.assertIsNone(result.answer)

    def test_task12_engine_routes_only_when_transition_data_are_present(self):
        text = (
            "Задание №12. Машина Тьюринга. "
            "q0: λ→(λ,L,q1), 0→(1,L,q1), 1→(0,L,q1). "
            "q1: λ→(λ,R,q2), 0→(λ,R,q3), 1→останов. "
            "q2: λ→(0,S,q3), 0→нет, 1→нет. q3: λ→(1,S,q3), 0→нет, 1→нет. "
            "Результат 1028. Найдите минимальное исходное число."
        )
        result = solve_text(text, 12, exam="perspective")
        self.assertEqual(result.status, SolutionStatus.CONTRADICTION)
        self.assertIsNone(result.answer)


if __name__ == "__main__":
    unittest.main()
