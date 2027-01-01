# Lancer Smart Waste sur un autre PC

L'application permet de générer un scénario de collecte, de comparer Clarke-Wright et Tabou, puis de visualiser les tournées à Marrakech.

## 1. Préparer le PC

Installe Git, Python 3.11 ou 3.12 et Node.js 22.14 ou plus récent (Node.js 24 LTS convient). Vérifie que `git --version`, `python --version` et `node --version` répondent dans un terminal. Le premier lancement télécharge les dépendances Python et JavaScript, donc une connexion Internet est nécessaire. Si le dépôt est privé, utilise un compte GitHub qui y a accès.

```sh
git clone --branch feature/web-app https://github.com/nada12-6/smart_waste.git
cd smart_waste
```

## 2. Démarrer sous Windows

Double-clique sur `lancer.cmd` dans le dossier du projet, ou exécute `.\lancer.cmd` dans PowerShell. Au premier lancement, le script crée l'environnement Python, installe les dépendances, compile le frontend et exécute les tests Python. Il démarre ensuite FastAPI et ouvre le navigateur.

Si le navigateur ne s'ouvre pas, va sur [http://127.0.0.1:8000](http://127.0.0.1:8000). Garde le terminal ouvert pendant l'utilisation. Pour arrêter le serveur, appuie sur **Ctrl+C** dans ce terminal.

## 3. Démarrer manuellement

Depuis la racine du projet, crée l'environnement, installe les dépendances et lance les tests.

**Windows PowerShell**

```powershell
python -m venv .venv-web
.\.venv-web\Scripts\python.exe -m pip install -r api/requirements.txt
.\.venv-web\Scripts\python.exe -B -m unittest discover -s tests
```

**macOS ou Linux**

```sh
python3 -m venv .venv-web
.venv-web/bin/python -m pip install -r api/requirements.txt
.venv-web/bin/python -B -m unittest discover -s tests
```

Puis, depuis la racine, installe et compile le frontend. Dans PowerShell, remplace `npm` par `npm.cmd` si l'exécution de scripts est bloquée.

```sh
cd frontend
npm ci
npm test
npm run build
cd ..
```

Démarre FastAPI avec la commande de ton système, puis ouvre [http://127.0.0.1:8000](http://127.0.0.1:8000).

```powershell
.\.venv-web\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

```sh
.venv-web/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Après une modification du frontend, relance `npm run build` dans `frontend` et actualise la page. En développement, tu peux aussi garder FastAPI sur le port 8000, lancer `npm run dev` dans un second terminal et ouvrir l'adresse affichée par Vite. Vite transmet les appels `/api` à FastAPI.

## 4. Vérifier que tout fonctionne

1. Ouvre **Scénario** et clique sur **Générer**. Le nombre de bacs à collecter se met à jour selon le seuil. Le compteur **Poubelles** régénère la liste avec la même graine. Le bouton **Générer** avance la graine.
2. Clique sur **Comparaison**. Choisis l'une des méthodes pour afficher ses tournées. La distance est calculée à vol d'oiseau, quel que soit le fond de carte. Tabou part des tournées de Clarke-Wright et peut les améliorer.
3. Lance la lecture. Les camions avancent et les bacs collectés sont cochés. **Pause** fige la simulation et **Revenir au début** remet les camions au dépôt.
4. Clique sur **Enregistrer** pour mémoriser le scénario dans ce navigateur. Pour le retrouver, ouvre **Historique**, sélectionne le scénario puis clique sur **Calculer les tournées**. **Exporter en JSON** télécharge les paramètres et les résultats disponibles.

Le scénario par défaut utilise 55 bacs, la graine 42, un seuil de 70 %, des bacs de 150 L et trois camions de 800, 850 et 900 L. Les calculs web se font en mémoire. Lance `python data/generated_data.py` uniquement si tu veux régénérer le fichier `data/poubelles.csv`.

Si la page renvoie une erreur 404, vérifie que `frontend/dist/index.html` existe et relance FastAPI après la compilation. Si le port 8000 est déjà occupé, ferme le serveur précédent ou choisis un autre port dans la commande manuelle et ouvre l'adresse correspondante.

Pour ajouter une méthode de résolution, consulte le [guide d'intégration des algorithmes](INTEGRATION_ALGORITHMES.md).
