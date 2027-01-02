"""Branch and Bound exact sur les affectations de sous-ensembles aux camions."""

from math import fsum, inf
import time
from typing import Any

from .common import (
    EPS,
    construit_route_a_zeros,
    construire_resultat,
    valider_instance,
    verifier_delai,
    verifier_liste_limits,
)


def resoudre_branch_and_bound(
    instance: dict[str, Any],
    *,
    max_poubelles: int | None = 12,
    time_limit: float | None = None,
) -> dict[str, Any]:
    """
    Explore les affectations possibles, en élaguant grâce aux bornes.
    Le coût optimal de chaque tournée admissible est calculé par Held-Karp.
    Les routes du résultat suivent l'ordre original des camions.
    Une limite atteinte lève LimiteResolutionExacte.
    """
    debut = time.perf_counter()
    debut_delai = time.monotonic()
    quantites, capacites, distances, ids = valider_instance(instance)
    n = len(ids)
    m = len(capacites)
    verifier_liste_limits(n, max_poubelles=max_poubelles, time_limit=time_limit)
    deadline = debut_delai + time_limit if time_limit is not None else None
    verifier_delai(deadline)

    if n == 0:
        return construire_resultat(
            "branch_and_bound", [[] for _ in capacites],
            quantites, capacites, distances, debut, cout_attendu=0.0,
        )

    # Une seule échéance, utilisée pendant le précalcul et l'exploration.
    route_cache, demandes = construit_route_a_zeros(
        ids, quantites, distances,
        deadline=deadline, max_capacite=max(capacites),
    )

    # Trier les camions tout en gardant leurs indices d'origine.
    camions = sorted(range(m), key=lambda k: -capacites[k])
    capacites_restantes = [0.0] * (m + 1)
    for pos in range(m - 1, -1, -1):
        capacites_restantes[pos] = (
            capacites_restantes[pos + 1] + capacites[camions[pos]]
        )

    tous = (1 << n) - 1

    # Borne inférieure : chaque client restant devra avoir un arc sortant.
    # Le minimum vers n'importe quel autre sommet (dépôt compris) est
    # au plus le coût réel de cet arc. Les arcs des routes fixées sont
    # distincts de ceux des clients restants.
    min_sortie = [
        min(float(distances[i, j]) for j in range(n + 1) if i != j)
        for i in range(1, n + 1)
    ]
    bornes = [0.0] * (tous + 1)
    for mask in range(1, tous + 1):
        verifier_delai(deadline)
        bit = mask & -mask
        bornes[mask] = bornes[mask ^ bit] + min_sortie[bit.bit_length() - 1]

    meilleur_cout = inf
    meilleures_routes = None
    noeuds_explores = 0
    noeuds_elagues = 0

    # Borne supérieure initiale : affectation gloutonne, si elle réussit.
    # Un échec de cette heuristique ne prouve pas l'infaisabilité.
    libres = capacites.copy()
    masques_init = [0] * m
    for i in sorted(range(n), key=lambda i: -quantites[i]):
        verifier_delai(deadline)
        choix = [k for k in range(m) if quantites[i] <= libres[k] + EPS]
        if not choix:
            break
        k = min(choix, key=lambda k: libres[k] - quantites[i])
        masques_init[k] |= 1 << i
        libres[k] -= quantites[i]
    else:
        if all(mask in route_cache for mask in masques_init):
            meilleur_cout = fsum(route_cache[mask][0] for mask in masques_init)
            meilleures_routes = [
                [i + 1 for i in route_cache[mask][1]] for mask in masques_init
            ]

    routes_courantes = [[] for _ in capacites]

    def explorer(mask: int, pos: int, cout_partiel: float) -> None:
        nonlocal meilleur_cout, meilleures_routes, noeuds_explores, noeuds_elagues

        verifier_delai(deadline)
        noeuds_explores += 1

        # Élagage par comparaison de la borne inférieure et supérieure.
        borne_inferieure = cout_partiel + bornes[mask]
        if borne_inferieure >= meilleur_cout:
            noeuds_elagues += 1
            return

        if mask == 0:
            meilleur_cout = cout_partiel
            meilleures_routes = [t.copy() for t in routes_courantes]
            return

        if pos == m:
            noeuds_elagues += 1
            return

        # Élagage supplémentaire : capacité insuffisante des camions restants.
        if demandes[mask] > capacites_restantes[pos] + EPS * (m - pos):
            noeuds_elagues += 1
            return

        k = camions[pos]
        candidats = []
        sous_masque = mask

        # Branche = sous-ensemble servi par le camion courant.
        # Le sous-ensemble vide représente un camion inutilisé.
        while True:
            verifier_delai(deadline)
            if (sous_masque in route_cache
                    and demandes[sous_masque] <= capacites[k] + EPS):
                cout_route, indices = route_cache[sous_masque]
                restant = mask ^ sous_masque
                if demandes[restant] <= capacites_restantes[pos + 1] + EPS * (m - pos - 1):
                    candidats.append((
                        cout_route + bornes[restant],
                        sous_masque, cout_route, indices,
                    ))
                else:
                    noeuds_elagues += 1

            if sous_masque == 0:
                break
            sous_masque = (sous_masque - 1) & mask

        # Explorer les branches les plus prometteuses en premier.
        candidats.sort(key=lambda candidat: candidat[0])
        for _, sous_masque, cout_route, indices in candidats:
            verifier_delai(deadline)
            routes_courantes[k] = [i + 1 for i in indices]
            explorer(mask ^ sous_masque, pos + 1, cout_partiel + cout_route)
            routes_courantes[k] = []

    explorer(tous, 0, 0.0)
    verifier_delai(deadline)

    if meilleures_routes is None:
        raise ValueError("Aucune affectation ne satisfait les capacités des camions.")

    resultat = construire_resultat(
        "branch_and_bound", meilleures_routes,
        quantites, capacites, distances, debut, cout_attendu=meilleur_cout,
    )
    resultat["nodes_explored"] = noeuds_explores
    resultat["nodes_pruned"] = noeuds_elagues
    return resultat
