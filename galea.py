import sys

import requests

from rapport import enregistrer_rapport
from verifications.cookies import verifier_cookies
from verifications.entetes import verifier_entetes
from verifications.fichiers import verifier_fichiers_sensibles
from verifications.https import verifier_https
from verifications.serveur import verifier_serveur


def main():
    # On vérifie qu'une URL a bien été donnée
    if len(sys.argv) != 2:
        print("Utilisation : python galea.py https://monsite.fr")
        return

    url = sys.argv[1]
    if not url.startswith(("http://", "https://")):
        print("L'URL doit commencer par http:// ou https:// (ex : https://monsite.fr)")
        return
    print(f"Analyse de {url}\n")

    # On envoie la requête au site
    try:
        reponse = requests.get(url, timeout=10)
    except requests.RequestException as erreur:
        print(f"Impossible de joindre le site : {erreur}")
        return

    print(f"Code de réponse : {reponse.status_code}\n")

    if reponse.status_code == 404:
        print("[!] Page introuvable (404), vérifie l'URL")
        return

    # Chaque vérification renvoie son nombre de problèmes
    # reponse.url = l'adresse finale, après d'éventuelles redirections
    https = verifier_https(reponse.url)
    entetes = verifier_entetes(reponse)
    serveur = verifier_serveur(reponse)
    cookies = verifier_cookies(reponse)
    fichiers = verifier_fichiers_sensibles(reponse.url)

    # Plus le problème est grave, plus il retire de points
    score = 100 - (https * 15 + entetes * 5 + serveur * 5 + cookies * 10 + fichiers * 20)
    score = max(score, 0)
    print(f"\n=== Score de sécurité : {score}/100 ===")

    enregistrer_rapport(reponse.url, score)


if __name__ == "__main__":
    main()
