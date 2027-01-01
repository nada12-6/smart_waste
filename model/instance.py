import numpy as np
import pandas as pd

DEPOT= (5,5)

def preparer_instance():

    df_poubelles= pd.read_csv("data/poubelles.csv")
    df_camions=pd.read_csv("data/camions.csv")

    return depuis_tables(df_poubelles, df_camions)


def depuis_tables(df_poubelles, df_camions, depot=DEPOT):
    df_poubelles = df_poubelles.copy()
    colonnes_poubelles= {
    "id","x","y","contenance","remplissage","quantite","selection"
    }
    if not colonnes_poubelles.issubset(df_poubelles.columns):
        raise ValueError("colonnes manquantes dans poubelles.csv")
    if not {"id","capacite"}.issubset(df_camions.columns):
        raise ValueError("colonnes manquantes dans camions.csv")
      # 3. Convertir la sélection en booléen
    df_poubelles["selection"] = (
        df_poubelles["selection"]
        .astype(str)
        .str.lower()
        .isin(["true", "1", "yes"])
    )
     # 4. Garder uniquement les poubelles sélectionnées
    poubelles = df_poubelles[
        df_poubelles["selection"]
    ].copy()
     # 5. Récupérer les camions
    camions = df_camions.copy()

    # 6. Construire les coordonnées
    coordonnees = [tuple(depot)]

    for _, p in poubelles.iterrows():
        coordonnees.append((p["x"], p["y"]))

     # 7. Calculer la matrice des distances
    n = len(coordonnees)
    distances = np.zeros((n, n))

    for i in range(n):
        for j in range(n):
            distances[i][j] = np.sqrt(
                (coordonnees[i][0] - coordonnees[j][0]) ** 2
                + (coordonnees[i][1] - coordonnees[j][1]) ** 2
            )

    instance = {
        "poubelles": poubelles,
        "camions": camions,
        "quantite_reelle": poubelles["quantite"].to_numpy(),
        "capacites": camions["capacite"].to_numpy(),
        "distances": distances,
        "depot": depot
    }

    return instance
