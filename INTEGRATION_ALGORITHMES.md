# Ajouter la RVV et les deux méthodes exactes

La plateforme intègre actuellement Clarke-Wright et Clarke-Wright suivi de Tabou. La recherche à voisinage variable (RVV) reste à développer. Branch and Bound et la programmation linéaire en nombres entiers (PLNE) sont déjà implémentés par Hakim dans le dossier `exact/` de la branche [`origin/exact`, commit `8c3f3e0`](https://github.com/nada12-6/smart_waste/tree/8c3f3e0/exact).

## 1. Utiliser la même instance pour toutes les méthodes

FastAPI reçoit le scénario et appelle `depuis_tables` dans [model/instance.py](model/instance.py). Le modèle filtre les bacs sous le seuil, puis calcule les distances. Les algorithmes travaillent avec cette instance, que le scénario vienne de l'interface ou des fichiers CSV.

| Champ de l'instance | Contenu |
| --- | --- |
| `distances` | Matrice en kilomètres. L'indice `0` est le dépôt et les indices `1` à `n` sont les bacs sélectionnés. |
| `quantite_reelle` | Demandes en litres. La demande du client `i` se trouve à l'indice `i - 1`. |
| `capacites` | Capacités des camions dans l'ordre où ils sont affichés. |
| `poubelles` | Bacs sélectionnés avec leurs identifiants d'origine. |

L'API web attend une liste par camion dans cet ordre. Par exemple, `[[3, 1], [], [2]]` représente trois camions, dont le deuxième ne roule pas. Le dépôt est implicite au début et à la fin de chaque tournée. Chaque client doit apparaître exactement une fois, et chaque camion doit rester dans sa capacité.

Réutilise `valider` dans [api/adapters.py](api/adapters.py) pour vérifier ces règles, recalculer les charges et la distance, puis convertir les indices internes en identifiants de bacs pour la carte.

## 2. Ajouter la recherche à voisinage variable

Crée `algorithmes/rvv.py`. Pars des tournées de Clarke-Wright et travaille sur une copie pour conserver la solution de référence. Essaie plusieurs voisinages, par exemple dans cet ordre.

1. **2-opt** inverse une portion de tournée pour essayer de raccourcir le trajet d'un camion.
2. **Relocate** déplace un bac vers une autre position, éventuellement dans la tournée d'un autre camion. Vérifie alors la capacité du camion qui le reçoit.
3. **Swap** échange deux bacs. S'ils appartiennent à deux camions, vérifie les deux charges après l'échange.

Conserve la meilleure solution réalisable. Quand une amélioration est acceptée, repars du premier voisinage. Pour explorer au-delà d'un minimum local, ajoute une perturbation réalisable avant la recherche locale suivante. Arrête la recherche après un budget de temps ou d'itérations et renvoie la meilleure solution connue, même si c'est la solution de départ. Si tu utilises du hasard, accepte une graine pour pouvoir reproduire un résultat.

Dans `api/adapters.py`, branche un adaptateur sous l'identifiant `rvv` dans `AMELIORATIONS`. Il reçoit `(instance, routes_initiales)` et renvoie les routes internes. Tu peux reprendre la structure de `ameliorer_tabou`. L'API sait déjà exposer les entrées de `AMELIORATIONS`. Pour les voir dans React, suis l'étape 5.

## 3. Reprendre les solveurs de Hakim

**État actuel.** Les quatre tests de Hakim passent sous Windows avec PuLP 3.3.2 et CBC. Les deux méthodes ont aussi trouvé la même distance sur une petite instance préparée par FastAPI, avec des identifiants de bacs non consécutifs et des camions de capacités différentes. Le calcul peut être réutilisé. L'intégration web demande un adaptateur et deux corrections ciblées avant de proposer une résolution avec un budget de temps.

Sur `feature/web-app`, récupère uniquement le module et ses tests. Cette commande utilise la révision examinée pour que le point de départ soit reproductible.

```sh
git restore --source=8c3f3e0 -- exact/__init__.py exact/common.py exact/branch_bound.py exact/plne.py tests/test_exact.py
```

Ajoute `pulp>=3.0,<4.0` à [api/requirements.txt](api/requirements.txt) et installe `pytest>=8.0` dans l'environnement de développement pour exécuter `python -m pytest tests/test_exact.py`. Utilise le Python de l'environnement virtuel pour ces commandes. Vérifie aussi que CBC est disponible sur le PC qui exécute FastAPI. La version examinée utilise `pulp.PULP_CBC_CMD`, dont la suppression est annoncée pour PuLP 4.

Garde le `main.py` et le `model/instance.py` de `feature/web-app`. Le `main.py` de Hakim est une démonstration en ligne de commande et sa version de `model/instance.py` ne fournit pas `depuis_tables`, dont l'API web a besoin. Les deux fonctions ci-dessous acceptent déjà le dictionnaire que `depuis_tables` construit.

- **Branch and Bound.** Appelle `resoudre_branch_and_bound(instance, max_poubelles=..., time_limit=...)` depuis `exact/branch_bound.py`. Ajoute d'abord l'import `import time` dans ce fichier. L'appel avec `time_limit` utilise `time.monotonic()` et échoue actuellement avec une `NameError`. Fixe côté serveur une limite sur les bacs **sélectionnés** et un délai. Le calcul préalable des tournées explore les sous-ensembles de clients, ce qui coûte vite cher.
- **PLNE.** Appelle `resoudre_plne(instance, max_poubelles=..., time_limit=...)` depuis `exact/plne.py`. Avant de renvoyer `optimal=True`, vérifie à la fois `modele.status == pulp.LpStatusOptimal` et `modele.sol_status == pulp.LpSolutionOptimal`. Avec PuLP 3.3.2, une sortie CBC « Stopped on time » avec une solution connue peut donner le statut « Optimal » et le statut de solution « Solution Found ». Pour une première intégration, utilise le chemin `LimiteResolutionExacte` lorsque la preuve manque, même si CBC a trouvé une tournée réalisable. Laisse `mip_gap` désactivé si l'interface annonce un optimum prouvé. Fixe aussi une limite sur le nombre de bacs, car le délai de CBC s'applique à la résolution et la construction du modèle a lieu avant.

## 4. Adapter les tournées au format de la carte

Les deux solveurs renvoient directement les identifiants des bacs et omettent les camions inutilisés. Branch and Bound trie en plus les capacités par ordre décroissant avant le calcul. Passer ces tournées directement à `valider` échoue dès que les identifiants ou les positions des camions ne correspondent pas à son format.

Dans un adaptateur web commun aux deux solveurs, procède ainsi.

1. Associe chaque identifiant de bac à son indice interne `1..n` à partir de `instance["poubelles"]`. Convertis les routes et calcule leurs charges avec `quantite_reelle`.
2. Trie les routes de la plus chargée à la moins chargée. Associe-les une à une aux camions triés de la plus grande capacité à la plus petite, tout en gardant l'indice d'origine de chaque camion. Place chaque route à cet indice dans une liste initialement remplie de routes vides. Cette affectation fonctionne avec les contraintes actuelles, où les camions se distinguent uniquement par leur capacité et partagent la même matrice de distances.
3. Passe les routes remises en ordre à `valider`. La fonction vérifie la couverture et les charges, recalcule la distance et rend à la carte les identifiants de bacs d'origine. Vérifie que la distance recalculée correspond à celle du solveur, avec une tolérance numérique.

Par exemple, avec les capacités `[6, 2, 12]` et les bacs `40` et `80` demandant respectivement 5 et 10 L, les tournées pour la carte doivent être `[[40], [], [80]]`, quel que soit l'ordre de sortie du solveur. Sans bac sélectionné, l'adaptateur renvoie une route vide par camion.

## 5. Relier les méthodes à l'API et à la carte

- **API.** Garde `AMELIORATIONS` pour Tabou et RVV, qui démarrent avec Clarke-Wright. Ajoute un registre séparé pour les solveurs indépendants avec leurs identifiants actuels `branch_and_bound` et `plne`. Mets à jour `GET /api/algorithms` et `POST /api/solve` dans [api/main.py](api/main.py). Appelle les méthodes exactes directement sur l'instance préparée, même si Clarke-Wright échoue. Pour `POST /api/compare`, conserve la comparaison Clarke-Wright / Tabou par défaut et ajoute les méthodes exactes sur demande. Si une méthode atteint sa limite, affiche son statut tout en gardant les résultats des autres méthodes.
- **Résultats.** Garde les champs utilisés par l'interface (`method`, `routes`, `loads`, `distance` et `seconds`). Transmets `status` et `optimal` après validation. Traite `LimiteResolutionExacte` avant l'erreur générique `RuntimeError` pour distinguer une limite atteinte d'un incident. Une limite de taille ou de temps ne permet de conclure ni à l'infaisabilité ni à l'optimalité. Affiche l'écart à l'optimum uniquement si une méthode a prouvé cet optimum sur la même instance. Indique si les temps comparés incluent l'initialisation par Clarke-Wright.
- **Interface.** Dans [frontend/src/main.tsx](frontend/src/main.tsx), utilise les identifiants renvoyés par `GET /api/algorithms` pour remplir le sélecteur, envoyer la méthode choisie et associer chaque résultat à son bouton dans **Comparaison**. Le code actuel utilise deux positions fixes. Fais aussi évoluer l'historique vers des identifiants, en conservant la lecture des anciennes entrées `0` (Clarke-Wright) et `1` (Tabou). Mets à jour le type `Result` dans [frontend/src/solver.ts](frontend/src/solver.ts) pour afficher le statut des méthodes exactes. La carte et l'animation réutilisent les routes existantes tant que les identifiants des bacs et l'ordre des camions sont conservés.

## 6. Tester l'intégration

- Lance les tests de Hakim avec `python -m pytest tests/test_exact.py`. Sur une petite instance de coût connu, vérifie aussi que l'optimum est inférieur ou égal aux coûts des solutions approchées.
- Teste l'adaptateur avec des identifiants non consécutifs, des capacités différentes dans un ordre non trié et un camion inutilisé au milieu. Vérifie aussi les cas sans bac sélectionné, avec une capacité atteinte exactement et avec une instance infaisable.
- Teste une limite de temps sur Branch and Bound après l'ajout de l'import. Pour la PLNE, vérifie que le cas « Optimal » / « Solution Found » ne produit jamais le badge « Optimal ». Dans les deux cas, vérifie le statut affiché par l'API et l'interface.
- Compare la RVV à Clarke-Wright sur les mêmes données. La RVV doit au moins conserver la solution de départ. Vérifie aussi l'absence de surcharge et de bacs manquants ou dupliqués.
- Dans le navigateur, choisis chaque méthode, affiche ses tournées, recharge un scénario depuis l'historique, puis ouvre le JSON exporté pour contrôler les statuts et les routes.

Les commandes de tests et de lancement sont dans le [guide de démarrage](WEB.md).
