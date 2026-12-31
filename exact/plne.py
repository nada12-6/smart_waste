from typing import Any

import pulp

from .common import (
    LimiteResolutionExacte,
    valider_instance,
    verifier_liste_limits,
)


def resoudre_plne(
    instance: dict[str, Any],
    *,
    time_limit: float | None = None,
    mip_gap: float | None = None,
    max_poubelles: int | None = None,
) -> dict[str, Any]:
    quantites, capacites, distances, ids = valider_instance(instance)
    nombre_clients = len(ids)
    verifier_liste_limits(
        nombre_clients,
        max_poubelles=max_poubelles,
        time_limit=time_limit,
    )
    nombre_camions = len(capacites)

    modele = pulp.LpProblem("CVRP_exact", pulp.LpMinimize)
    noeuds = range(nombre_clients + 1)
    clients = range(1, nombre_clients + 1)

    x = {
        (k, i, j): pulp.LpVariable(
            f"x_{k}_{i}_{j}", cat=pulp.LpBinary
        )
        for k in range(nombre_camions)
        for i in noeuds
        for j in noeuds
        if i != j
    }
    y = {
        (k, i): pulp.LpVariable(f"y_{k}_{i}", cat=pulp.LpBinary)
        for k in range(nombre_camions)
        for i in clients
    }
    z = {
        k: pulp.LpVariable(f"z_{k}", cat=pulp.LpBinary)
        for k in range(nombre_camions)
    }

    modele += pulp.lpSum(
        float(distances[i, j]) * x[k, i, j]
        for k in range(nombre_camions)
        for i in noeuds
        for j in noeuds
        if i != j
    )

    for i in clients:
        modele += pulp.lpSum(y[k, i] for k in range(nombre_camions)) == 1

    for k in range(nombre_camions):
        modele += pulp.lpSum(
            quantites[i - 1] * y[k, i] for i in clients
        ) <= capacites[k]

        modele += pulp.lpSum(x[k, 0, j] for j in clients) == z[k]
        modele += pulp.lpSum(x[k, i, 0] for i in clients) == z[k]

        for i in clients:
            modele += pulp.lpSum(
                x[k, i, j]
                for j in noeuds
                if j != i
            ) == y[k, i]
            modele += pulp.lpSum(
                x[k, j, i]
                for j in noeuds
                if j != i
            ) == y[k, i]

    if nombre_clients:
        u = {
            (k, i): pulp.LpVariable(f"u_{k}_{i}", lowBound=1, upBound=nombre_clients)
            for k in range(nombre_camions)
            for i in clients
        }
        for k in range(nombre_camions):
            for i in clients:
                for j in clients:
                    if i != j:
                        modele += u[k, i] - u[k, j] + nombre_clients * x[k, i, j] <= nombre_clients - 1

    options: dict[str, Any] = {}
    if time_limit is not None:
        options["timeLimit"] = time_limit
    if mip_gap is not None:
        options["gapRel"] = mip_gap

    solver = pulp.PULP_CBC_CMD(msg=False, **options)
    statut_code = modele.solve(solver)
    statut = pulp.LpStatus[modele.status]

    if statut not in {"Optimal", "Not Solved"}:
        if statut == "Infeasible":
            raise ValueError("Le modèle PLNE est infaisable.")
        raise RuntimeError(f"Résolution PLNE impossible : statut {statut}.")
    if statut != "Optimal":
        if time_limit is not None:
            raise LimiteResolutionExacte(
                "Limite de temps exacte atteinte : "
                f"{time_limit:g} seconde(s) écoulée(s) avant la preuve d'optimalité."
            )
        raise LimiteResolutionExacte(
            "Preuve d'optimalité exacte non obtenue : "
            "le solveur n'a pas terminé ou n'a fourni aucune preuve optimale."
        )

    routes: list[list[Any]] = []
    for k in range(nombre_camions):
        if z[k].value() is not None and z[k].value() > 0.5:
            route: list[Any] = []
            courant = 0
            visites: set[int] = set()
            while True:
                suivant = next(
                    (
                        j
                        for j in noeuds
                        if j != courant
                        and (k, courant, j) in x
                        and pulp.value(x[k, courant, j]) is not None
                        and pulp.value(x[k, courant, j]) > 0.5
                    ),
                    None,
                )
                if suivant is None or suivant in visites or suivant == 0:
                    break
                visites.add(suivant)
                route.append(ids[suivant - 1])
                courant = suivant
            routes.append(route)

    distance_totale = float(pulp.value(modele.objective) or 0.0)
    return {
        "method": "plne",
        "routes": routes,
        "distance": distance_totale,
        "optimal": statut == "Optimal",
        "status": statut,
        "vehicles_used": len(routes),
    }
