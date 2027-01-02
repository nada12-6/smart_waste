import unittest
from copy import deepcopy

from algorithmes.clarke_wright import clarke_wright
from algorithmes.rvv import rvv, VOISINAGES
from api.adapters import valider
from api.main import Generation, Scenario, generate, preparer, compare


class TestRVV(unittest.TestCase):
    def setUp(self):
        params = dict(threshold=70, capacity=150)
        bins = generate(Generation(n=55, seed=42, **params))["bins"]
        self.s = Scenario(depot=dict(lat=31.632, lng=-8.006), caps=[800, 850, 900],
                          bins=bins, method="rvv", **params)
        self.instance = preparer(self.s)
        self.routes = clarke_wright(self.instance)["routes"]

    def test_comparaison(self):
        a, b = compare(self.s)
        self.assertEqual(b["method"], "rvv")
        self.assertLess(b["distance"], a["distance"])
        ids = sorted(p.id for p in self.s.bins if p.fill >= self.s.threshold)
        self.assertEqual(sorted(sum(b["routes"], [])), ids)
        self.assertTrue(all(q <= c for q, c in zip(b["loads"], self.s.caps)))

    def test_voisinages_realisables(self):
        q = [0, *self.instance["quantite_reelle"]]
        charges = [sum(q[i] for i in r) for r in self.routes]
        for voisinage in VOISINAGES:
            mouvements = list(voisinage(self.routes, charges, q, self.s.caps))
            self.assertTrue(mouvements)
            for mouvement in mouvements:
                voisin = [mouvement.get(i, r) for i, r in enumerate(self.routes)]
                valider(self.instance, voisin, "rvv", 0)

    def test_reproductibilite_et_copie(self):
        avant = deepcopy(self.routes)
        resultat = rvv(self.instance, self.routes, graine=12)
        self.assertEqual(self.routes, avant)
        self.assertEqual(resultat, rvv(self.instance, graine=12))

    def test_limites(self):
        for options in (dict(iterations=0), dict(budget=0), dict(budget=1)):
            a = valider(self.instance, self.routes, "cw", 0)
            b = valider(self.instance, rvv(self.instance, **options), "rvv", 0)
            self.assertLessEqual(b["distance"], a["distance"])

    def test_depart_invalide(self):
        with self.assertRaises(ValueError):
            rvv(self.instance, [[], [], []])
        with self.assertRaises(ValueError):
            rvv(self.instance, [sum(self.routes, []), [], []])

    def test_vide(self):
        self.s.bins = []
        self.assertEqual(compare(self.s)[1]["routes"], [[], [], []])
