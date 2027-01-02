
# SMART WASTE ♻️

### Optimisation des tournées de collecte des déchets urbains

Pour lancer l'interface web et comparer Clarke-Wright et Tabou, suis le [guide de démarrage](WEB.md). Le [guide d'intégration des algorithmes](INTEGRATION_ALGORITHMES.md) détaille l'ajout de la RVV, de Branch and Bound et de la PLNE.

## 1. Présentation du projet

**SMART WASTE** est un projet d'optimisation combinatoire visant à optimiser les tournées de collecte des déchets urbains dans la ville de Marrakech.

L'objectif est de déterminer les itinéraires permettant aux camions de collecte de desservir les poubelles nécessitant une collecte, tout en minimisant la distance totale parcourue et en respectant les capacités des véhicules.

Le problème est modélisé comme un **Capacitated Vehicle Routing Problem (CVRP)**, avec une flotte de véhicules pouvant avoir des capacités différentes.

## 2. Objectifs

- Sélectionner les poubelles dont le taux de remplissage dépasse un seuil défini.
- Affecter les poubelles sélectionnées aux camions disponibles.
- Respecter la capacité maximale de chaque camion.
- Visiter chaque poubelle sélectionnée exactement une fois.
- Minimiser la distance totale parcourue.
- Comparer les performances des différentes méthodes d'optimisation.

## 3. Modélisation du problème

Chaque poubelle possède :

- Une position géographique ((x_i,y_i)).
- Une capacité maximale (c_i).
- Un taux de remplissage (r_i).
- Une quantité réelle de déchets (q_i).

La quantité de déchets est calculée par :

[
q_i=c_i * r_i / 100
]

Une poubelle est sélectionnée si son taux de remplissage atteint ou dépasse le seuil défini.

Chaque camion possède une capacité maximale (Q_k).

La fonction objectif consiste à minimiser la distance totale parcourue par l'ensemble des camions, tout en respectant les contraintes d'affectation, de capacité et de construction des tournées.

## 4. Méthodes d'optimisation

Le projet prévoit l'implémentation et la comparaison de plusieurs approches d'optimisation :

### Méthodes approchées

Ces méthodes permettent de construire rapidement des solutions réalisables et de rechercher de meilleures tournées, notamment pour les instances de grande taille.

- **Clarke-Wright (méthode des économies)** : heuristique constructive permettant de générer une solution initiale par fusion progressive des tournées.
- **Recherche à voisinage variable (VNS / RVV)** : métaheuristique explorant différents voisinages, notamment 2-opt, Relocate et Swap.
- **Recherche Tabou (Tabu Search)** : métaheuristique utilisant une mémoire à court terme (liste tabou) pour éviter les cycles et explorer efficacement l'espace des solutions.

### Méthodes exactes

Ces méthodes visent à déterminer une solution optimale ou à fournir une preuve d'optimalité, dans la limite des capacités de calcul.

- **Branch and Bound** : méthode exacte basée sur l'exploration et l'élagage de l'espace des solutions.
- **Programmation linéaire en nombres entiers (PLNE)** : formulation mathématique du CVRP, pouvant être résolue à l'aide de solveurs tels que CBC via PuLP.

Les deux approches sont disponibles dans le module `exact` :

- `resoudre_branch_and_bound(instance)` utilise une exploration exacte par sous-masques avec programmation dynamique pour les tournées.
- `resoudre_plne(instance)` formule le CVRP avec des variables binaires d'arcs, d'affectation et les contraintes de sous-tours de Miller-Tucker-Zemlin.

Les méthodes retournent la même structure de solution : statut, optimalité, distance totale, tournées et nombre de véhicules utilisés.

Pour empêcher une exécution exacte trop coûteuse :

- `resoudre_branch_and_bound(instance, max_poubelles=20, time_limit=...)` limite par défaut à 20 poubelles et accepte une limite de temps en secondes.
- `resoudre_plne(instance, time_limit=..., max_poubelles=...)` accepte une limite de temps et une limite optionnelle de taille.
- Lorsqu’une limite est atteinte, les méthodes lèvent `LimiteResolutionExacte` avec un message explicite indiquant que l’optimalité n’a pas pu être prouvée.

## 5. Technologies utilisées

- **Python 3** : langage principal de développement.
- **Pandas** : manipulation et préparation des données.
- **NumPy** : calculs numériques et matrices de distances.
- **unittest et Node.js** : tests Python et tests du frontend.
- **FastAPI** : génération des scénarios et calcul des tournées.
- **React / TypeScript / Vite** : interface utilisateur.
- **Leaflet / OpenStreetMap** : visualisation cartographique des tournées.
- **Stockage local du navigateur** : historique des scénarios enregistrés.

## 6. Données et simulation

Des données simulées sont générées afin de tester les algorithmes sur différentes instances et tailles de problèmes.

Le fichier `poubelles.csv` contient notamment :

- `id` : identifiant de la poubelle.
- `x`, `y` : coordonnées.
- `contenance` : capacité maximale.
- `remplissage` : taux de remplissage.
- `quantite` : quantité réelle de déchets.
- `seuil` : seuil de sélection.
- `selection` : indique si la poubelle doit être collectée.

Le fichier `camions.csv` contient l'identifiant et la capacité de chaque camion.

Les distances sont initialement calculées à partir de la distance euclidienne entre les points. Une évolution vers les distances réelles du réseau routier est envisagée.

## 7. Vérification de faisabilité

Avant de lancer l'optimisation, des conditions nécessaires de faisabilité sont vérifiées.

**Capacité totale de la flotte :**
**Capacité individuelle :**

Ces vérifications permettent de détecter certaines instances impossibles avant l'optimisation. Elles ne garantissent cependant pas, à elles seules, la faisabilité complète de l'affectation des poubelles aux camions.

## 8. Exécution du projet

Les commandes ci-dessous concernent le programme Python en ligne de commande. Pour l'interface web, consulte le [guide de démarrage](WEB.md).

### Installation des dépendances

```bash
pip install pandas numpy
```

Pour les tests :

```bash
python -m pip install -r api/requirements.txt
python -B -m unittest discover -s tests
```

### Lancement

Depuis le répertoire racine du projet :

```bash
python main.py
```

Le programme prépare l'instance, vérifie sa faisabilité et exécute les méthodes d'optimisation disponibles.

## 9. Évaluation et comparaison des méthodes

Les différentes méthodes seront évaluées selon plusieurs critères :

- Distance totale parcourue.
- Temps d'exécution.
- Nombre de camions utilisés.
- Respect des contraintes.
- Qualité de la solution obtenue.
- Écart par rapport à la solution optimale, lorsqu'elle est connue.

Le gain relatif par rapport à la solution Clarke-Wright est calculé par :

[
Gain (%) = ((D_CW - D_methode) / D_CW) * 100
]

Pour les instances résolues par une méthode exacte, l'écart à l'optimum pourra également être utilisé afin d'évaluer la qualité des solutions approchées.

## 10. Évolutions envisagées

- Implémentation et comparaison des différentes méthodes approchées et exactes.
- Évaluation sur des instances de tailles différentes.
- Visualisation des tournées sur une carte interactive.
- Intégration des distances issues du réseau routier réel.
- Développement d'une interface permettant de simuler et de comparer les scénarios de collecte.

---

**SMART WASTE — Optimiser la collecte, réduire les distances, améliorer la gestion des déchets.**

