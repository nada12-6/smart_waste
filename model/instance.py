from pathlib import Path

import numpy as np
import pandas as pd

DEPOT = (5, 5)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def preparer_instance(
    poubelles_path: str | Path = PROJECT_ROOT / "data" / "poubelles.csv",
    camions_path: str | Path = PROJECT_ROOT / "data" / "camions.csv",
) -> dict:
    df_poubelles = pd.read_csv(poubelles_path)
    df_camions = pd.read_csv(camions_path)

    colonnes_poubelles = {
        "id",
        "x",
        "y",
        "contenance",
        "remplissage",
        "quantite",
        "selection",
    }
    if not colonnes_poubelles.issubset(df_poubelles.columns):
        raise ValueError("Colonnes manquantes dans poubelles.csv.")
    if not {"id", "capacite"}.issubset(df_camions.columns):
        raise ValueError("Colonnes manquantes dans camions.csv.")

    df_poubelles["selection"] = (
        df_poubelles["selection"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin({"true", "1", "yes", "on"})
    )
    poubelles = df_poubelles[df_poubelles["selection"]].copy()
    camions = df_camions.copy()

    coordonnees = [DEPOT]
    coordonnees.extend(
        (float(p["x"]), float(p["y"])) for _, p in poubelles.iterrows()
    )

    n = len(coordonnees)
    distances = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            distances[i][j] = np.linalg.norm(
                np.asarray(coordonnees[i], dtype=float)
                - np.asarray(coordonnees[j], dtype=float)
            )

    return {
        "poubelles": poubelles,
        "camions": camions,
        "quantite_reelle": poubelles["quantite"].to_numpy(dtype=float),
        "capacites": camions["capacite"].to_numpy(dtype=float),
        "distances": distances,
        "depot": DEPOT,
    }
