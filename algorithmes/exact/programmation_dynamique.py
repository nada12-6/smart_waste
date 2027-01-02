from functools import lru_cache
from typing import Any
import time
from .common import (
    LimiteResolutionExacte,
    construit_route_a_zeros,
    valider_instance,
    verifier_delai,
    verifier_liste_limits,
)


def resoudre_programmation_dynamique(
    instance: dict[str, Any],
    *,
    max_poubelles: int | None = 20,
    time_limit: float | None = None,
) -> dict[str, Any]:
    quantites, capacites, distances, ids = valider_instance(instance)
    nombre_clients = len(ids)
    verifier_liste_limits(
        nombre_clients,
        max_poubelles=max_poubelles,
        time_limit=time_limit,
    )
    deadline = time.monotonic() + time_limit if time_limit is not None else None

    if nombre_clients == 0:
        return {
            "method": "branch_and_bound",
            "routes": [],
            "distance": 0.0,
            "optimal": True,
            "status": "Optimal",
            "vehicles_used": 0,
        }

    route_cache, demandes = construit_route_a_zeros(
        ids,
        quantites,
        distances,
        time_limit=time_limit,
    )
    camions = tuple(sorted((float(value) for value in capacites), reverse=True))
    tour_complet = (1 << nombre_clients) - 1

    @lru_cache(maxsize=None)
    def rechercher(mask: int, camions_restants: tuple[float, ...]) -> tuple[float, tuple[tuple[Any, ...], ...]]:
        verifier_delai(deadline)
        if mask == 0:
            return 0.0, ()
        if not camions_restants:
            return float("inf"), ()

        meilleur = float("inf")
        meilleures_routes: tuple[tuple[Any, ...], ...] = ()
        camion = camions_restants[0]
        autres_camions = camions_restants[1:]

        sous_masque = mask
        while sous_masque:
            if demandes.get(sous_masque, 0.0) <= camion:
                route = route_cache.get(sous_masque)
                if route is not None:
                    cout_route, indices = route
                    restant = mask ^ sous_masque
                    cout_restant, routes_restantes = rechercher(restant, autres_camions)
                    cout_total = cout_route + cout_restant
                    if cout_total < meilleur:
                        route_ids = tuple(ids[index] for index in indices)
                        meilleur = cout_total
                        meilleures_routes = (route_ids,) + routes_restantes
            sous_masque = (sous_masque - 1) & mask

        cout_sans_camion, routes_sans_camion = rechercher(mask, autres_camions)
        if cout_sans_camion < meilleur:
            meilleur = cout_sans_camion
            meilleures_routes = routes_sans_camion

        return meilleur, meilleures_routes

    cout_optimal, routes_indices = rechercher(tour_complet, camions)
    if cout_optimal == float("inf"):
        raise ValueError("Aucune affectation exacte ne satisfait les capacités des camions.")

    routes = [list(route) for route in routes_indices]
    return {
        "method": "programmation_dynamique",
        "routes": routes,
        "distance": float(cout_optimal),
        "optimal": True,
        "status": "Optimal",
        "vehicles_used": len(routes),
    }
