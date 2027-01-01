"""Génération en mémoire ou export CSV explicite depuis la racine."""
import numpy as np
import pandas as pd


def table_poubelles(ids, coordonnees, contenances, remplissages, seuil):
    remplissages = np.asarray(remplissages)
    return pd.DataFrame({
        "id": ids,
        "x": coordonnees[:, 0],
        "y": coordonnees[:, 1],
        "contenance": contenances,
        "remplissage": remplissages,
        "quantite": contenances * remplissages / 100,
        "seuil": seuil,
        "selection": remplissages >= seuil,
    })


def generer_poubelles(n=15, seed=42, seuil=70, contenance=None):
    """Sans contenance explicite, reproduire le CSV historique de Nada."""
    rng = np.random.RandomState(seed)
    coords = rng.uniform(0, 10, size=(n, 2))
    contenances = rng.choice([100, 120, 150, 200], size=n)
    # Garder le même flux aléatoire pour les positions et taux du CSV.
    if contenance is not None:
        contenances.fill(contenance)
    taux = rng.randint(0, 101, size=n, dtype=np.int64)
    return table_poubelles(range(1, n + 1), coords, contenances, taux, seuil)


if __name__ == "__main__":
    df = generer_poubelles()
    df.to_csv("data/poubelles.csv", index=False)
    print("Données enregistrées dans data/poubelles.csv")
    print(df.head())
