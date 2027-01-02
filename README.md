# Smart Waste ♻️

Smart Waste simule la collecte des déchets à Marrakech. L’application compare **six algorithmes** sur les mêmes bacs et les mêmes camions. Elle affiche les tournées sur une carte interactive, avec les distances, les temps de calcul et les charges.

## Lancer l’application sur un autre PC

### 1. Installer les prérequis

Pour une nouvelle installation, utilise [Git](https://git-scm.com/downloads), [Python 3.12](https://www.python.org/downloads/) et [Node.js 24 avec npm](https://nodejs.org/). Sous Windows, active l’option d’ajout de Python au `PATH` pendant l’installation. Ouvre ensuite un nouveau terminal.

Vérifie les installations avec `git --version`, `python --version`, `node --version` et `npm --version`. Sur macOS ou Linux, utilise `python3`. Si PowerShell bloque `npm`, utilise `npm.cmd`.

Une connexion Internet est nécessaire pour récupérer le projet et ses dépendances. Si GitHub demande une authentification, utilise un compte qui a accès au dépôt.

### 2. Récupérer la branche principale

Dans le dossier où tu souhaites installer le projet, exécute ces commandes.

```sh
git clone --branch main https://github.com/nada12-6/smart_waste.git
cd smart_waste
```

### 3. Démarrer sous Windows

Double-clique sur [lancer.cmd](lancer.cmd) dans le dossier `smart_waste`, ou lance-le depuis PowerShell.

```powershell
.\lancer.cmd
```

Au premier démarrage, le script crée l’environnement Python `.venv-web`, installe les dépendances de l’API et compile l’interface React. Il exécute ensuite les tests Python, démarre FastAPI et ouvre le navigateur. Les fois suivantes, tu peux réutiliser le même lanceur.

**Ouvre [http://127.0.0.1:8000](http://127.0.0.1:8000)** si le navigateur ne s’ouvre pas automatiquement. Garde le terminal ouvert pendant la simulation. Pour arrêter le serveur, appuie sur **Ctrl + C** dans ce terminal.

### Alternative pour macOS ou Linux

Depuis le dossier `smart_waste`, exécute les commandes suivantes.

```sh
python3 -m venv .venv-web
.venv-web/bin/python -m pip install -r api/requirements.txt
cd frontend
npm ci
npm run build
cd ..
.venv-web/bin/python -B -m unittest discover -s tests
.venv-web/bin/python -B demarrer.py
```

Pour les lancements suivants, seule la dernière commande est nécessaire si les sources et les dépendances n’ont pas changé.

## Vérifier l’installation en comparant les six méthodes

1. Ouvre **Scénario** et choisis **15 bacs**. Conserve la graine **42**, le seuil de **70 %**, la capacité de **150 L** par bac et les trois camions de **800, 850 et 900 L**.
2. Vérifie que **5 bacs sur 15** sont retenus. Sur petit écran, ferme le volet de configuration.
3. Clique sur **Comparaison**. Les six calculs démarrent ensemble. Sur cet exemple, les six méthodes ont obtenu **18,5955 km** lors des essais. Les temps dépendent du PC.
4. Clique sur une ligne de résultat pour afficher les tournées, puis sur **Lecture** pour suivre les camions. L’onglet **Flotte** donne les charges et l’ordre des arrêts.
5. Rouvre **Comparaison** pour relancer les calculs ou **Exporter en JSON**. Pour conserver le scénario dans ce navigateur, utilise **Enregistrer**, puis **Historique**.

Pour voir davantage de différences entre les méthodes approchées, passe à **55 bacs**. Avec les réglages initiaux, 16 bacs sont retenus et certains solveurs exacts peuvent atteindre leur limite.

## Les six algorithmes

| Méthode dans l’interface | Famille | Principe |
| --- | --- | --- |
| [Clarke-Wright](algorithmes/clarke_wright.py) | Heuristique constructive | Fusionne les tournées selon les économies de distance et les capacités disponibles. Sert de référence. |
| [Clarke-Wright + Tabou](algorithmes/tabou.py) | Métaheuristique | Explore des modifications de la solution initiale et mémorise temporairement les déplacements récents pour limiter les cycles. |
| [Clarke-Wright + RVV](algorithmes/rvv.py) | Métaheuristique | La recherche à voisinage variable alterne perturbations et recherche locale par inversion de segment, déplacement et échange de bacs. |
| [Branch and Bound](algorithmes/exact/branch_bound.py) | Méthode exacte | Explore les affectations possibles et écarte celles qui ne peuvent pas améliorer la meilleure solution connue. |
| [Programmation dynamique](algorithmes/exact/programmation_dynamique.py) | Méthode exacte | Mémorise les coûts des sous-problèmes pour répartir les sous-ensembles de bacs entre les camions. |
| [PLNE](algorithmes/exact/plne.py) | Méthode exacte | La programmation linéaire en nombres entiers modélise les affectations et les trajets avec PuLP, puis utilise le solveur CBC. |

### Lire les graphiques

- **Distance** — somme des distances parcourues par tous les camions, retours au dépôt compris. Les distances sont calculées à vol d’oiseau, même sur le fond OpenStreetMap.
- **Temps** — durée de calcul de chaque méthode en millisecondes. Tabou et RVV incluent l’initialisation par Clarke-Wright. Les calculs simultanés peuvent influencer les mesures.
- **Gain** — réduction de la distance par rapport à Clarke-Wright. Si la distance de référence est positive, le gain vaut `100 × (distance de référence − distance obtenue) / distance de référence`.
- **Optimum prouvé** — un solveur exact a confirmé qu’aucune solution réalisable n’est plus courte. Sans cette preuve, la meilleure distance affichée reste la meilleure trouvée parmi les résultats disponibles.

L’interface accorde **5 secondes par méthode exacte**. Branch and Bound accepte jusqu’à **12 bacs retenus**, la programmation dynamique et la PLNE jusqu’à **16**. Ces [limites web](api/exact.py) portent sur les bacs qui atteignent le seuil. Si une limite est atteinte, la comparaison conserve les autres résultats. Augmente le seuil ou réduis le nombre de bacs pour réessayer.

## Modèle et données

Le projet traite un problème de tournées de véhicules à capacité limitée (**CVRP**) avec des camions de capacités différentes. Chaque camion utilisé part du dépôt et y revient. Chaque bac sélectionné doit être visité exactement une fois, sans dépasser la capacité du camion.

Le volume d’un bac en litres vaut `contenance × remplissage / 100`. Un bac rempli exactement au seuil est retenu. Avant le calcul, le programme vérifie que la flotte peut transporter le volume total et que chaque bac tient dans au moins un camion. L’affectation complète doit ensuite être validée.

L’application web génère les scénarios en mémoire. Les scripts Python utilisent aussi les exemples [poubelles.csv](data/poubelles.csv) et [camions.csv](data/camions.csv). La commande `python data/generated_data.py` réécrit le premier fichier et n’est pas nécessaire au lancement de l’application.

## Mise à jour et dépannage

- **Port 8000 déjà occupé** — vérifie si [Smart Waste](http://127.0.0.1:8000) est déjà ouvert. Pour le redémarrer, arrête le serveur précédent avec **Ctrl + C**.
- **Page 404 ou ancienne interface** — arrête le serveur, exécute `npm ci` puis `npm run build` dans `frontend`, reviens à la racine et relance le serveur. Vérifie la présence de `frontend/dist/index.html`.
- **PLNE indisponible** — vérifie que tu utilises l’environnement `.venv-web`. Le fichier [api/requirements.txt](api/requirements.txt) installe PuLP 3. Si CBC reste introuvable, installe le solveur CBC pour ton système et rends la commande `cbc` accessible dans le `PATH`.

Pour actualiser une installation Windows existante après une modification des dépendances ou de l’interface, arrête le serveur puis exécute ces commandes à la racine du dépôt.

```powershell
git pull --ff-only origin main
.\.venv-web\Scripts\python.exe -m pip install -r api/requirements.txt
cd frontend
npm.cmd ci
npm.cmd run build
cd ..
.\lancer.cmd
```

## Tests et démonstrations Python

Après l’installation, les commandes suivantes lancent la suite Python complète, les tests de l’interface et les démonstrations sur les données d’exemple. Sous macOS ou Linux, remplace `.\.venv-web\Scripts\python.exe` par `.venv-web/bin/python` et `npm.cmd` par `npm`.

```powershell
.\.venv-web\Scripts\python.exe -m pip install -r requirements.txt
.\.venv-web\Scripts\python.exe -B -m pytest -q
npm.cmd --prefix frontend test
.\.venv-web\Scripts\python.exe -B main.py
.\.venv-web\Scripts\python.exe -B demo_rvv.py
```
