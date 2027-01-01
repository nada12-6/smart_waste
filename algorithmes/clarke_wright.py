"""Clarke-Wright parallele pour distances symetriques et flotte heterogene."""
from math import fsum
from time import perf_counter

import numpy as np

EPS = 1e-6


def _fusionner(clients, d, q, capacites):
    """Les k plus grosses tournees doivent tenir dans les k plus gros camions."""
    routes = {i: [i] for i in clients}
    proprietaire = {i: i for i in clients}
    charges = {i: q[i] for i in clients}
    limites = sorted(capacites, reverse=True)
    economies = sorted(
        (-(d[0, i] + d[0, j] - d[i, j]), i, j)
        for pos, i in enumerate(clients) for j in clients[pos + 1:]
    )
    for oppose, i, j in economies:
        if oppose > EPS:
            break
        a, b = proprietaire[i], proprietaire[j]
        if a == b:
            continue
        gauche, droite = routes[a], routes[b]
        if i not in (gauche[0], gauche[-1]) or j not in (droite[0], droite[-1]):
            continue
        charge = charges[a] + charges[b]
        if charge > limites[0] + EPS:
            continue
        autres = [v for k, v in charges.items() if k != a and k != b]
        grandes = sorted(autres + [charge], reverse=True)
        if any(v > cap + EPS for v, cap in zip(grandes, limites)):
            continue
        if gauche[-1] != i:
            gauche.reverse()
        if droite[0] != j:
            droite.reverse()
        gauche.extend(droite)
        for client in droite:
            proprietaire[client] = a
        charges[a] = charge
        del charges[b], routes[b]
    return sorted(routes.values(), key=lambda t: -fsum(q[i] for i in t))


def _reparer(clients, q, capacites, budget):
    """Repartir les demandes indivisibles par retour arriere borne."""
    ordre = sorted(clients, key=lambda i: -q[i])
    libre = list(capacites)
    groupes = [[] for _ in libre]

    def placer(pos):
        nonlocal budget
        if pos == len(ordre):
            return True
        if budget <= 0:
            raise RuntimeError("Limite de reparation atteinte, faisabilite inconnue.")
        budget -= 1
        i = ordre[pos]
        essayes = set()
        for k in sorted(range(len(libre)), key=libre.__getitem__):
            avant = libre[k]
            if avant in essayes or q[i] > avant + EPS:
                continue
            essayes.add(avant)
            libre[k] -= q[i]
            groupes[k].append(i)
            if placer(pos + 1):
                return True
            groupes[k].pop()
            libre[k] = avant
        return False

    if not placer(0):
        raise ValueError("Aucune affectation possible aux camions.")
    return groupes


def clarke_wright(instance, *, budget_reparation=50000):
    if budget_reparation < 1:
     raise ValueError(
        "Le budget de réparation doit être positif."
    )
    """Une liste par camion dans l'ordre du CSV, depot 0 implicite, clients 1..n."""
    debut = perf_counter()
    q = np.r_[0., np.asarray(instance["quantite_reelle"], dtype=float)]
    caps = np.asarray(instance["capacites"], dtype=float)
    d = np.asarray(instance["distances"], dtype=float)
    if not caps.size or np.any(caps <= 0) or not np.isfinite(caps).all():
        raise ValueError("Capacites invalides.")
    if np.any(q < 0) or not np.isfinite(q).all():
        raise ValueError("Demandes invalides.")
    if d.shape != (len(q), len(q)) or not np.isfinite(d).all() or np.any(d < 0):
        raise ValueError("Matrice de distances invalide.")
    if not np.allclose(d, d.T, atol=EPS, rtol=0) or np.any(np.abs(d.diagonal()) > EPS):
        raise ValueError("Distances symetriques a diagonale nulle requises.")
    if fsum(q) > fsum(caps) + EPS or max(q) > max(caps) + EPS:
        raise ValueError("Capacites insuffisantes.")

    clients = list(range(1, len(q)))
    groupes = _fusionner(clients, d, q, caps)
    routes = [[] for _ in caps]
    camions = sorted(range(len(caps)), key=lambda k: -caps[k])
    reparation = len(groupes) > len(caps) or any(
        fsum(q[i] for i in t) > caps[k] + EPS for t, k in zip(groupes, camions)
    )
    if reparation:
        groupes = _reparer(clients, q, caps, budget_reparation)
        for k, groupe in enumerate(groupes):
            # Une fois le camion fixe, reconstruire sa tournee par economies.
            for segment in _fusionner(groupe, d, q, [caps[k]]):
                routes[k].extend(segment)
    else:
        for k, t in zip(camions, groupes):
            routes[k] = t

    charges = [fsum(q[i] for i in t) for t in routes]
    if sorted(i for t in routes for i in t) != clients or any(
        v > cap + EPS for v, cap in zip(charges, caps)
    ):
        raise RuntimeError("Solution Clarke-Wright invalide.")
    distance = fsum(d[i, j] for t in routes for i, j in zip([0] + t, t + [0]))
    return dict(method="Clarke-Wright", routes=routes, charges=charges,
                distance=distance, vehicles_used=sum(bool(t) for t in routes),
                reparation=reparation, execution_time=perf_counter() - debut)
    if not np.isfinite(distance):
     raise RuntimeError(
        "Distance totale invalide."
    )
