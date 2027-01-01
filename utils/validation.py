
import numpy as np

EPS = 1e-6


def valider_solution(instance, resultat):

    routes = resultat["routes"]
    charges = resultat["charges"]

    demandes = instance["demandes"]
    capacites = instance["capacites"]
    distances = instance["distances"]

    n = len(demandes) - 1
    m = len(capacites)

    # 1. Nombre de tournées
    if len(routes) != m:
        return False

    if len(charges) != m:
        return False

    # 2. Vérification des visites
    visites = []

    distance_calculee = 0.0

    for k, route in enumerate(routes):

        # Vérifier les indices
        for client in route:

            if not isinstance(client, (int, np.integer)):
                return False

            if client < 1 or client > n:
                return False

        visites.extend(route)

        # 3. Vérifier la capacité
        charge = sum(demandes[i] for i in route)

        if charge > capacites[k] + EPS:
            return False

        if abs(charge - charges[k]) > EPS:
            return False

        # 4. Calculer la distance
        if route:

            chemin = [0] + route + [0]

            for i, j in zip(chemin, chemin[1:]):
                distance_calculee += distances[i][j]

    # 5. Chaque poubelle exactement une fois
    if sorted(visites) != list(range(1, n + 1)):
        return False

    # 6. Vérifier la distance annoncée
    if abs(
        distance_calculee - resultat["distance"]
    ) > EPS:
        return False

    # 7. Vérifier le nombre de camions
    nombre_camions = sum(bool(t) for t in routes)

    if nombre_camions != resultat["vehicles_used"]:
        return False

    return True
