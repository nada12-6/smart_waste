# Ajouter la RVV et les deux méthodes exactes

Ce guide décrit les étapes pour ajouter la recherche à voisinage variable (RVV), Branch and Bound et la programmation linéaire en nombres entiers (PLNE). La plateforme intègre actuellement Clarke-Wright et Clarke-Wright suivi de Tabou.

## 1. Utiliser la même instance pour toutes les méthodes

FastAPI reçoit le scénario et appelle `depuis_tables` dans [model/instance.py](model/instance.py). Le modèle filtre les bacs sous le seuil, puis calcule les distances. Les algorithmes travaillent avec cette instance, que le scénario vienne de l'interface ou des fichiers CSV.

| Champ de l'instance | Contenu |
| --- | --- |
| `distances` | Matrice en kilomètres. L'indice `0` est le dépôt et les indices `1` à `n` sont les bacs sélectionnés. |
| `quantite_reelle` | Demandes en litres. La demande du client `i` se trouve à l'indice `i - 1`. |
| `capacites` | Capacités des camions dans l'ordre où ils sont affichés. |
| `poubelles` | Bacs sélectionnés avec leurs identifiants d'origine. |

Chaque solveur doit fournir une liste par camion dans cet ordre. Par exemple, `[[3, 1], [], [2]]` représente trois camions, dont le deuxième ne roule pas. Le dépôt est implicite au début et à la fin de chaque tournée. Chaque client doit apparaître exactement une fois, et chaque camion doit rester dans sa capacité.

Réutilise `valider` dans [api/adapters.py](api/adapters.py) pour vérifier ces règles, recalculer les charges et la distance, puis convertir les indices internes en identifiants de bacs pour la carte.

## 2. Ajouter la recherche à voisinage variable

Crée `algorithmes/rvv.py`. Pars des tournées de Clarke-Wright et travaille sur une copie pour conserver la solution de référence. Essaie plusieurs voisinages, par exemple dans cet ordre.

1. **2-opt** inverse une portion de tournée pour essayer de raccourcir le trajet d'un camion.
2. **Relocate** déplace un bac vers une autre position, éventuellement dans la tournée d'un autre camion. Vérifie alors la capacité du camion qui le reçoit.
3. **Swap** échange deux bacs. S'ils appartiennent à deux camions, vérifie les deux charges après l'échange.

Conserve la meilleure solution réalisable. Quand une amélioration est acceptée, repars du premier voisinage. Pour explorer au-delà d'un minimum local, ajoute une perturbation réalisable avant la recherche locale suivante. Arrête la recherche après un budget de temps ou d'itérations et renvoie la meilleure solution connue, même si c'est la solution de départ. Si tu utilises du hasard, accepte une graine pour pouvoir reproduire un résultat.

Dans `api/adapters.py`, branche un adaptateur sous l'identifiant `rvv` dans `AMELIORATIONS`. Il reçoit `(instance, routes_initiales)` et renvoie les routes internes. Tu peux reprendre la structure de `ameliorer_tabou`. L'API sait déjà exposer les entrées de `AMELIORATIONS`. Pour les voir dans React, suis l'étape 5.

## 3. Ajouter Branch and Bound

Crée `algorithmes/branch_and_bound.py`. Commence avec quelques bacs sur une instance dont tu peux vérifier la solution à la main.

1. À chaque nœud, conserve les tournées partielles, les clients restants et la charge de chaque camion. Crée les branches en ajoutant un client à la fin d'une tournée ouverte, ou en fermant cette tournée par un retour au dépôt.
2. Écarte les branches qui dépassent une capacité. Garde une borne supérieure issue d'une solution complète réalisable. Clarke-Wright peut fournir cette première solution quand il réussit. Si l'heuristique échoue, démarre la recherche sans borne supérieure finie.
3. Utilise une borne inférieure admissible. Si les arcs déjà ajoutés sont définitifs et que les distances sont positives ou nulles, la somme de ces arcs est une première borne sûre. Coupe une branche si sa borne atteint ou dépasse le coût de la meilleure solution connue.
4. Une fois l'arbre épuisé, la meilleure solution est optimale si une solution a été trouvée. Si le temps est écoulé, renvoie la meilleure solution réalisable disponible et indique que l'optimalité reste à prouver.

L'arbre peut grossir rapidement. Ajoute une limite de temps dès la première version.

## 4. Ajouter la PLNE

Crée `algorithmes/plne.py`. Si tu choisis PuLP et CBC, ajoute PuLP à [api/requirements.txt](api/requirements.txt) et vérifie que CBC fonctionne sur les systèmes visés.

1. Crée une variable binaire `x[i, j, k]` pour chaque déplacement possible du point `i` au point `j` par le camion `k`, avec `i != j`. Minimise la somme des distances parcourues.
2. Impose une seule visite par client sur l'ensemble de la flotte. Pour chaque camion et chaque client, impose autant d'entrées que de sorties. Autorise chaque camion à quitter le dépôt au plus une fois, avec un retour si son départ est utilisé.
3. Limite la somme des demandes des clients servis par chaque camion à sa capacité. Ajoute aussi des contraintes anti-sous-tournées. Par exemple, pour tout sous-ensemble non vide `S` de clients et chaque camion, limite les arcs internes à `S` à `|S| - 1`. Cela exclut les cycles qui ne passent pas par le dépôt, y compris lorsque certains clients ont une demande nulle. Cette famille de contraintes grandit vite. Pour aller plus loin, utilise une formulation avec des variables d'ordre ou de flux.
4. Après résolution, suis les arcs retenus depuis le dépôt pour reconstruire les tournées. Vérifie qu'elles respectent toutes les contraintes et que chaque route fermée revient au dépôt. Lis le statut du solveur avant d'annoncer une solution optimale. Après un arrêt sur limite de temps, n'utilise une solution que si elle est entière et réalisable.

## 5. Relier les méthodes à l'API et à la carte

- **API.** Garde `AMELIORATIONS` pour Tabou et RVV, qui démarrent avec Clarke-Wright. Ajoute un registre pour les solveurs indépendants, par exemple avec les identifiants `branch_bound` et `plne`. Mets à jour `GET /api/algorithms` et `POST /api/solve` dans [api/main.py](api/main.py). Une méthode exacte doit pouvoir être appelée même quand Clarke-Wright ne trouve pas de solution. Pour limiter le temps de réponse, impose un budget de calcul côté serveur.
- **Résultats.** Garde les champs déjà utilisés par l'interface (`method`, `routes`, `loads`, `distance` et `seconds`). Ajoute un statut pour distinguer une solution optimale d'une solution réalisable obtenue avant la limite. Distingue aussi une infaisabilité prouvée d'un arrêt sans solution trouvée. Affiche l'écart à l'optimum uniquement lorsqu'il est connu. Lors d'une comparaison, utilise la même instance pour tous les solveurs et indique si le temps inclut l'initialisation par Clarke-Wright.
- **Interface.** Dans [frontend/src/main.tsx](frontend/src/main.tsx), utilise les identifiants renvoyés par `GET /api/algorithms` pour remplir le sélecteur, envoyer la méthode choisie et associer chaque résultat à son bouton dans **Comparaison**. Le code actuel utilise deux positions fixes. Fais aussi évoluer l'historique vers des identifiants, en conservant la lecture des anciennes entrées `0` (Clarke-Wright) et `1` (Tabou). Mets à jour le type `Result` dans [frontend/src/solver.ts](frontend/src/solver.ts) pour afficher le statut des méthodes exactes. La carte et l'animation réutilisent les routes existantes tant que les identifiants des bacs et l'ordre des camions sont conservés.

## 6. Tester l'intégration

- Sur une petite instance de coût connu, vérifie que les deux méthodes exactes trouvent le même optimum et que cet optimum est inférieur ou égal aux coûts des solutions approchées.
- Vérifie les cas sans bac sélectionné, avec une capacité atteinte exactement, avec des capacités de camions différentes et avec une instance infaisable.
- Force une limite de temps courte sur les méthodes exactes et vérifie le statut affiché par l'API et l'interface.
- Compare la RVV à Clarke-Wright sur les mêmes données. La RVV doit au moins conserver la solution de départ. Vérifie aussi l'absence de surcharge et de bacs manquants ou dupliqués.
- Dans le navigateur, choisis chaque méthode, affiche ses tournées, recharge un scénario depuis l'historique, puis ouvre le JSON exporté pour contrôler les statuts et les routes.

Les commandes de tests et de lancement sont dans le [guide de démarrage](WEB.md).
