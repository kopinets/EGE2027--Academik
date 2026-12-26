import unittest
from fractions import Fraction
from types import SimpleNamespace as NS

from ege2027.bounded_recurrence import compute_iterative_window


class System:
    def __init__(self, *functions):
        self.functions = functions
        self.by_name = {f.name: f for f in functions}

    def _base_value(self, f, n):
        for b in f.bases:
            if b.first <= n <= b.last:
                return b.value
        return None


class BoundedWindowTests(unittest.TestCase):
    def test_long_step_three_chain_with_two_consumers(self):
        bases = tuple(NS(first=n, last=n, value=n + 2) for n in range(21))
        g = NS(name="G", bases=bases, start_n=0, dependencies=(("G", 3),),
               recurrence=lambda n, get: get("G", n - 3) + 1)
        f_calls = []
        f = NS(name="F", bases=(), start_n=3, dependencies=(("G", 3),),
               recurrence=lambda n, get: (f_calls.append(n) or 3 * get("G", n - 3) + 7))
        values, kept = compute_iterative_window(System(g, f), (("F", 37811), ("G", 37808)))
        self.assertEqual(values[("F", 37811)], 37861)
        self.assertEqual(values[("G", 37808)], 12618)
        self.assertEqual(f_calls, [37811])
        self.assertLess(kept, 20)

    def test_fraction_base_value_is_preserved(self):
        f = NS(name="F", bases=(NS(first=0, last=0, value=Fraction(1, 2)),),
               start_n=0, dependencies=(), recurrence=lambda n, get: 1)
        values, _ = compute_iterative_window(System(f), (("F", 0),))
        self.assertEqual(values[("F", 0)], Fraction(1, 2))

    def test_forward_dependency_rejected(self):
        f = NS(name="F", bases=(), start_n=0, dependencies=(("F", 1),),
               recurrence=lambda n, get: get("F", n + 1))
        with self.assertRaisesRegex(ValueError, "forward"):
            compute_iterative_window(System(f), (("F", 3),))

    def test_missing_target_rejected(self):
        f = NS(name="F", bases=(), start_n=5, dependencies=(), recurrence=lambda n, get: 1)
        with self.assertRaisesRegex(ValueError, "not computed"):
            compute_iterative_window(System(f), (("F", 2),))

    def test_reversed_function_declarations_are_warmed_topologically(self):
        h = NS(name="H", bases=(NS(first=0, last=0, value=2),), start_n=0,
               dependencies=(("H", 1),), recurrence=lambda n, get: get("H", n - 1) + 1)
        g = NS(name="G", bases=(), start_n=1, dependencies=(("H", 1),),
               recurrence=lambda n, get: 2 * get("H", n - 1))
        f = NS(name="F", bases=(), start_n=2, dependencies=(("G", 1), ("H", 1)),
               recurrence=lambda n, get: get("G", n - 1) + get("H", n - 1))
        values, kept = compute_iterative_window(System(f, g, h), (("F", 4),))
        self.assertEqual(values[("F", 4)], 13)
        self.assertLessEqual(kept, 6)


if __name__ == "__main__":
    unittest.main()
