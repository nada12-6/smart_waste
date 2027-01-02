"""Adaptation des solveurs exacts à la carte, sans modifier leurs paramètres par défaut."""
from time import perf_counter

from algorithmes.exact import (
    LimiteResolutionExacte, resoudre_branch_and_bound,
    resoudre_programmation_dynamique, resoudre_plne,
)
from api.adapters import valider

# Nom, solveur, maximum de bacs sélectionnés, budget en secondes pour le web.
EXACTES = {
    "branch_and_bound": ("Branch and Bound", resoudre_branch_and_bound, 12, 5),
    "programmation_dynamique": ("Programmation dynamique", resoudre_programmation_dynamique, 16, 5),
    "plne": ("PLNE", resoudre_plne, 16, 5),
}


def calcul_exact(instance, methode):
    _, solveur, limite, secondes = EXACTES[methode]
    debut = perf_counter()
    try:
        solution = solveur(instance, max_poubelles=limite, time_limit=secondes)
    except LimiteResolutionExacte as exc:
        statut, message = "limit", str(exc)
    except (ValueError, RuntimeError) as exc:
        statut, message = "error", str(exc)
    else:
        resultat = valider(instance, solution["routes"], methode, perf_counter() - debut)
        resultat.update(optimal=solution["optimal"], status=solution["status"])
        return resultat
    return dict(method=methode, status=statut, optimal=False, message=message,
                seconds=perf_counter() - debut)
