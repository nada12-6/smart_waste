from functools import lru_cache
import time
from typing import Any

import numpy as np


class LimiteResolutionExacte(RuntimeError):
    """Indique qu'une limite empêche de prouver l'optimalité."""


def verifier_liste_limits(
    nombre_poubelles: int,
    *,
    max_poubelles: int | None,
    time_limit: float | None,
) -> None:
    if max_poubelles is not None:
        if max_poubelles < 0:
            raise ValueError("Le nombre maximal de poubelles doit être positif.")
        if nombre_poubelles > max_poubelles:
            raise LimiteResolutionExacte(
                "Limite de taille exacte atteinte : "
                f"{nombre_poubelles} poubelles dépassent la limite configurée "
                f"de {max_poubelles}. La preuve d'optimalité n'a pas été lancée."
            )

    if time_limit is not None and time_limit <= 0:
        raise ValueError("La limite de temps doit être strictement positive.")


def verifier_delai(deadline: float | None) -> None:
    if deadline is not None and time.monotonic() >= deadline:
        raise LimiteResolutionExacte(
            "Limite de temps exacte atteinte : "
            "le temps imparti a été dépassé avant la preuve d'optimalité."
        )


def valider_instance(instance: dict[str, Any]) -> tuple[list[float], list[float], np.ndarray, list[Any]]:
    capacites = [float(value) for value in instance["capacites"]]
    quantites = [float(value) for value in instance["quantite_reelle"]]
    distances = np.asarray(instance["distances"], dtype=float)

    if not capacites:
        raise ValueError("Aucun camion disponible.")
    if any(value <= 0 for value in capacites):
        raise ValueError("Toutes les capacités de camion doivent être strictement positives.")
    if any(value < 0 for value in quantites):
        raise ValueError("Les quantités à collecter ne peuvent pas être négatives.")
    if distances.shape != (len(quantites) + 1, len(quantites) + 1):
        raise ValueError("La matrice des distances doit contenir le dépôt et chaque poubelle.")
    if not np.isfinite(distances).all():
        raise ValueError("La matrice des distances contient une valeur invalide.")
    if not np.isfinite(quantites).all() or not np.isfinite(capacites).all():
        raise ValueError("Les quantités et capacités doivent être des valeurs finies.")

    poubelles = instance["poubelles"]
    if "id" in getattr(poubelles, "columns", []):
        ids = poubelles["id"].tolist()
    else:
        ids = list(range(1, len(quantites) + 1))

    if len(ids) != len(quantites):
        raise ValueError("Chaque poubelle doit avoir un identifiant unique.")
    if sum(quantites) > sum(capacites):
        raise ValueError("La demande totale dépasse la capacité totale de la flotte.")
    max_capacite = max(capacites)
    for poubelle_id, demande in zip(ids, quantites):
        if demande > max_capacite:
            raise ValueError(
                f"La poubelle {poubelle_id} demande {demande:g}, "
                f"mais aucun camion ne peut la collecter "
                f"(capacité maximale : {max_capacite:g})."
            )

    return quantites, capacites, distances, ids


def construit_route_a_zeros(
    ids: list[Any],
    quantites: list[float],
    distances: np.ndarray,
    *,
    time_limit: float | None = None,
) -> tuple[dict[int, tuple[float, tuple[int, ...]]], dict[int, float]]:
    n = len(ids)
    deadline = time.monotonic() + time_limit if time_limit is not None else None

    @lru_cache(maxsize=None)
    def meilleur_cout(mask: int, dernier: int) -> float:
        verifier_delai(deadline)
        if mask == (1 << dernier):
            return float(distances[0, dernier + 1])

        precedent_mask = mask ^ (1 << dernier)
        if precedent_mask == 0:
            return float(distances[0, dernier + 1])

        node = dernier + 1
        return min(
            meilleur_cout(precedent_mask, precedent)
            + float(distances[precedent + 1, node])
            for precedent in range(n)
            if precedent_mask & (1 << precedent)
        )

    demandes = [0.0] * (1 << n)
    for mask in range(1, 1 << n):
        verifier_delai(deadline)
        bit = mask & -mask
        index = bit.bit_length() - 1
        demandes[mask] = demandes[mask ^ bit] + quantites[index]

    route_cache: dict[int, tuple[float, tuple[int, ...]]] = {}

    for mask in range(1, 1 << n):
        verifier_delai(deadline)
        cout = float("inf")
        dernier = None
        for j in range(n):
            if mask & (1 << j):
                candidat = meilleur_cout(mask, j) + float(distances[j + 1, 0])
                if candidat < cout:
                    cout = candidat
                    dernier = j

        if dernier is not None:
            route_mask = mask
            fin = dernier
            indices: list[int] = []
            while route_mask:
                indices.append(fin)
                precedent_mask = route_mask ^ (1 << fin)
                if not precedent_mask:
                    break

                cout_vers_fin = meilleur_cout(route_mask, fin)
                fin = min(
                    (
                        precedent
                        for precedent in range(n)
                        if precedent_mask & (1 << precedent)
                    ),
                    key=lambda precedent:
                    meilleur_cout(precedent_mask, precedent)
                    + float(distances[precedent + 1, fin + 1]),
                )
                route_mask = precedent_mask
            indices.reverse()
            route_cache[mask] = (cout, tuple(indices))

    return route_cache, {mask: demandes[mask] for mask in range(1, 1 << n)}
