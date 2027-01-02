from functools import lru_cache
from typing import Any
import time
from .common import (
    EPS, construire_resultat,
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
    debut = time.perf_counter()
    quantites, capacites, distances, ids = valider_instance(instance)
    nombre_clients = len(ids)
    verifier_liste_limits(
        nombre_clients,
        max_poubelles=max_poubelles,
        time_limit=time_limit,
    )
    deadline = time.monotonic() + time_limit if time_limit is not None else None

    route_cache, demandes = construit_route_a_zeros(
        ids,
        quantites,
        distances,
        deadline=deadline, max_capacite=max(capacites),
    )
    # Une étape par camion, en conservant son indice et sa capacité.
    @lru_cache(maxsize=None)
    def rechercher(mask: int, k: int):
        verifier_delai(deadline)
        if mask == 0:
            return 0.0, ((),) * (len(capacites) - k)
        if k == len(capacites):
            return float("inf"), ()

        # Laisser le camion vide est aussi un choix possible.
        meilleur, suite = rechercher(mask, k + 1)
        routes = ((),) + suite
        sous_masque = mask
        while sous_masque:
            verifier_delai(deadline)
            if sous_masque in route_cache and demandes[sous_masque] <= capacites[k] + EPS:
                cout, indices = route_cache[sous_masque]
                reste, suivantes = rechercher(mask ^ sous_masque, k + 1)
                if cout + reste < meilleur:
                    meilleur = cout + reste
                    routes = (tuple(i + 1 for i in indices),) + suivantes
            sous_masque = (sous_masque - 1) & mask
        return meilleur, routes

    cout, routes = rechercher((1 << nombre_clients) - 1, 0)
    if cout == float("inf"):
        raise ValueError("Aucune affectation ne satisfait les capacités des camions.")
    return construire_resultat(
        "programmation_dynamique", [list(r) for r in routes],
        quantites, capacites, distances, debut, cout_attendu=cout,
    )
