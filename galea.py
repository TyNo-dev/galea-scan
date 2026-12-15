import argparse
import sys
from urllib.parse import urlparse

import requests

# Galea affiche des flèches (→) et des emojis. Sur une console Windows classique (encodage cp1252),
# ces caractères feraient planter l'affichage : on force donc la sortie en UTF-8 si c'est possible.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from ia import analyser_avec_api, ecrire_prompt
from rapport import (RESULTATS, calculer_score, definir_analyse_ia, enregistrer_html,
                     enregistrer_rapport, info)
from verifications import http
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


def terminer(url, ia=False, sans_ia=False, html=False):
    """Calcule le score, gère l'IA, affiche le score et enregistre le(s) rapport(s).
    Par défaut (ni --ia ni --sans-ia), on écrit un prompt à coller dans une IA."""
    score = calculer_score()
    print(f"\n=== Score de sécurité : {score}/100 ===")

    if ia:
        # --ia : on demande l'analyse à l'API et on l'ajoute au rapport (si elle aboutit)
        analyse = analyser_avec_api(url, score, RESULTATS)
        if analyse:
            definir_analyse_ia(analyse)
    elif not sans_ia:
        # Comportement par défaut : on écrit un prompt à coller dans l'IA de son choix (sans clé)
        chemin = ecrire_prompt(url, score, RESULTATS)
        print(f"Prompt pour l'IA écrit dans : {chemin} (copie-le dans l'IA de ton choix)")

    enregistrer_rapport(url, score)
    if html:
        enregistrer_html(url, score)


def lire_arguments():
    """Lit les arguments de la ligne de commande (python galea.py -h pour l'aide)."""
    parser = argparse.ArgumentParser(description="Galea : scanner de sécurité web")
    parser.add_argument("url", help="adresse du site à analyser (http:// ou https://)")
    parser.add_argument("--actif", action="store_true",
                        help="lance aussi les tests actifs (XSS, injection SQL) sans soumettre les formulaires POST : "
                             "uniquement sur un site autorisé")
    parser.add_argument("--actif-complet", action="store_true",
                        help="comme --actif, mais soumet aussi les formulaires POST (peut créer des données : "
                             "réservé à tes propres sites)")
    parser.add_argument("--ia", action="store_true",
                        help="analyse les résultats avec l'API Claude (clé ANTHROPIC_API_KEY dans un fichier .env)")
    parser.add_argument("--sans-ia", action="store_true",
                        help="n'écrit aucun fichier pour l'IA (par défaut, un prompt_ia.txt à coller dans une IA est créé)")
    parser.add_argument("--html", action="store_true",
                        help="enregistre aussi le rapport au format HTML (en plus du Markdown)")
    parser.add_argument("--scope", metavar="FICHIER",
                        help="fichier texte listant les domaines autorisés (un par ligne) ; "
                             "sans cette option, seul le domaine du site analysé est autorisé")
    parser.add_argument("--delai", type=float, default=0.5, metavar="SECONDES",
                        help="délai entre deux requêtes, pour ne pas surcharger le serveur (0.5 par défaut)")
    return parser.parse_args()


def lire_scope(chemin, url):
    """Renvoie la liste des domaines autorisés pour le scan.
    Sans fichier --scope, on autorise uniquement le domaine du site analysé :
    le scan ne partira donc jamais vers un autre site tout seul."""
    if not chemin:
        return [urlparse(url).hostname]
    try:
        with open(chemin, encoding="utf-8") as f:
            lignes = f.readlines()
    except OSError:
        # Fichier introuvable ou illisible : on le signale clairement, sans trace d'erreur Python
        print(f"Fichier de périmètre introuvable : {chemin}")
        return None
    domaines = []
    for ligne in lignes:
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#"):     # on ignore les lignes vides et les commentaires
            domaines.append(ligne)
    if not domaines:
        print(f"Le fichier de périmètre {chemin} ne contient aucun domaine.")
        return None
    return domaines


def demander_autorisation(inclure_post):
    """Avertit avant les tests actifs et demande de confirmer l'autorisation. Renvoie True si confirmé."""
    print("=" * 70)
    print("ATTENTION : les tests actifs envoient des données de test au site")
    print("(marqueurs XSS et apostrophes pour l'injection SQL).")
    if inclure_post:
        print("Mode complet : les formulaires POST seront soumis, ce qui PEUT CRÉER des données")
        print("sur le site (commentaire, inscription, e-mail envoyé...).")
    else:
        print("Les formulaires POST ne sont PAS soumis (utilise --actif-complet pour les inclure).")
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

    # Périmètre et délai : toutes les requêtes passent ensuite par verifications/http.py
    scope = lire_scope(arguments.scope, url)
    if scope is None:
        return      # fichier --scope demandé mais introuvable : message déjà affiché, on s'arrête
    http.configurer(scope=scope, delai=arguments.delai)
    if not http.autorisee(url):
        print("L'URL analysée n'est pas dans le périmètre autorisé (--scope).")
        return

    # --actif-complet implique les tests actifs, en incluant les formulaires POST
    inclure_post = arguments.actif_complet
    demande_actif = arguments.actif or arguments.actif_complet

    # La confirmation est demandée avant de commencer, pour ne pas interrompre le scan en cours de route
    tests_actifs = False
    if demande_actif:
        tests_actifs = demander_autorisation(inclure_post)
        if not tests_actifs:
            print("Tests actifs annulés : seul le scan passif sera lancé.")

    print(f"\nAnalyse de {url}\n")

    # On envoie la requête au site (via http.py : périmètre, délai, User-Agent)
    try:
        reponse = http.get(url)
    except requests.exceptions.SSLError:
        # Certificat invalide : requests refuse de continuer, comme un navigateur.
        # On enregistre quand même le problème du certificat dans le rapport.
        print("[!] Le certificat SSL du site est invalide : les autres vérifications sont impossibles")
        verifier_certificat(url)
        info("Scan incomplet : seul le certificat a été vérifié, le score n'est pas représentatif")
        terminer(url, arguments.ia, arguments.sans_ia, arguments.html)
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

    # Tests actifs, seulement avec --actif / --actif-complet et après confirmation.
    # Volontairement limités à la page d'entrée (ses paramètres d'URL et ses formulaires) :
    # on ne rejoue pas les tests sur toutes les pages trouvées par le crawler, pour ne pas
    # envoyer un grand nombre de requêtes au site. Pour tester une autre page, relance Galea sur son URL.
    if tests_actifs:
        verifier_xss(reponse, inclure_post)
        verifier_sqli(reponse, inclure_post)

    terminer(url_finale, arguments.ia, arguments.sans_ia, arguments.html)


if __name__ == "__main__":
    main()
