"""Fonctions communes aux méthodes exactes du CVRP SMART WASTE."""

from functools import lru_cache
from math import fsum, isclose, isfinite
from numbers import Integral, Real
import time
from typing import Any

import numpy as np
import pandas as pd

EPS = 1e-6


class LimiteResolutionExacte(RuntimeError):
    """Une limite empêche d'établir la preuve d'optimalité."""


def verifier_liste_limits(
    nombre_poubelles: int,
    *,
    max_poubelles: int | None,
    time_limit: float | None,
) -> None:
    if max_poubelles is not None:
        if (isinstance(max_poubelles, bool)
                or not isinstance(max_poubelles, Integral)
                or max_poubelles < 0):
            raise ValueError("max_poubelles doit être un entier positif ou nul.")
        if nombre_poubelles > max_poubelles:
            raise LimiteResolutionExacte(
                f"Limite de taille : {nombre_poubelles} poubelles "
                f"dépassent la limite configurée de {max_poubelles}."
            )

    if time_limit is not None:
        if (isinstance(time_limit, bool)
                or not isinstance(time_limit, Real)
                or not isfinite(time_limit) or time_limit <= 0):
            raise ValueError("La limite de temps doit être finie et positive.")


def verifier_delai(deadline: float | None) -> None:
    if deadline is not None and time.monotonic() >= deadline:
        raise LimiteResolutionExacte(
            "Limite de temps atteinte avant la preuve d'optimalité."
        )


def valider_instance(
    instance: dict[str, Any],
) -> tuple[list[float], list[float], np.ndarray, list[Any]]:
    """Vérifier les données et conserver l'ordre original des clients/camions."""
    q = np.asarray(instance["quantite_reelle"], dtype=float)
    caps = np.asarray(instance["capacites"], dtype=float)
    distances = np.asarray(instance["distances"], dtype=float)

    if q.ndim != 1 or caps.ndim != 1:
        raise ValueError("Les demandes et capacités doivent être des vecteurs.")
    if not caps.size:
        raise ValueError("Aucun camion disponible.")
    if not np.isfinite(q).all() or not np.isfinite(caps).all():
        raise ValueError("Les demandes et capacités doivent être finies.")
    if np.any(q < 0):
        raise ValueError("Les quantités à collecter ne peuvent pas être négatives.")
    if np.any(caps <= 0):
        raise ValueError("Les capacités doivent être strictement positives.")

    quantites = q.tolist()
    capacites = caps.tolist()
    n = len(quantites)

    if distances.shape != (n + 1, n + 1):
        raise ValueError("La matrice doit contenir le dépôt et tous les clients.")
    if not np.isfinite(distances).all() or np.any(distances < 0):
        raise ValueError("La matrice contient une distance invalide.")
    if not np.allclose(np.diag(distances), 0, atol=EPS, rtol=0):
        raise ValueError("La diagonale de la matrice doit être nulle.")
    if not np.allclose(distances, distances.T, atol=EPS, rtol=0):
        raise ValueError("Le modèle actuel exige une matrice symétrique.")

    # Vérifier la cohérence des deux conventions si les deux sont présentes.
    if "demandes" in instance:
        demandes = np.asarray(instance["demandes"], dtype=float)
        attendues = np.r_[0.0, q]
        if (demandes.shape != attendues.shape
                or not np.allclose(demandes, attendues, atol=EPS, rtol=0)):
            raise ValueError("demandes doit valoir [0] + quantite_reelle.")

    # Les IDs sont utiles pour les messages et l'affichage, pas pour les routes.
    poubelles = instance.get("poubelles")
    if poubelles is not None:
        if len(poubelles) != n:
            raise ValueError("Le nombre de poubelles ne correspond pas aux demandes.")
        if "id" not in getattr(poubelles, "columns", []):
            raise ValueError("La colonne id des poubelles est manquante.")
        ids = poubelles["id"].tolist()
    elif "ids_poubelles" in instance:
        ids_avec_depot = list(instance["ids_poubelles"])
        if len(ids_avec_depot) != n + 1:
            raise ValueError("ids_poubelles doit inclure le dépôt en position 0.")
        ids = ids_avec_depot[1:]
    else:
        # Permet également de tester une instance numérique synthétique.
        ids = list(range(1, n + 1))

    if len(ids) != n or any(pd.isna(i) for i in ids) or len(set(ids)) != n:
        raise ValueError("Les identifiants des poubelles doivent être uniques.")

    if "ids_poubelles" in instance:
        correspondance = list(instance["ids_poubelles"])
        if len(correspondance) != n + 1 or correspondance[1:] != ids:
            raise ValueError("Correspondance indices/identifiants incohérente.")

    # Conditions nécessaires, mais non suffisantes, de faisabilité.
    if fsum(quantites) > fsum(capacites) + EPS * len(capacites):
        raise ValueError("La demande totale dépasse la capacité de la flotte.")
    max_capacite = max(capacites)
    for identifiant, demande in zip(ids, quantites):
        if demande > max_capacite + EPS:
            raise ValueError(
                f"La poubelle {identifiant} demande {demande:g}, "
                f"capacité maximale d'un camion : {max_capacite:g}."
            )

    return quantites, capacites, distances, ids


def construire_resultat(
    methode: str,
    routes: list[list[int]],
    quantites: list[float],
    capacites: list[float],
    distances: np.ndarray,
    debut: float,
    *,
    cout_attendu: float | None = None,
    optimal: bool = True,
    statut: str = "Optimal",
) -> dict[str, Any]:
    """Vérifier indépendamment la solution et produire le format commun."""
    n = len(quantites)
    if len(routes) != len(capacites):
        raise RuntimeError("Une liste de visites par camion est nécessaire.")

    visites = []
    charges = []
    couts = []

    for k, route in enumerate(routes):
        for i in route:
            if (isinstance(i, bool) or not isinstance(i, Integral)
                    or not 1 <= i <= n):
                raise RuntimeError("Indice de poubelle invalide dans une tournée.")
        visites.extend(route)

        charge = fsum(quantites[i - 1] for i in route)
        if charge > capacites[k] + EPS:
            raise RuntimeError(f"Capacité dépassée pour le camion d'indice {k}.")
        charges.append(charge)

        chemin = [0] + list(route) + [0]
        couts.append(
            fsum(float(distances[i, j]) for i, j in zip(chemin, chemin[1:]))
            if route else 0.0
        )

    if sorted(visites) != list(range(1, n + 1)):
        raise RuntimeError("Chaque poubelle sélectionnée doit être visitée une fois.")

    distance = fsum(couts)
    if not isfinite(distance):
        raise RuntimeError("Distance totale non finie.")
    if cout_attendu is not None and not isclose(
        distance, cout_attendu, rel_tol=1e-9, abs_tol=EPS
    ):
        raise RuntimeError("Le coût de la solution ne correspond pas au coût calculé.")

    return {
        "method": methode,
        "routes": [[int(i) for i in route] for route in routes],
        "charges": charges,
        "distance": distance,
        "vehicles_used": sum(bool(t) for t in routes),
        "execution_time": time.perf_counter() - debut,
        "valid": True,
        "optimal": optimal,
        "status": statut,
    }


def construit_route_a_zeros(
    ids: list[Any],
    quantites: list[float],
    distances: np.ndarray,
    *,
    time_limit: float | None = None,
    deadline: float | None = None,
    max_capacite: float | None = None,
) -> tuple[dict[int, tuple[float, tuple[int, ...]]], dict[int, float]]:
    """
    Held-Karp : meilleure tournée fermée pour chaque sous-ensemble admissible.
    Un masque binaire décrit le sous-ensemble; les indices retournés sont 0..n-1
    (le Branch and Bound les convertit en indices internes 1..n).
    """
    if time_limit is not None:
        verifier_liste_limits(len(ids), max_poubelles=None, time_limit=time_limit)
        nouvelle_date = time.monotonic() + time_limit
        deadline = (nouvelle_date if deadline is None
                    else min(deadline, nouvelle_date))

    n = len(ids)

    @lru_cache(maxsize=None)
    def meilleur_cout(mask: int, dernier: int) -> float:
        verifier_delai(deadline)
        precedent_mask = mask ^ (1 << dernier)
        if not precedent_mask:
            return float(distances[0, dernier + 1])
        return min(
            meilleur_cout(precedent_mask, p)
            + float(distances[p + 1, dernier + 1])
            for p in range(n) if precedent_mask & (1 << p)
        )

    demandes = {0: 0.0}
    route_cache = {0: (0.0, ())}
    for mask in range(1, 1 << n):
        verifier_delai(deadline)
        bit = mask & -mask
        index = bit.bit_length() - 1
        demandes[mask] = demandes[mask ^ bit] + quantites[index]

        if max_capacite is not None and demandes[mask] > max_capacite + EPS:
            continue

        dernier = min(
            (j for j in range(n) if mask & (1 << j)),
            key=lambda j: meilleur_cout(mask, j) + float(distances[j + 1, 0]),
        )
        cout = meilleur_cout(mask, dernier) + float(distances[dernier + 1, 0])

        reste = mask
        fin = dernier
        indices = []
        while reste:
            indices.append(fin)
            precedent_mask = reste ^ (1 << fin)
            if not precedent_mask:
                break
            fin = min(
                (p for p in range(n) if precedent_mask & (1 << p)),
                key=lambda p: meilleur_cout(precedent_mask, p)
                + float(distances[p + 1, fin + 1]),
            )
            reste = precedent_mask
        indices.reverse()
        route_cache[mask] = (cout, tuple(indices))

    meilleur_cout.cache_clear()
    verifier_delai(deadline)
    return route_cache, demandes
