#tester la capacité totale de la flotte de camions
#tester la capacite totale et individuelle

def verifier_faisabilite(instance):
    quantite_reelle=instance['quantite_reelle']
    capacites = instance['capacites']

    if len(capacites) == 0:
        return False, "Erreur: aucun camion disponible."
    if any(q<= 0 for q in capacites):
        return False, "Erreur: capacité de camion invalide."
    if any(q<0 for q in quantite_reelle):
        return False, "Erreur: la quantite a collecter est négative."

    #test de la caapcité totale
    quantite_totale=sum(quantite_reelle)
    capacite_totale=sum(capacites)

    if quantite_totale > capacite_totale :
        return False, (
            f"Instance infaisable: quantité totale = {quantite_totale},"
            f"capacité totale= {capacite_totale}."
        )

    #test 2: chaque poubelle doit tenir au moins un camion
    capacite_max= max(capacites)

    for i, q in enumerate(quantite_reelle):
        if q > capacite_max:
            return False, (
                f"Instance infaisable : la poubelle "
                f"{instance['poubelles'].iloc[i]['id']} "
                f"demande {q}, mais le plus grand camion "
                f"a une capacité de {capacite_max}."
            )

    return True, "Les tests préliminaires de faisabilité sont validés."