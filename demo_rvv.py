"""Depuis la racine du projet, lancer python demo_rvv.py."""
import pandas as pd

from api.adapters import comparer, depuis_tables
from data.generated_data import generer_poubelles
from model.instance import preparer_instance


def afficher(nom, instance):
    print(f"\n{nom} - {len(instance['poubelles'])} bacs sélectionnés")
    depart, resultat = comparer(instance, "rvv")
    for titre, r in [("Clarke-Wright", depart), ("Clarke-Wright + RVV", resultat)]:
        print(f"{titre} : distance {r['distance']:.4f}")
        for k, (route, charge) in enumerate(zip(r["routes"], r["loads"])):
            trajet = " -> ".join(map(str, ["Dépôt", *route, "Dépôt"])) if route else "inactif"
            print(f"  Camion {k+1} ({charge:.1f}/{instance['capacites'][k]} L) : {trajet}")
    gain = depart["distance"] - resultat["distance"]
    pourcentage = 100 * gain / depart["distance"] if depart["distance"] else 0
    print(f"Réduction de distance : {pourcentage:.2f} %")


if __name__ == "__main__":
    afficher("Données CSV", preparer_instance())
    bacs = generer_poubelles(n=55, seed=42, seuil=70, contenance=150)
    flotte = pd.DataFrame({"id": [1, 2, 3], "capacite": [800, 850, 900]})
    afficher("Scénario simulé", depuis_tables(bacs, flotte))
