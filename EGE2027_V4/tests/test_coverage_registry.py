from pathlib import Path
import unittest

from ege2027.catalog import CATALOG, catalog_for_exam
from ege2027.coverage_registry import (
    ALLOWED_STATUSES,
    EXAM_KEYS,
    TASK_REGISTRY,
    status_map_for_exam,
    get_task_coverage,
    validate_registry,
)
from tools.generate_coverage_docs import render_coverage_markdown, write_coverage_docs


ROOT = Path(__file__).resolve().parents[1]


class CoverageRegistryTests(unittest.TestCase):
    def test_all_27_positions_are_present(self):
        self.assertEqual(sorted(TASK_REGISTRY), list(range(1, 28)))

    def test_every_record_has_required_nonempty_fields(self):
        self.assertEqual(validate_registry(), [])
        for number, record in TASK_REGISTRY.items():
            with self.subTest(task=number):
                for key in ("subtypes", "parser", "solver", "verifier", "input_formats", "status", "description", "exam_years"):
                    self.assertTrue(record[key], f"№{number}: {key} is empty")

    def test_statuses_are_valid_for_each_exam_map(self):
        for exam in EXAM_KEYS:
            statuses = status_map_for_exam(exam)
            self.assertEqual(sorted(statuses), list(range(1, 28)))
            self.assertTrue(set(statuses.values()) <= ALLOWED_STATUSES)

    def test_catalog_uses_registry_statuses(self):
        self.assertEqual({n: pair[1] for n, pair in CATALOG.items()}, status_map_for_exam("approved2027"))
        for exam in ("approved2027", "legacy2026", "perspective"):
            catalog = catalog_for_exam(exam)
            self.assertEqual({n: pair[1] for n, pair in catalog.items()}, status_map_for_exam(exam))

    def test_order62_approved_supported_subset_matches_registered_solvers(self):
        supported = {number for number, (_, status) in CATALOG.items() if status == "supported"}
        self.assertEqual(supported, {1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 23, 24, 26})

    def test_order62_new_subtypes_are_supported_and_legacy_statuses_stay_separate(self):
        expected = {
            5: "ternary_maximum_input_for_result_over_337",
            6: "turtle_polygon_area",
            7: "maximum_image_files_in_packet",
            8: "hexadecimal_adjacent_B_count",
            12: "turing_machine",
            23: "add_last_digit_program_count",
            24: "radix18_delimited_maximum_substring",
            26: "internet_shop_monthly_salary",
        }
        for number, subtype in expected.items():
            with self.subTest(task=number):
                record = get_task_coverage(number, "approved2027")
                self.assertEqual(record["status"], "supported")
                self.assertIn(subtype, record["subtypes"])
        self.assertEqual(get_task_coverage(5, "legacy2026")["status"], "helper_only")
        self.assertEqual(get_task_coverage(6, "legacy2026")["status"], "helper_only")
        self.assertEqual(get_task_coverage(24, "legacy2026")["status"], "file_partial")
        for exam in EXAM_KEYS:
            self.assertEqual(get_task_coverage(27, exam)["status"], "not_ready")

    def test_generated_coverage_document_is_current(self):
        document = ROOT / "docs" / "COVERAGE_1_27.md"
        self.assertTrue(document.exists())
        expected = render_coverage_markdown()
        self.assertEqual(document.read_text(encoding="utf-8"), expected)
        write_coverage_docs(document)
        self.assertEqual(document.read_text(encoding="utf-8"), expected)

    def test_legacy_manual_coverage_tables_are_removed(self):
        docs = ROOT / "docs"
        for name in ("COVERAGE.md", "EGE2027_MAP.md", "TEST_MATRIX_V4.md"):
            with self.subTest(file=name):
                self.assertFalse((docs / name).exists())

    def test_task26_integer_sorting_approved_and_server_log_perspective(self):
        record = TASK_REGISTRY[26]
        self.assertEqual(
            record["solver"],
            "task26_integer_sorting.solve_task26_integer_file; task26_ecommerce.solve_task26_ecommerce_file",
        )
        self.assertEqual(record["status"], "supported")
        approved = get_task_coverage(26, "approved2027")
        legacy = get_task_coverage(26, "legacy2026")
        perspective = get_task_coverage(26, "perspective")
        self.assertEqual(approved["status"], "supported")
        self.assertEqual(approved["subtypes"], ["integer_sorting", "internet_shop_monthly_salary"])
        self.assertEqual(
            approved["verifier"],
            "task26_integer_sorting.verify_task26_integer_bruteforce; task26_ecommerce.verify_task26_ecommerce_bruteforce",
        )
        self.assertEqual(legacy["status"], "not_ready")
        self.assertEqual(legacy["solver"], "not_implemented")
        self.assertEqual(perspective["status"], "supported")
        self.assertEqual(perspective["solver"], "task26_server_log.solve_task26")
        self.assertEqual(perspective["verifier"], "task26_server_log.verify_task26_bruteforce")

    def test_task26_ecommerce_subtype_has_runtime_verifier(self):
        record = TASK_REGISTRY[26]
        self.assertIn("internet_shop_monthly_salary", record["subtypes"])
        self.assertIn("task26_ecommerce.solve_task26_ecommerce_file", record["solver"])
        self.assertIn("task26_ecommerce.verify_task26_ecommerce_bruteforce", record["verifier"])
        self.assertEqual(record["verifier_kind"], "runtime_independent")
        self.assertIn("txt", record["input_formats"])

    def test_task24_radix18_file_subtype_has_runtime_verifier(self):
        record = TASK_REGISTRY[24]
        self.assertIn("radix18_delimited_maximum_substring", record["subtypes"])
        self.assertIn("task24_radix18.solve_task24_radix18_file", record["solver"])
        self.assertEqual(record["verifier"], "task24_radix18.verify_task24_radix18_bruteforce")
        self.assertEqual(record["verifier_kind"], "runtime_independent")
        self.assertIn("txt", record["input_formats"])

    def test_task1_tui_ods_and_unique_verifier_are_registered(self):
        record = TASK_REGISTRY[1]
        self.assertIn("tui", record["input_formats"])
        self.assertIn("ods", record["input_formats"])
        self.assertIn("solvers_v4_tasks.solve_task1_graph", record["solver"])
        self.assertIn("solvers_v4_tasks.verify_task1_uniqueness", record["verifier"])
        self.assertIn("order63_variant_solvers.verify_order63_task1_unique", record["verifier"])
        self.assertEqual(record["status"], "supported")
        self.assertEqual(get_task_coverage(1, "legacy2026")["status"], "partial")
        self.assertEqual(get_task_coverage(2, "approved2027")["status"], "supported")
        self.assertEqual(get_task_coverage(2, "legacy2026")["status"], "partial")
        self.assertIn("turing_minimum_input_search", get_task_coverage(12, "perspective")["subtypes"])


if __name__ == "__main__":
    unittest.main()
