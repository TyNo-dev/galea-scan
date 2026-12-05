import os
import sys
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests

# Lignes du rapport Markdown, remplies au fur et à mesure du scan
RAPPORT = []

# En-têtes de sécurité à vérifier, avec leur rôle
ENTETES_SECURITE = {
    "Strict-Transport-Security": "force l'utilisation du HTTPS",
    "Content-Security-Policy": "limite les scripts autorisés (protège contre les XSS)",
    "X-Frame-Options": "empêche d'afficher le site dans une iframe (clickjacking)",
    "X-Content-Type-Options": "empêche le navigateur de deviner le type des fichiers",
}

# Fichiers qui ne devraient jamais être accessibles depuis Internet
FICHIERS_SENSIBLES = [
    # Configuration
    ".env",
    ".env.local",
    ".env.production",
    ".env.backup",
    "config.yml",
    "config.yaml",
    "settings.py",
    "web.config",
    ".htaccess",

    # Copies de sauvegarde de fichiers PHP (affichées en texte brut)
    "config.php.bak",
    "config.php.old",
    "config.php~",
    "wp-config.php.bak",
    "db.php.bak",

    # Git / développement
    ".git/HEAD",
    ".git/config",
    ".svn/entries",
    ".DS_Store",

    # Informations serveur
    "phpinfo.php",
    "info.php",
    "test.php",
    "server-status",
    "server-info",

    # Administration de base de données
    "phpmyadmin/",
    "adminer.php",

    # Sauvegardes et archives
    "backup.zip",
    "backup.tar",
    "backup.tar.gz",
    "backup.sql",
    "database.sql",
    "dump.sql",
    "site-backup.zip",
    "www.zip",
    "archive.zip",
    "old.zip",
    "old.tar.gz",

    # Logs
    "error.log",
    "debug.log",
    "access.log",
    "application.log",

    # Bases de données
    "database.yml",
    "database.json",

    # Clés et certificats
    "id_rsa",
    "id_ed25519",
    "private.key",
    "server.key",
    "server.pem",

    # Dépendances et déploiement (révèlent les versions utilisées)
    "composer.json",
    "composer.lock",
    "package.json",
    "docker-compose.yml",
    "TODO.txt",
]


def afficher(texte):
    """Affiche une ligne dans le terminal et l'ajoute au rapport."""
    print(texte)
    ligne = texte.replace("[OK]", "- ✅").replace("[!]", "- ⚠️")
    RAPPORT.append(ligne)


def titre(texte):
    """Affiche un titre de section dans le terminal et dans le rapport."""
    print(f"\n--- {texte} ---")
    RAPPORT.append(f"\n## {texte}\n")


def enregistrer_rapport(url, score):
    """Écrit le rapport dans le dossier rapports/."""
    os.makedirs("rapports", exist_ok=True)
    site = urlparse(url).netloc.replace(":", "_")
    date = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = os.path.join("rapports", f"rapport_{site}_{date}.md")

    entete = [
        "# Rapport de sécurité Galea\n",
        f"- **Site analysé** : {url}",
        f"- **Date** : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"- **Score** : **{score}/100**",
    ]

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(entete + RAPPORT) + "\n")

    print(f"\nRapport enregistré : {chemin}")


def verifier_https(url):
    titre("HTTPS")
    if url.startswith("https://"):
        afficher("[OK] Le site utilise HTTPS")
        return 0
    else:
        afficher("[!] Le site n'utilise pas HTTPS")
        return 1


def verifier_entetes(reponse):
    titre("En-têtes de sécurité")
    problemes = 0
    for entete, role in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            afficher(f"[OK] {entete}")
        else:
            afficher(f"[!] {entete} manquant : {role}")
            problemes += 1
    return problemes


def verifier_serveur(reponse):
    titre("Informations serveur")
    problemes = 0
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                afficher(f"[!] {entete} affiche une version : {valeur}")
                problemes += 1
            else:
                afficher(f"[OK] {entete} : {valeur} (pas de version)")
        else:
            afficher(f"[OK] {entete} absent")
    return problemes


def verifier_cookies(reponse):
    titre("Cookies")
    problemes = 0
    trouve = False
    # On regarde aussi les réponses intermédiaires (redirections)
    toutes_les_reponses = reponse.history + [reponse]
    for r in toutes_les_reponses:
        for cookie in r.cookies:
            trouve = True
            if not cookie.secure:
                afficher(f"[!] {cookie.name} : attribut Secure manquant (envoyé aussi en HTTP)")
                problemes += 1
            else:
                afficher(f"[OK] {cookie.name} : Secure présent")
            if not cookie.has_nonstandard_attr("HttpOnly"):
                afficher(f"[!] {cookie.name} : attribut HttpOnly manquant (lisible par JavaScript)")
                problemes += 1
            else:
                afficher(f"[OK] {cookie.name} : HttpOnly présent")
    if not trouve:
        afficher("[OK] Aucun cookie envoyé")
    return problemes


def verifier_fichiers_sensibles(url):
    titre("Fichiers sensibles")
    trouves = 0
    for fichier in FICHIERS_SENSIBLES:
        adresse = urljoin(url, fichier)
        try:
            r = requests.get(adresse, timeout=5, allow_redirects=False)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            afficher(f"[!] Fichier accessible : {adresse}")
            trouves += 1
    if trouves == 0:
        afficher("[OK] Aucun fichier sensible accessible")
    return trouves


def main():
    # On vérifie qu'une URL a bien été donnée
    if len(sys.argv) != 2:
        print("Utilisation : python galea.py https://monsite.fr")
        return

    url = sys.argv[1]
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