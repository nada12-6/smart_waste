#tester la capacité totale de la flotte de camions
#tester la capacite totale et individuelle


import numpy as np

EPS = 1e-6


def verifier_faisabilite(instance):

    quantites = np.asarray(
        instance["quantite_reelle"],
        dtype=float
    )

    capacites = np.asarray(
        instance["capacites"],
        dtype=float
    )

    poubelles = instance["poubelles"]

    # 1. Vérifier les camions
    if len(capacites) == 0:
        return False, "Aucun camion disponible."

    if not np.isfinite(capacites).all():
        return False, "Capacité de camion invalide."

    if np.any(capacites <= 0):
        return False, "Les capacités doivent être positives."

    # 2. Vérifier les demandes
    if not np.isfinite(quantites).all():
        return False, "Quantité invalide."

    if np.any(quantites < 0):
        return False, "Quantité négative interdite."

    # 3. Vérifier les distances
    distances = np.asarray(
        instance["distances"],
        dtype=float
    )

    if distances.shape != (
        len(quantites) + 1,
        len(quantites) + 1
    ):
        return False, "Dimensions de la matrice invalides."

    if not np.isfinite(distances).all():
        return False, "Matrice de distances invalide."

    if np.any(distances < 0):
        return False, "Distance négative interdite."

    # 4. Vérifier la demande totale
    quantite_totale = float(np.sum(quantites))
    capacite_totale = float(np.sum(capacites))

    if quantite_totale > capacite_totale + EPS:
        return False, (
            f"Demande totale = {quantite_totale}, "
            f"capacité totale = {capacite_totale}."
        )

    # 5. Vérifier chaque demande individuellement
    capacite_max = float(np.max(capacites))

    for i, q in enumerate(quantites):

        if q > capacite_max + EPS:

            identifiant = poubelles.iloc[i]["id"]

            return False, (
                f"La poubelle {identifiant} demande {q}, "
                f"mais le plus grand camion possède "
                f"une capacité de {capacite_max}."
            )

    return True, (
        "Les vérifications préliminaires sont validées."
    )
