import unittest
from unittest.mock import patch

from api.main import Scenario, algorithms, compare, solve
from api.exact import EXACTES
from algorithmes.exact import LimiteResolutionExacte


class TestWebExact(unittest.TestCase):
    def setUp(self):
        self.s = Scenario(
            depot=dict(lat=31.632, lng=-8.006), threshold=70, capacity=100,
            caps=[60, 180], method="branch_and_bound",
            bins=[dict(id=i, lat=31.632+i/10000, lng=-8.006, fill=f)
                  for i, f in [(10, 80), (15, 50), (37, 100)]],
        )

    def test_solveurs_et_identifiants(self):
        self.assertTrue(set(EXACTES) <= {a["id"] for a in algorithms()})
        for methode in EXACTES:
            with self.subTest(methode=methode):
                self.s.method = methode
                resultat = solve(self.s)
                self.assertTrue(resultat["optimal"])
                self.assertEqual(resultat["method"], methode)
                self.assertEqual(resultat["loads"], [0, 180])
                self.assertEqual(sorted(resultat["routes"][1]), [10, 37])
                self.assertAlmostEqual(resultat["distance"], 2 * 0.0037 * 111.195)
                cw, exact = compare(self.s)
                self.assertLessEqual(exact["distance"], cw["distance"] + 1e-7)

    def test_exact_independant(self):
        with patch("api.main.comparer", side_effect=ValueError("Indisponible")):
            self.assertTrue(solve(self.s)["optimal"])
            cw, exact = compare(self.s)
            self.assertEqual(cw["status"], "error")
            self.assertTrue(exact["optimal"])

    def test_limite_conserve_clarke_wright(self):
        with patch.dict(EXACTES, {"branch_and_bound": ("Test", self.limite, 12, 5)}):
            cw, exact = compare(self.s)
            self.assertIn("routes", cw)
            self.assertNotIn("distance", exact)
            self.assertEqual(exact["status"], "limit")
            self.assertFalse(exact["optimal"])

    @staticmethod
    def limite(*args, **kwargs):
        raise LimiteResolutionExacte("Temps écoulé")
