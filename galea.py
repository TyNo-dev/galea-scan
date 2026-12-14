import argparse

import requests

from ia import analyser_avec_api, ecrire_prompt
from rapport import RESULTATS, calculer_score, definir_analyse_ia, enregistrer_rapport, info
from verifications.certificat import verifier_certificat
from verifications.cookies import verifier_cookies
from verifications.entetes import verifier_entetes
from verifications.exploration import verifier_exploration
from verifications.fichiers import verifier_fichiers_sensibles
from verifications.https import verifier_https
from verifications.listing import verifier_listing
from verifications.methodes import verifier_methodes
from verifications.pages_cachees import verifier_pages_cachees
from verifications.redirection import verifier_redirection
from verifications.robots import verifier_robots
from verifications.serveur import verifier_serveur
from verifications.sqli import verifier_sqli
from verifications.xss import verifier_xss


def terminer(url, ia=False, prompt_ia=False):
    """Calcule le score, lance l'IA si demandée, affiche le score et enregistre le rapport."""
    score = calculer_score()
    print(f"\n=== Score de sécurité : {score}/100 ===")

    # Option --ia : on demande l'analyse à l'API et on l'ajoute au rapport (si elle aboutit)
    if ia:
        analyse = analyser_avec_api(url, score, RESULTATS)
        if analyse:
            definir_analyse_ia(analyse)

    # Option --prompt-ia : on écrit un fichier à coller dans une IA, sans clé
    if prompt_ia:
        chemin = ecrire_prompt(url, score, RESULTATS)
        print(f"Prompt pour l'IA écrit dans : {chemin} (copie-le dans l'IA de ton choix)")

    enregistrer_rapport(url, score)


def lire_arguments():
    """Lit les arguments de la ligne de commande (python galea.py -h pour l'aide)."""
    parser = argparse.ArgumentParser(description="Galea : scanner de sécurité web")
    parser.add_argument("url", help="adresse du site à analyser (http:// ou https://)")
    parser.add_argument("--actif", action="store_true",
                        help="lance aussi les tests actifs (XSS, injection SQL) : uniquement sur un site autorisé")
    parser.add_argument("--ia", action="store_true",
                        help="ajoute une analyse des résultats par l'IA Claude (clé ANTHROPIC_API_KEY dans un fichier .env)")
    parser.add_argument("--prompt-ia", action="store_true",
                        help="écrit un fichier prompt_ia.txt à copier dans une IA (ne nécessite aucune clé)")
    return parser.parse_args()


def demander_autorisation():
    """Avertit avant les tests actifs et demande de confirmer l'autorisation. Renvoie True si confirmé."""
    print("=" * 70)
    print("ATTENTION : les tests actifs envoient des données de test au site")
    print("(marqueurs XSS et apostrophes pour l'injection SQL).")
    print("Tester un site sans autorisation est illégal (article 323-1 du Code pénal).")
    print("=" * 70)
    try:
        reponse = input("Es-tu propriétaire du site ou as-tu une autorisation écrite ? (oui/non) : ")
    except EOFError:
        return False    # pas de clavier (ex : script automatique) : on considère que c'est non
    return reponse.strip().lower() == "oui"


def main():
    arguments = lire_arguments()
    url = arguments.url
    if not url.startswith(("http://", "https://")):
        print("L'URL doit commencer par http:// ou https:// (ex : https://monsite.fr)")
        return

    # La confirmation est demandée avant de commencer, pour ne pas interrompre le scan en cours de route
    tests_actifs = False
    if arguments.actif:
        tests_actifs = demander_autorisation()
        if not tests_actifs:
            print("Tests actifs annulés : seul le scan passif sera lancé.")

    print(f"\nAnalyse de {url}\n")

    # On envoie la requête au site
    try:
        reponse = requests.get(url, timeout=10)
    except requests.exceptions.SSLError:
        # Certificat invalide : requests refuse de continuer, comme un navigateur.
        # On enregistre quand même le problème du certificat dans le rapport.
        print("[!] Le certificat SSL du site est invalide : les autres vérifications sont impossibles")
        verifier_certificat(url)
        info("Scan incomplet : seul le certificat a été vérifié, le score n'est pas représentatif")
        terminer(url, arguments.ia, arguments.prompt_ia)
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
    verifier_pages_cachees(url_finale)
    verifier_exploration(url_finale)
    verifier_robots(url_finale)

    # Tests actifs, seulement avec --actif et après confirmation
    if tests_actifs:
        verifier_xss(reponse)
        verifier_sqli(reponse)

    terminer(url_finale, arguments.ia, arguments.prompt_ia)


if __name__ == "__main__":
    main()
