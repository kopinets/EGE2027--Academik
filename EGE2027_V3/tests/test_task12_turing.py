"""Тесты интерпретатора машины Тьюринга задачи №12."""
import io
import unittest
from contextlib import redirect_stdout
from dataclasses import replace

from ege2027.solvers_v4_tasks import (
    run_turing_machine,
    solve_task12_turing,
    verify_turing_run,
)


class TuringMachineTests(unittest.TestCase):
    def test_unary_increment_and_generated_code(self):
        transitions = {
            ("q0", "1"): ("1", 1, "q0"),
            ("q0", " "): ("1", 0, "halt"),
        }
        result = solve_task12_turing("111", transitions, "q0", ("halt",))
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "1111")
        output = io.StringIO()
        with redirect_stdout(output):
            exec(result.code, {})
        self.assertEqual(output.getvalue().strip(), "1111")

    def test_machine_can_extend_tape_to_the_left(self):
        transitions = {
            ("q0", "1"): ("1", -1, "q1"),
            ("q1", " "): ("X", 0, "halt"),
        }
        result = run_turing_machine("1", transitions, "q0", ("halt",))
        self.assertEqual(result.tape, {-1: "X", 0: "1"})
        self.assertTrue(verify_turing_run("1", transitions, "q0", result, ("halt",)))

    def test_missing_transition_is_a_halt(self):
        result = run_turing_machine("101", {}, "q0")
        self.assertEqual(result.steps, 0)
        self.assertEqual(result.tape, {0: "1", 1: "0", 2: "1"})

    def test_cycle_is_stopped_by_step_budget(self):
        transitions = {("q0", "1"): ("1", 0, "q0")}
        with self.assertRaises(TimeoutError):
            run_turing_machine("1", transitions, "q0", max_steps=5)

    def test_tampered_trace_fails_independent_verification(self):
        transitions = {("q0", "1"): ("0", 0, "halt")}
        result = run_turing_machine("1", transitions, "q0", ("halt",))
        broken = replace(result, trace=(( "q0", 0, "1", "1", 0, "halt"),))
        self.assertFalse(verify_turing_run("1", transitions, "q0", broken, ("halt",)))


if __name__ == "__main__":
    unittest.main()
