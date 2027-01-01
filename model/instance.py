

from pathlib import Path

import numpy as np
import pandas as pd


# Position du dépôt dans notre espace 2D
DEPOT = (5.0, 5.0)

# Dossier racine du projet
ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data"


def preparer_instance(seuil=70):

    # 1. Vérification du seuil
    if not 0 <= seuil <= 100:
        raise ValueError(
            "Le seuil doit être compris entre 0 et 100."
        )

    # 2. Charger les CSV
    chemin_poubelles = DATA_DIR / "poubelles.csv"
    chemin_camions = DATA_DIR / "camions.csv"

    df_poubelles = pd.read_csv(chemin_poubelles)
    df_camions = pd.read_csv(chemin_camions)

    # 3. Vérifier les colonnes
    colonnes_poubelles = {
        "id", "x", "y", "contenance", "remplissage"
    }

    colonnes_camions = {
        "id", "capacite"
    }

    if not colonnes_poubelles.issubset(df_poubelles.columns):
        raise ValueError(
            "Colonnes manquantes dans poubelles.csv"
        )

    if not colonnes_camions.issubset(df_camions.columns):
        raise ValueError(
            "Colonnes manquantes dans camions.csv"
        )

    # 4. Vérifier les identifiants
    if df_poubelles["id"].isna().any():
        raise ValueError("Identifiant de poubelle manquant.")

    if df_camions["id"].isna().any():
        raise ValueError("Identifiant de camion manquant.")

    if df_poubelles["id"].duplicated().any():
        raise ValueError("Identifiants de poubelles dupliqués.")

    if df_camions["id"].duplicated().any():
        raise ValueError("Identifiants de camions dupliqués.")

    # 5. Convertir les colonnes numériques
    colonnes_num = [
        "x", "y", "contenance", "remplissage"
    ]

    for col in colonnes_num:
        df_poubelles[col] = pd.to_numeric(
            df_poubelles[col],
            errors="coerce"
        )

    df_camions["capacite"] = pd.to_numeric(
        df_camions["capacite"],
        errors="coerce"
    )

    # 6. Vérifier les données numériques
    if not np.isfinite(
        df_poubelles[colonnes_num].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Données numériques invalides dans poubelles.csv."
        )

    if not np.isfinite(
        df_camions["capacite"].to_numpy(dtype=float)
    ).all():
        raise ValueError(
            "Capacités de camions invalides."
        )

    if (df_poubelles["contenance"] <= 0).any():
        raise ValueError("Contenance invalide.")

    if not df_poubelles["remplissage"].between(0, 100).all():
        raise ValueError(
            "Le remplissage doit être entre 0 et 100 %."
        )

    if (df_camions["capacite"] <= 0).any():
        raise ValueError("Capacité de camion invalide.")

    # 7. Calculer les quantités réelles
    df_poubelles["quantite"] = (
        df_poubelles["contenance"]
        * df_poubelles["remplissage"] / 100
    )

    # 8. Recalculer la sélection selon le seuil
    df_poubelles["selection"] = (
        df_poubelles["remplissage"] >= seuil
    ).astype(int)

    # 9. Conserver toutes les poubelles pour l'affichage
    toutes_poubelles = df_poubelles.copy()

    # 10. Sélectionner les poubelles à collecter
    poubelles = df_poubelles[
        df_poubelles["selection"] == 1
    ].copy().reset_index(drop=True)

    camions = df_camions.copy().reset_index(drop=True)

    # 11. Préparer les quantités et capacités
    quantite_reelle = poubelles[
        "quantite"
    ].astype(float).tolist()

    demandes = [0.0] + quantite_reelle

    capacites = camions[
        "capacite"
    ].astype(float).tolist()

    # 12. Conserver les identifiants réels
    ids_poubelles = (
        [None] + poubelles["id"].tolist()
    )

    ids_camions = camions["id"].tolist()

    # 13. Construire les coordonnées
    coordonnees = [DEPOT]

    for _, p in poubelles.iterrows():
        coordonnees.append(
            (float(p["x"]), float(p["y"]))
        )

    # 14. Construire la matrice des distances
    points = np.asarray(coordonnees, dtype=float)

    differences = (
        points[:, None, :] - points[None, :, :]
    )

    distances = np.sqrt(
        np.sum(differences ** 2, axis=2)
    )

    # 15. Retourner l'instance
    instance = {
        "poubelles": poubelles,
        "toutes_poubelles": toutes_poubelles,
        "camions": camions,

        "quantite_reelle": quantite_reelle,
        "demandes": demandes,
        "capacites": capacites,

        "distances": distances,
        "depot": DEPOT,

        "seuil": seuil,

        "ids_poubelles": ids_poubelles,
        "ids_camions": ids_camions
    }

    return instance
