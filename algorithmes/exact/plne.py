"""Résolution exacte du CVRP par PLNE avec PuLP et CBC."""

from math import isfinite
from numbers import Real
import time
from typing import Any

from .common import (
    LimiteResolutionExacte,
    construire_resultat,
    valider_instance,
    verifier_delai,
    verifier_liste_limits,
)


def resoudre_plne(
    instance: dict[str, Any],
    *,
    time_limit: float | None = None,
    mip_gap: float | None = None,
    max_poubelles: int | None = None,
) -> dict[str, Any]:
    """
    Résout le modèle CVRP à flotte hétérogène.
    En mode exact, mip_gap doit être None ou 0. Si la preuve d'optimalité
    n'est pas obtenue, lève LimiteResolutionExacte comme l'ancienne version.
    """
    debut = time.perf_counter()
    debut_delai = time.monotonic()
    quantites, capacites, distances, ids = valider_instance(instance)
    n = len(ids)
    m = len(capacites)
    verifier_liste_limits(n, max_poubelles=max_poubelles, time_limit=time_limit)

    if mip_gap is not None and (
        isinstance(mip_gap, bool) or not isinstance(mip_gap, Real)
        or not isfinite(mip_gap) or mip_gap != 0
    ):
        raise ValueError("Le mode exact exige mip_gap=None ou mip_gap=0.")

    deadline = debut_delai + time_limit if time_limit is not None else None
    verifier_delai(deadline)

    # Pas de problème à résoudre si aucune poubelle n'est sélectionnée.
    if n == 0:
        return construire_resultat(
            "plne", [[] for _ in capacites],
            quantites, capacites, distances, debut, cout_attendu=0.0,
        )

    # L'import local permet d'utiliser B&B même si PuLP n'est pas installé.
    try:
        import pulp
    except ImportError as exc:
        raise RuntimeError(
            "PuLP est nécessaire à la PLNE : installez pulp et le solveur CBC."
        ) from exc

    modele = pulp.LpProblem("CVRP_exact", pulp.LpMinimize)
    noeuds = range(n + 1)
    clients = range(1, n + 1)
    camions = range(m)

    # x[k,i,j] : le camion k emprunte l'arc i -> j.
    # y[k,i] : le client i est affecté au camion k.
    # z[k] : le camion k est utilisé.
    x = {}
    y = {}
    z = {}

    for k in camions:
        verifier_delai(deadline)
        z[k] = pulp.LpVariable(f"z_{k}", cat=pulp.LpBinary)
        for i in noeuds:
            verifier_delai(deadline)
            if i != 0:
                y[k, i] = pulp.LpVariable(f"y_{k}_{i}", cat=pulp.LpBinary)
            for j in noeuds:
                if i != j:
                    x[k, i, j] = pulp.LpVariable(
                        f"x_{k}_{i}_{j}", cat=pulp.LpBinary
                    )

    # Fonction objectif : distance totale.
    modele += pulp.lpSum(
        float(distances[i, j]) * var for (k, i, j), var in x.items()
    )

    # Une seule affectation par poubelle sélectionnée.
    for i in clients:
        modele += pulp.lpSum(y[k, i] for k in camions) == 1

    for k in camions:
        verifier_delai(deadline)

        # Capacité propre au camion k.
        modele += pulp.lpSum(
            quantites[i - 1] * y[k, i] for i in clients
        ) <= capacites[k]

        # Départ et retour au dépôt si le camion est utilisé.
        modele += pulp.lpSum(x[k, 0, j] for j in clients) == z[k]
        modele += pulp.lpSum(x[k, i, 0] for i in clients) == z[k]

        # Conservation du flux et liaison avec l'affectation.
        for i in clients:
            modele += pulp.lpSum(
                x[k, i, j] for j in noeuds if j != i
            ) == y[k, i]
            modele += pulp.lpSum(
                x[k, j, i] for j in noeuds if j != i
            ) == y[k, i]

    # MTZ : élimination des cycles isolés, y compris avec des demandes nulles.
    u = {
        (k, i): pulp.LpVariable(f"u_{k}_{i}", lowBound=1, upBound=n)
        for k in camions for i in clients
    }
    for k in camions:
        for i in clients:
            verifier_delai(deadline)
            for j in clients:
                if i != j:
                    modele += u[k, i] - u[k, j] + n * x[k, i, j] <= n - 1

    # Aucune marge relative ou absolue d'optimalité demandée.
    # Le temps de construction du modèle est déduit du budget global.
    # Les tolérances numériques internes de CBC restent applicables.
    options = {"gapRel": 0.0, "gapAbs": 0.0}
    verifier_delai(deadline)
    if deadline is not None:
        temps_restant = deadline - time.monotonic()
        if temps_restant <= 0:
            verifier_delai(deadline)
        options["timeLimit"] = temps_restant

    # PuLP 3.x peut fournir CBC intégré; PuLP 4.x utilise CBC externe.
    solveur_integre = getattr(pulp, "PULP_CBC_CMD", None)
    solver = solveur_integre(msg=False, **options) if solveur_integre else None
    if solver is None or not solver.available():
        solver = pulp.COIN_CMD(msg=False, **options)
    if not solver.available():
        raise RuntimeError("Solveur CBC introuvable ou non exécutable.")

    modele.solve(solver)
    statut = pulp.LpStatus.get(modele.status, str(modele.status))

    if statut == "Infeasible":
        raise ValueError("Le modèle PLNE est infaisable.")

    # Le statut principal seul peut être trompeur en cas d'arrêt anticipé.
    preuve_optimale = (
        modele.status == pulp.LpStatusOptimal
        and getattr(modele, "sol_status", None) == pulp.LpSolutionOptimal
    )
    if not preuve_optimale:
        if statut in {"Optimal", "Not Solved", "Undefined"}:
            raise LimiteResolutionExacte(
                "CBC n'a pas établi la preuve d'optimalité."
            )
        raise RuntimeError(f"Résolution PLNE impossible : statut {statut}.")

    # Reconstituer une liste par camion, avec les indices internes 1..n.
    routes = [[] for _ in camions]
    for k in camions:
        arcs = {
            (i, j) for (kk, i, j), var in x.items()
            if kk == k and var.value() is not None and var.value() > 0.5
        }

        utilises = z[k].value()
        if utilises is None:
            raise RuntimeError("Valeur d'utilisation d'un camion manquante.")
        if utilises <= 0.5:
            if arcs:
                raise RuntimeError("Arcs actifs associés à un camion inutilisé.")
            continue

        courant = 0
        visites = set()
        arcs_parcourus = set()

        while True:
            suivants = [j for i, j in arcs if i == courant]
            if len(suivants) != 1:
                raise RuntimeError("Successeur absent ou multiple dans une tournée PLNE.")
            suivant = suivants[0]
            arcs_parcourus.add((courant, suivant))

            if suivant == 0:
                break
            if suivant in visites:
                raise RuntimeError("Sous-tournée détectée dans la solution PLNE.")

            visites.add(suivant)
            routes[k].append(suivant)
            courant = suivant

        if not routes[k] or arcs_parcourus != arcs:
            raise RuntimeError("La reconstruction ne couvre pas tous les arcs actifs.")

    cout = pulp.value(modele.objective)
    # Lorsque toutes les distances sont nulles, PuLP peut renvoyer None
    # pour une fonction objectif constante; les tournées restent vérifiables.
    if cout is None:
        if not distances.any():
            cout = 0.0
        else:
            raise RuntimeError("Coût de la solution PLNE non disponible.")

    return construire_resultat(
        "plne", routes, quantites, capacites, distances,
        debut, cout_attendu=float(cout),
    )
