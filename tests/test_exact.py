import numpy as np
import pandas as pd
from itertools import permutations

from algorithmes.exact.branch_bound import resoudre_branch_and_bound
from algorithmes.exact.programmation_dynamique import resoudre_programmation_dynamique
from algorithmes.exact.plne import resoudre_plne
from algorithmes.exact.common import LimiteResolutionExacte


def test_solveurs_contre_enumeration():
    # Deux camions distincts. Chaque permutation et chaque coupure donnent
    # deux tournées ordonnées, y compris les trajets vides.
    rng = np.random.default_rng(42)
    for n in range(6):
        points = rng.integers(0, 12, size=(n+1, 2))
        d = np.linalg.norm(points[:, None] - points[None, :], axis=2)
        q = [4, 2, 3, 1, 2][:n]
        caps = [3, 9]
        instance = dict(quantite_reelle=q, capacites=caps, distances=d,
                        ids_poubelles=[None] + list(range(10, 10+n)))
        def charge(route):
            return sum(q[i-1] for i in route)
        def distance(route):
            chemin = [0, *route, 0]
            return sum(d[i, j] for i, j in zip(chemin, chemin[1:]))
        optimum = min(
            distance(p[:j]) + distance(p[j:])
            for p in permutations(range(1, n+1)) for j in range(n+1)
            if charge(p[:j]) <= caps[0] and charge(p[j:]) <= caps[1]
        )
        for solveur in (resoudre_programmation_dynamique, resoudre_branch_and_bound, resoudre_plne):
            resultat = solveur(instance)
            routes = resultat["routes"]
            assert len(routes) == len(caps)
            assert sorted(sum(routes, [])) == list(range(1, n+1))
            assert all(charge(r) <= c for r, c in zip(routes, caps))
            assert abs(sum(map(distance, routes)) - optimum) < 1e-6
            assert abs(resultat["distance"] - optimum) < 1e-6
            assert resultat["optimal"]


def instance_simple() -> dict:
    poubelles = pd.DataFrame(
        {
            "id": [10, 20],
            "x": [1.0, 3.0],
            "y": [0.0, 0.0],
        }
    )
    camions = pd.DataFrame({"id": [1], "capacite": [10.0]})
    distances = np.array(
        [
            [0.0, 1.0, 3.0],
            [1.0, 0.0, 2.0],
            [3.0, 2.0, 0.0],
        ],
        dtype=float,
    )
    return {
        "poubelles": poubelles,
        "camions": camions,
        "quantite_reelle": np.array([4.0, 5.0]),
        "capacites": np.array([10.0]),
        "distances": distances,
        "depot": (0.0, 0.0),
    }


def test_branch_and_bound_trouve_l_optimum():
    solution = resoudre_branch_and_bound(instance_simple())

    assert solution["optimal"] is True
    assert solution["status"] == "Optimal"
    assert solution["distance"] == 6.0
    assert sorted(solution["routes"][0]) == [1, 2]
    assert solution["vehicles_used"] == 1


def test_plne_trouve_l_optimum():
    solution = resoudre_plne(instance_simple())

    assert solution["optimal"] is True
    assert solution["distance"] == 6.0
    assert sorted(solution["routes"][0]) == [1, 2]


def test_demande_supérieure_à_la_flotte_rejetée():
    instance = instance_simple()
    instance["quantite_reelle"] = np.array([8.0, 9.0])

    for solveur in (resoudre_branch_and_bound, resoudre_plne):
        try:
            solveur(instance)
        except ValueError as error:
            assert "demande totale" in str(error).lower()
        else:
            raise AssertionError("Une instance infaisable doit être rejetée.")


def test_branch_and_bound_respecte_la_limite_de_taille():
    instance = instance_simple()
    instance["poubelles"] = pd.DataFrame(
        {"id": range(1, 22), "x": range(21), "y": range(21)}
    )
    instance["quantite_reelle"] = np.ones(21)
    instance["capacites"] = np.array([21.0])
    instance["camions"] = pd.DataFrame({"id": [1], "capacite": [21.0]})
    instance["distances"] = np.zeros((22, 22))

    try:
        resoudre_branch_and_bound(instance)
    except LimiteResolutionExacte as error:
        assert "limite de taille" in str(error).lower()
        assert "21 poubelles" in str(error)
    else:
        raise AssertionError("La limite de taille exacte doit être respectée.")
