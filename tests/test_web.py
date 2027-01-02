import unittest
from fastapi import HTTPException
from api.main import Scenario, solve


class TestWeb(unittest.TestCase):
    def scenario(self, **changes):
        values = dict(depot=dict(lat=31.63, lng=-8), caps=[150, 200],
                      threshold=70, capacity=150,
                      bins=[dict(id=9, lat=31.64, lng=-8, fill=70),
                            dict(id=42, lat=31.65, lng=-8, fill=69)])
        return Scenario(**{**values, **changes})

    def test_identifiants_et_distance(self):
        r = solve(self.scenario())
        self.assertEqual(sum(r['routes'], []), [9])
        self.assertEqual(len(r['routes']), 2)
        self.assertAlmostEqual(r['distance'], 2.2239)

    def test_vide(self):
        self.assertEqual(solve(self.scenario(threshold=80))['distance'], 0)

    def test_impossible(self):
        with self.assertRaises(HTTPException):
            solve(self.scenario(caps=[10]))

class TestComparaison(unittest.TestCase):
    def test_comparaison_csv(self):
        from api.adapters import comparer
        from model.instance import preparer_instance
        instance = preparer_instance()
        for methode in ("rvv", "tabou"):
            base, resultat = comparer(instance, methode)
            self.assertEqual(resultat["method"], methode)
            self.assertLessEqual(resultat["distance"], base["distance"] + 1e-7)
            self.assertEqual(sorted(sum(resultat["routes"], [])),
                             sorted(instance["poubelles"]["id"].tolist()))

    def test_generateur_historique(self):
        import pandas as pd
        from data.generated_data import generer_poubelles
        ref = pd.read_csv("data/poubelles.csv")
        df = generer_poubelles()
        pd.testing.assert_frame_equal(df, ref)
        fixe = generer_poubelles(contenance=150)
        self.assertEqual(list(fixe.columns),list(ref.columns))
        self.assertTrue((fixe.contenance == 150).all())
        self.assertAlmostEqual(fixe[fixe.selection].quantite.sum(),601.5)

    def test_comparaison(self):
        from api.main import generate, Generation, compare
        from unittest.mock import patch
        from algorithmes.tabou import recherche_tabou
        from algorithmes.clarke_wright import clarke_wright
        params = dict(threshold=70, capacity=150)
        g = Generation(n=55,seed=42,**params)
        generated = generate(g)
        self.assertEqual(generated,generate(g))
        s = Scenario(depot=dict(lat=31.632,lng=-8.006),caps=[800,850,900],
                     bins=generated['bins'],**params)
        with patch('api.adapters.recherche_tabou',wraps=recherche_tabou) as tabu, \
             patch('api.adapters.clarke_wright',wraps=clarke_wright) as cw:
            a,b = compare(s)
        self.assertEqual(cw.call_count,1)
        self.assertEqual(tabu.call_count,1)
        ids = [p['id'] for p in generated['poubelles'] if p['selection']]
        start = tabu.call_args.kwargs['solution_depart']
        self.assertEqual([[ids[i-1] for i in t] for t in start],a['routes'])
        self.assertEqual(tabu.call_args.args[1][0],0)
        self.assertEqual(len(tabu.call_args.args[1]),len(ids)+1)
        self.assertLess(b['distance'],a['distance'])
        self.assertAlmostEqual(a['seconds']+b['improvement_seconds'],b['seconds'])
        for r in (a,b):
            self.assertEqual(sorted(sum(r['routes'],[])),ids)
            self.assertTrue(all(x<=c for x,c in zip(r['loads'],s.caps)))

    def test_tabou_vide(self):
        from api.main import compare
        for r in compare(Scenario(depot=dict(lat=31,lng=-8),caps=[80],bins=[],
                                  threshold=70,capacity=150)):
            self.assertEqual(r['routes'],[[]])
            self.assertEqual(r['distance'],0)
