"""Recherche à voisinage variable pour le CVRP. Dépôt 0 implicite."""
from math import fsum
from random import Random

EPS = 1e-9


def deux_opt(routes, charges, demandes, capacites):
    """Inverser un segment dans une tournée."""
    for k, route in enumerate(routes):
        for i in range(len(route)):
            for j in range(i + 2, len(route) + 1):
                yield {k: route[:i] + route[i:j][::-1] + route[j:]}


def relocate(routes, charges, demandes, capacites):
    """Réinsérer un bac dans le même camion ou dans un autre."""
    for k, route in enumerate(routes):
        for i, bac in enumerate(route):
            reste = route[:i] + route[i+1:]
            for h, cible in enumerate(routes):
                if h != k and charges[h] + demandes[bac] > capacites[h] + EPS:
                    continue
                base = reste if h == k else cible
                for j in range(len(base) + 1):
                    if h == k and i == j:
                        continue
                    changement = {k: reste}
                    changement[h] = base[:j] + [bac] + base[j:]
                    yield changement


def swap(routes, charges, demandes, capacites):
    """Échanger deux bacs en vérifiant les deux charges."""
    for k, route in enumerate(routes):
        for i, a in enumerate(route):
            for h in range(k, len(routes)):
                for j in range(i + 1 if k == h else 0, len(routes[h])):
                    b = routes[h][j]
                    if k != h:
                        delta = demandes[b] - demandes[a]
                        if (charges[k] + delta > capacites[k] + EPS or
                                charges[h] - delta > capacites[h] + EPS):
                            continue
                    changement = {k: route.copy(), h: routes[h].copy()}
                    changement[k][i], changement[h][j] = b, a
                    yield changement


VOISINAGES = (deux_opt, relocate, swap)


def rvv(instance, routes_initiales=None, *, iterations=30, graine=42,
        budget=100_000):
    """Retourner une liste par camion. Le budget limite les voisins examinés."""
    if iterations < 0 or budget < 0:
        raise ValueError("Les limites doivent être positives ou nulles.")
    if routes_initiales is None:
        from algorithmes.clarke_wright import clarke_wright
        routes_initiales = clarke_wright(instance)["routes"]
    rng = Random(graine)
    d = instance["distances"].tolist()
    q = [0., *instance["quantite_reelle"]]
    caps = instance["capacites"]
    meilleure = [list(r) for r in routes_initiales]

    def charge(r):
        return fsum(q[i] for i in r)

    def cout(r):
        return fsum(d[i][j] for i, j in zip([0] + r, r + [0]))

    if (len(meilleure) != len(caps) or
            sorted(i for r in meilleure for i in r) != list(range(1, len(q))) or
            any(charge(r) > c + EPS for r, c in zip(meilleure, caps))):
        raise ValueError("Solution initiale invalide.")

    minimum = fsum(map(cout, meilleure))
    k = 0
    for _ in range(iterations):
        if budget == 0 or minimum == 0:
            break
        # Les mouvements créent de nouvelles listes pour les seules routes modifiées.
        courante = meilleure.copy()
        charges = list(map(charge, courante))
        # Perturbation aléatoire réalisable, même si la distance augmente.
        choix = None
        for n, mouvement in enumerate(VOISINAGES[k](courante, charges, q, caps), 1):
            if rng.randrange(n) == 0:
                choix = mouvement
            budget -= 1
            if not budget:
                break
        for camion, route in (choix or {}).items():
            courante[camion] = route
            charges[camion] = charge(route)

        # Descente à voisinages variables, première amélioration stricte.
        couts = list(map(cout, courante))
        v = 0
        while v < len(VOISINAGES) and budget:
            for mouvement in VOISINAGES[v](courante, charges, q, caps):
                budget -= 1
                nouveaux = {i: cout(r) for i, r in mouvement.items()}
                if fsum(nouveaux[i] - couts[i] for i in mouvement) < -EPS:
                    for i, r in mouvement.items():
                        courante[i], charges[i], couts[i] = r, charge(r), nouveaux[i]
                    v = 0
                    break
                if not budget:
                    break
            else:
                v += 1

        distance = fsum(couts)
        if distance < minimum - EPS:
            meilleure, minimum = courante, distance
            k = 0
        else:
            k = (k + 1) % len(VOISINAGES)
    return meilleure
