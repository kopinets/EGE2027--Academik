import unittest
from collections import defaultdict

from ege2027.topological_order import deterministic_kahn_order


class TopologicalHeapTests(unittest.TestCase):
    def test_wide_dag_order_is_lexicographic_and_complete(self):
        nodes = tuple(str(i) for i in range(20000))
        outgoing = defaultdict(list, {node: [] for node in nodes})
        indegree = {node: 0 for node in nodes}
        result = deterministic_kahn_order(nodes, outgoing, indegree)
        self.assertEqual(result, tuple(sorted(nodes, key=str)))
        self.assertEqual(len(result), len(nodes))

    def test_ready_queue_remains_stable_and_respects_edges(self):
        nodes = ("z", "a", "m", "b")
        outgoing = defaultdict(list, {node: [] for node in nodes})
        indegree = {node: 0 for node in nodes}
        for left, right in (("z", "b"), ("a", "b"), ("m", "z")):
            outgoing[left].append(right)
            indegree[right] += 1
        result = deterministic_kahn_order(nodes, outgoing, indegree)
        self.assertEqual(result, ("a", "m", "z", "b"))
        position = {node: index for index, node in enumerate(result)}
        self.assertLess(position["z"], position["b"])
        self.assertLess(position["a"], position["b"])
        self.assertLess(position["m"], position["z"])


if __name__ == "__main__":
    unittest.main()
