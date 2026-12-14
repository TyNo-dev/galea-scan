import sys

import requests

from rapport import calculer_score, enregistrer_rapport, info
from verifications.certificat import verifier_certificat
from verifications.cookies import verifier_cookies
from verifications.entetes import verifier_entetes
from verifications.fichiers import verifier_fichiers_sensibles
from verifications.https import verifier_https
from verifications.listing import verifier_listing
from verifications.methodes import verifier_methodes
from verifications.redirection import verifier_redirection
from verifications.robots import verifier_robots
from verifications.serveur import verifier_serveur


def terminer(url):
    """Calcule le score, l'affiche et enregistre le rapport."""
    score = calculer_score()
    print(f"\n=== Score de sécurité : {score}/100 ===")
    enregistrer_rapport(url, score)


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
    except requests.exceptions.SSLError:
        # Certificat invalide : requests refuse de continuer, comme un navigateur.
        # On enregistre quand même le problème du certificat dans le rapport.
        print("[!] Le certificat SSL du site est invalide : les autres vérifications sont impossibles")
        verifier_certificat(url)
        info("Scan incomplet : seul le certificat a été vérifié, le score n'est pas représentatif")
        terminer(url)
        return
    except requests.RequestException as erreur:
        print(f"Impossible de joindre le site : {erreur}")
        return

    print(f"Code de réponse : {reponse.status_code}\n")

    if reponse.status_code == 404:
        print("[!] Page introuvable (404), vérifie l'URL")
        return

    # Chaque vérification enregistre ses résultats dans RESULTATS (voir rapport.py)
    # reponse.url = l'adresse finale, après d'éventuelles redirections
    url_finale = reponse.url
    verifier_https(url_finale)
    if url_finale.startswith("https://"):
        verifier_redirection(url_finale)
        verifier_certificat(url_finale)
    verifier_entetes(reponse)
    verifier_serveur(reponse)
    verifier_cookies(reponse)
    verifier_methodes(url_finale)
    verifier_listing(url_finale)
    verifier_fichiers_sensibles(url_finale)
    verifier_robots(url_finale)

    terminer(url_finale)


if __name__ == "__main__":
    main()
