from model.instance import preparer_instance
from utils.faisabilite import verifier_faisabilite


# Préparation
instance = preparer_instance()

# Affichage des informations
print("Nombre de poubelles sélectionnées :",
      len(instance["poubelles"]))

print("Nombre de camions :",
      len(instance["camions"]))

print("Quantités a collecter :", instance["quantite_reelle"])

print("Capacités :", instance["capacites"])

print("Matrice des distances :")
print(instance["distances"])


# Test de faisabilité
faisable, message = verifier_faisabilite(instance)

print("\nRésultat du test :")
print(message)

if faisable:
    print("\nInstance prête pour l'étape d'initialisation.")
else:
    print("\nImpossible de lancer l'optimisation.")