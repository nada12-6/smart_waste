import numpy as np
import pandas as pd

np.random.seed(42)

n=15
coordonnees= np.random.uniform(0,10, size=(n,2))

#contanaces max des poubelles en litres
contenances=np.random.choice(
    [100,120,150,200],
    size=n
)

#taux de remplissage entre 0 et 100%
remplissages=np.random.randint(0,101, size=n)

#quantités réelles des dechets
quantites= contenances * remplissages / 100

seuil= 70

selection= remplissages >= seuil


ids = range(1, n + 1)

df = pd.DataFrame({
    "id": ids,
    "x": coordonnees[:, 0],
    "y": coordonnees[:, 1],
    "contenance": contenances,
    "remplissage": remplissages,
    "quantite": quantites,
    "seuil": seuil,
    "selection": selection
})

df.to_csv("data/poubelles.csv", index=False)

print("Données enregistrées dans data/poubelles.csv")
print(df.head())