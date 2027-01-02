"""Convention interne du projet : dépôt 0 implicite, clients 1..n."""
from math import fsum, isclose
from time import perf_counter
from copy import deepcopy
import numpy as np
from model.instance import DEPOT

from algorithmes.clarke_wright import clarke_wright
from algorithmes.tabou import recherche_tabou
from algorithmes.rvv import rvv


def depuis_tables(df_poubelles, df_camions, depot=DEPOT):
    """Préparer les données générées en mémoire, sans relire les CSV."""
    bacs = df_poubelles.loc[df_poubelles["selection"] == 1].reset_index(drop=True)
    points = np.vstack([depot, bacs[["x", "y"]].to_numpy(dtype=float)])
    return {
        "poubelles": bacs,
        "camions": df_camions,
        "quantite_reelle": bacs["quantite"].to_numpy(dtype=float),
        "capacites": df_camions["capacite"].to_numpy(dtype=float),
        "distances": np.linalg.norm(points[:, None] - points[None, :], axis=2),
        "depot": depot,
    }


def ameliorer_tabou(instance, initiale):
    # Le tableau de demandes est le seul champ qui change de convention.
    routes, _ = recherche_tabou(
        instance["distances"].tolist(),
        [0.0, *instance["quantite_reelle"]],
        list(instance["capacites"]),
        solution_depart=deepcopy(initiale),
    )
    return routes


# Ajouter ici les nouvelles méthodes d'amélioration, sans changer les solveurs.
AMELIORATIONS = {
    "tabou": ("Clarke-Wright + Tabou", ameliorer_tabou),
    "rvv": ("Clarke-Wright + RVV", rvv),
}


def valider(instance, routes, methode, secondes):
    ids = instance["poubelles"]["id"].tolist()
    d, q, caps = (instance[k] for k in ("distances", "quantite_reelle", "capacites"))
    if len(routes) != len(caps) or sorted(i for r in routes for i in r) != list(range(1, len(ids)+1)):
        raise AssertionError("Affectation invalide")
    charges = [fsum(q[i-1] for i in r) for r in routes]
    if any(v > cap+1e-7 for v, cap in zip(charges, caps)):
        raise AssertionError("Surcharge")
    distance = fsum(d[i,j] for r in routes for i,j in zip([0]+r, r+[0]))
    return dict(method=methode, distance=distance, seconds=secondes, loads=charges,
                routes=[[ids[i-1] for i in r] for r in routes])


def comparer(instance, methode="tabou"):
    debut = perf_counter()
    initiale = clarke_wright(instance)
    t = perf_counter()-debut
    base = valider(instance, initiale["routes"], "cw", t)
    if not isclose(initiale["distance"], base["distance"], abs_tol=1e-7):
        raise AssertionError("Coût initial incohérent")
    if methode == "cw":
        return [base]
    fn = AMELIORATIONS[methode][1]
    debut = perf_counter()
    routes = fn(instance, initiale["routes"])
    dt = perf_counter()-debut
    final = valider(instance, routes, methode, t+dt)
    final["improvement_seconds"] = dt
    if final["distance"] > base["distance"]+1e-7:
        raise AssertionError("La méthode a perdu sa meilleure solution")
    return [base, final]
