import unittest
from ege2027.legacy import solve_task17_pairs, solve_task18_robot, solve_dijkstra_helper
from ege2027.solvers_v3 import solve_task13_ip_mask

class LegacyRegressionTests(unittest.TestCase):
    def test_task13_subnet(self):
        self.assertEqual(solve_task13_ip_mask("192.168.159.86", "255.255.252.0").answer, 192+168+156+0)

    def test_task17_adjacent_pairs(self):
        r=solve_task17_pairs([1,33,2,34,3,35],33)
        self.assertEqual(r.answer,"3 37")

    def test_task18_grid(self):
        values=[[3,1,4],[5,9,2],[6,8,7]]
        r=solve_task18_robot(values,set(),set())
        self.assertEqual(r.status,"solved")

    def test_legacy_dijkstra_helper(self):
        r=solve_dijkstra_helper([("A","B",5),("A","C",2),("C","B",1),("B","D",5)],"A","D",False)
        self.assertEqual(r.answer,8)
        self.assertEqual(r.parameters["path"],["A","C","B","D"])

if __name__=="__main__":unittest.main()
