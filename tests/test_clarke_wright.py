import unittest
import numpy as np
from algorithmes.clarke_wright import clarke_wright
from model.instance import preparer_instance


def exemple(q, caps):
    x = np.arange(len(q) + 1)
    return dict(quantite_reelle=q, capacites=caps, distances=abs(x[:, None] - x))


class TestCW(unittest.TestCase):
    def test_instance_projet(self):
        instance = preparer_instance(seuil=70)
        s = clarke_wright(instance)
        q = instance["quantite_reelle"]
        d = instance["distances"]
        routes = s["routes"]
        self.assertEqual(len(routes), len(instance["capacites"]))
        self.assertEqual(sorted(sum(routes, [])), list(range(1, len(q) + 1)))
        distance = 0.0
        for k, route in enumerate(routes):
            charge = sum(q[i - 1] for i in route)
            self.assertAlmostEqual(s["charges"][k], charge)
            self.assertLessEqual(charge, instance["capacites"][k] + 1e-8)
            distance += sum(d[i, j] for i, j in zip([0] + route, route + [0]))
        self.assertAlmostEqual(s["distance"], distance)

    def test_vide(self):
        self.assertEqual(clarke_wright(exemple([], [10, 20]))["routes"], [[], []])

    def test_camions(self):
        s = clarke_wright(exemple([8, 3], [3, 8]))
        self.assertEqual(s["routes"], [[2], [1]])
        self.assertEqual(s["distance"], 6)

    def test_reparation(self):
        # Les deux derniers clients fusionnent en premier, bloquant les deux 6.
        i = exemple([6, 6, 4, 4], [10, 10])
        s = clarke_wright(i)
        self.assertTrue(s["reparation"])
        self.assertEqual(s["charges"], [10, 10])
        with self.assertRaisesRegex(ValueError, "budget"):
            clarke_wright(i, budget_reparation=0)
        with self.assertRaisesRegex(RuntimeError, "Limite"):
            clarke_wright(i, budget_reparation=1)

    def test_impossible(self):
        with self.assertRaises(ValueError):
            clarke_wright(exemple([6, 6, 6], [10, 10]))

    def test_asymetrie(self):
        i = exemple([1], [1])
        i["distances"][0, 1] = 2
        with self.assertRaises(ValueError):
            clarke_wright(i)

    def test_capacite_exacte(self):
        s = clarke_wright(exemple([70, 80, 90], [240]))
        self.assertEqual(s["charges"], [240])
        self.assertEqual(s["distance"], 6)

    def test_correspondance_identifiants(self):

     instance = preparer_instance(seuil=70)

     assert len(instance["ids_poubelles"]) == (
        len(instance["quantite_reelle"]) + 1
     )

     for i in range(1, len(instance["ids_poubelles"])):
        assert instance["ids_poubelles"][i] == (
            instance["poubelles"].iloc[i - 1]["id"]
        )

    def test_integration_tabou(self):

        from algorithmes.tabou import recherche_tabou

        instance = preparer_instance(seuil=70)

        cw = clarke_wright(instance)

        routes, distance = recherche_tabou(
            instance["distances"],
            instance["demandes"],
            instance["capacites"],
            solution_depart=cw["routes"],
            nb_iterations=50
        )

        assert distance <= cw["distance"] + 1e-6

        assert sorted(
         sum(routes, [])
          ) == list(
         range(1, len(instance["quantite_reelle"]) + 1)
            )
