"""Синтетические проверки реляционного решателя №3 и загрузчиков."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from ege2027.task3_relational import (
    JoinQuery, load_csv_relation, load_zip_csv_relation, load_xml_relation,
    relation_from_rows, solve_join_aggregate, verify_join_aggregate_bruteforce,
)


class Task3RelationalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.left = relation_from_rows("departments", ["dept_id", "name"], [[1, "A"], [2, "B"]])
        self.right = relation_from_rows("sales", ["dept", "amount", "kind"],
                                        [[1, 10, "retail"], [1, 15, "retail"],
                                         [2, 7, "wholesale"], [3, 100, "retail"]])

    def test_join_sum_filter_bruteforce_and_codegen(self) -> None:
        query = JoinQuery("dept_id", "dept", "amount", "sum",
                          filter_column="kind", filter_value="retail")
        result = solve_join_aggregate(self.left, self.right, query)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "25")
        self.assertTrue(verify_join_aggregate_bruteforce(self.left, self.right, query, 25))
        namespace: dict[str, object] = {}
        exec(result.code, namespace)
        self.assertEqual(namespace["answer"], 25)

    def test_grouped_max_and_duplicate_keys(self) -> None:
        query = JoinQuery("dept_id", "dept", "amount", "max", group_column="kind")
        result = solve_join_aggregate(self.left, self.right, query)
        self.assertEqual(result.parameters["groups"], {"retail": 15, "wholesale": 7})
        plain = JoinQuery("dept_id", "dept", "amount", "sum")
        self.assertTrue(verify_join_aggregate_bruteforce(self.left, self.right, plain, 32))

    def test_csv_and_zip_csv_loaders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            csv_path = root / "items.csv"
            csv_path.write_text("id,name\n1,alpha\n2,beta\n", encoding="utf-8")
            self.assertEqual(len(load_csv_relation(csv_path).rows), 2)
            zip_path = root / "tables.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("data/items.csv", "id,name\n1,alpha\n")
            self.assertEqual(load_zip_csv_relation(zip_path, "data/items.csv").rows[0]["name"], "alpha")
            with self.assertRaises(ValueError):
                load_zip_csv_relation(zip_path, "../items.csv")

    def test_xml_loader_and_invalid_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "items.xml"
            path.write_text("<root><row><id>1</id><name>alpha</name></row></root>", encoding="utf-8")
            self.assertEqual(load_xml_relation(path, "row").rows[0]["id"], "1")
        with self.assertRaises(ValueError):
            solve_join_aggregate(self.left, self.right, JoinQuery("absent", "dept", "amount"))


if __name__ == "__main__":
    unittest.main()
