from algorithmes.exact.common import LimiteResolutionExacte
from algorithmes.exact.branch_bound import resoudre_branch_and_bound
from algorithmes.exact.plne import resoudre_plne
from model.instance import preparer_instance
from utils.faisabilite import verifier_faisabilite

instance = preparer_instance()

print("Nombre de poubelles sélectionnées :",
      len(instance["poubelles"]))
print("Nombre de camions :",
      len(instance["camions"]))
print("Quantités a collecter :", instance["quantite_reelle"])
print("Capacités :", instance["capacites"])
print("Matrice des distances :")
print(instance["distances"])

faisable, message = verifier_faisabilite(instance)
print("\nRésultat du test :")
print(message)

if faisable:
    for solveur in (resoudre_branch_and_bound, resoudre_plne):
        try:
            solution = solveur(instance)
        except LimiteResolutionExacte as error:
            print(f"\n{solveur.__name__} : {error}")
            continue
        except (ValueError, RuntimeError) as error:
            print(f"\n{solveur.__name__} : échec — {error}")
            continue

        print(f"\n{solveur.__name__}")
        print("Statut :", solution["status"])
        print("Distance :", solution["distance"])
        print("Tournées :", solution["routes"])
else:
    print("\nImpossible de lancer l'optimisation.")
