import math
from time import perf_counter

EPS = 0.000001


#Fonctions de base : distance, charge, validation

def distance_tournee(distances, tournee):
    #Distance de 0 -> tournee -> 0
    if len(tournee) == 0:
        return 0.0
    total = distances[0][tournee[0]]
    for i in range(len(tournee) - 1):
        total = total + distances[tournee[i]][tournee[i + 1]]
    total = total + distances[tournee[-1]][0]
    return total


def distance_totale(distances, solution):
    total = 0.0
    for tournee in solution:
        total = total + distance_tournee(distances, tournee)
    return total


def charge_tournee(demandes, tournee):
    total = 0.0
    for client in tournee:
        total = total + demandes[client]
    return total


def copier_solution(solution):
    copie = []
    for tournee in solution:
        copie.append(list(tournee))
    return copie


def solution_valide(distances, demandes, capacites, solution):
    #Retourne True si : bon nombre de camions, chaque poubelle une seule fois, apacite respectee
    n = len(demandes) - 1
    if len(solution) != len(capacites):
        return False
    vus = []
    for tournee in solution:
        for client in tournee:
            vus.append(client)
    if sorted(vus) != list(range(1, n + 1)):
        return False
    for k in range(len(solution)):
        if charge_tournee(demandes, solution[k]) > capacites[k] + EPS:
            return False
    return True



#Solution initiale (si on ne passe pas celle de Clarke-Wright)

def solution_initiale_gloutonne(distances, demandes, capacites):
    #Insere les poubelles, de la plus lourde a la plus legere, a la position qui allonge le moins la distance, dans un camion qui a encore de la place
    m = len(capacites)
    n = len(demandes) - 1
    solution = []
    for k in range(m):
        solution.append([])

    clients = list(range(1, n + 1))
    clients.sort(key=lambda c: -demandes[c])

    for client in clients:
        meilleur_cout = None
        meilleur_k = -1
        meilleure_pos = -1
        for k in range(m):
            if charge_tournee(demandes, solution[k]) + demandes[client] > capacites[k] + EPS:
                continue
            ancienne = distance_tournee(distances, solution[k])
            for pos in range(len(solution[k]) + 1):
                essai = solution[k][:pos] + [client] + solution[k][pos:]
                surcout = distance_tournee(distances, essai) - ancienne
                if meilleur_cout is None or surcout < meilleur_cout:
                    meilleur_cout = surcout
                    meilleur_k = k
                    meilleure_pos = pos
        if meilleur_k == -1:
            raise ValueError("Impossible de placer la poubelle " + str(client)
                             + " : capacites insuffisantes.")
        solution[meilleur_k].insert(meilleure_pos, client)
    return solution



# Voisinage : on construit la liste de tous les mouvements possibles
# Un mouvement est un tuple (changements, clients_deplaces)


def mouvements_2opt(solution):
    #Inverse un segment a l'interieur d'une tournee
    mouvements = []
    for k in range(len(solution)):
        t = solution[k]
        for a in range(len(t) - 1):
            for b in range(a + 1, len(t)):
                segment = t[a:b + 1]
                segment.reverse()
                nouvelle = t[:a] + segment + t[b + 1:]
                mouvements.append(([(k, nouvelle)], [t[a], t[b]]))
    return mouvements


def mouvements_relocate(demandes, capacites, solution):
    #Deplace une poubelle vers une autre position meme camion / autre camion
    mouvements = []
    charges = []
    for t in solution:
        charges.append(charge_tournee(demandes, t))

    for k1 in range(len(solution)):
        for a in range(len(solution[k1])):
            client = solution[k1][a]
            reste = solution[k1][:a] + solution[k1][a + 1:]

            for k2 in range(len(solution)):
                if k1 == k2:
                    # meme camion : on la remet a une autre place
                    for pos in range(len(reste) + 1):
                        if pos == a:
                            continue
                        nouvelle = reste[:pos] + [client] + reste[pos:]
                        mouvements.append(([(k1, nouvelle)], [client]))
                else:
                    if charges[k2] + demandes[client] > capacites[k2] + EPS:
                        continue
                    autre = solution[k2]
                    for pos in range(len(autre) + 1):
                        nouvelle2 = autre[:pos] + [client] + autre[pos:]
                        mouvements.append(([(k1, reste), (k2, nouvelle2)], [client]))
    return mouvements


def mouvements_swap(demandes, capacites, solution):
    #Echange deux poubelles meme/differents camions
    mouvements = []
    charges = []
    for t in solution:
        charges.append(charge_tournee(demandes, t))

    for k1 in range(len(solution)):
        for a in range(len(solution[k1])):
            for k2 in range(k1, len(solution)):
                debut_b = 0
                if k1 == k2:
                    debut_b = a + 1
                for b in range(debut_b, len(solution[k2])):
                    x = solution[k1][a]
                    y = solution[k2][b]
                    if k1 == k2:
                        nouvelle = list(solution[k1])
                        nouvelle[a] = y
                        nouvelle[b] = x
                        mouvements.append(([(k1, nouvelle)], [x, y]))
                    else:
                        nouvelle_charge1 = charges[k1] - demandes[x] + demandes[y]
                        nouvelle_charge2 = charges[k2] - demandes[y] + demandes[x]
                        if nouvelle_charge1 > capacites[k1] + EPS:
                            continue
                        if nouvelle_charge2 > capacites[k2] + EPS:
                            continue
                        t1 = list(solution[k1])
                        t2 = list(solution[k2])
                        t1[a] = y
                        t2[b] = x
                        mouvements.append(([(k1, t1), (k2, t2)], [x, y]))
    return mouvements


def tous_les_mouvements(demandes, capacites, solution):
    liste = mouvements_2opt(solution)
    liste = liste + mouvements_relocate(demandes, capacites, solution)
    liste = liste + mouvements_swap(demandes, capacites, solution)
    return liste


def variation_distance(distances, solution, changements):
    #Nouvelle distance - ancienne distance si negatif donc amelioration
    delta = 0.0
    for (k, nouvelle) in changements:
        delta = delta + distance_tournee(distances, nouvelle)
        delta = delta - distance_tournee(distances, solution[k])
    return delta


def appliquer_mouvement(solution, changements):
    nouvelle_solution = copier_solution(solution)
    for (k, nouvelle) in changements:
        nouvelle_solution[k] = list(nouvelle)
    return nouvelle_solution



#Recherche Tabou


def recherche_tabou(distances, demandes, capacites, solution_depart=None,
                    nb_iterations=500, duree_tabou=7, max_sans_amelioration=100):

    if solution_depart is None:
        solution_depart = solution_initiale_gloutonne(distances, demandes, capacites)

    courante = copier_solution(solution_depart)
    meilleure = copier_solution(solution_depart)
    dist_courante = distance_totale(distances, courante)
    dist_meilleure = dist_courante

    tabou = {}            # poubelle -> iteration jusqu'a laquelle elle est tabou
    sans_amelioration = 0

    for iteration in range(1, nb_iterations + 1):
        if sans_amelioration >= max_sans_amelioration:
            break

        mouvements = tous_les_mouvements(demandes, capacites, courante)

        meilleur_mouvement = None
        meilleur_delta = None
        for (changements, clients) in mouvements:
            delta = variation_distance(distances, courante, changements)

            est_tabou = False
            for c in clients:
                if c in tabou and tabou[c] >= iteration:
                    est_tabou = True

            aspiration = dist_courante + delta < dist_meilleure - EPS
            if est_tabou and not aspiration:
                continue

            if meilleur_delta is None or delta < meilleur_delta:
                meilleur_delta = delta
                meilleur_mouvement = (changements, clients)

        if meilleur_mouvement is None:
            break   # tous les voisins sont tabous ou il n'y en a aucun

        changements, clients = meilleur_mouvement
        courante = appliquer_mouvement(courante, changements)
        dist_courante = dist_courante + meilleur_delta

        for c in clients:
            tabou[c] = iteration + duree_tabou

        if dist_courante < dist_meilleure - EPS:
            meilleure = copier_solution(courante)
            dist_meilleure = dist_courante
            sans_amelioration = 0
        else:
            sans_amelioration = sans_amelioration + 1

    if not solution_valide(
    distances,
    demandes,
    capacites,
    meilleure
 ):
     raise RuntimeError(
        "La solution finale de Tabou est invalide."
    )

    dist_meilleure = distance_totale(
    distances,
    meilleure
 )

    return meilleure, dist_meilleure



def resoudre_tabou(instance, solution_depart=None):

    debut = perf_counter()

    if solution_depart is None:
        from algorithmes.clarke_wright import clarke_wright

        solution_depart = clarke_wright(instance)["routes"]

    routes, distance = recherche_tabou(
        distances=instance["distances"],
        demandes=instance["demandes"],
        capacites=instance["capacites"],
        solution_depart=solution_depart
    )

    charges = [
        charge_tournee(instance["demandes"], t)
        for t in routes
    ]

    return {
        "method": "Tabou",
        "routes": routes,
        "charges": charges,
        "distance": distance,
        "vehicles_used": sum(bool(t) for t in routes),
        "execution_time": perf_counter() - debut,
        "valid": True,
        "optimal": None,
        "status": "Feasible"
    }
