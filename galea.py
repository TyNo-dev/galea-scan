import sys
import requests
from urllib.parse import urljoin

# En-têtes de sécurité à vérifier, avec leur rôle
ENTETES_SECURITE = {
    "Strict-Transport-Security": "force l'utilisation du HTTPS",
    "Content-Security-Policy": "limite les scripts autorisés (protège contre les XSS)",
    "X-Frame-Options": "empêche d'afficher le site dans une iframe (clickjacking)",
    "X-Content-Type-Options": "empêche le navigateur de deviner le type des fichiers",
}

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

def verifier_https(url):
    print("--- HTTPS ---")
    if url.startswith("https://"):
        print("[OK] Le site utilise HTTPS")
    else:
        print("[!] Le site n'utilise pas HTTPS")


def verifier_entetes(reponse):
    print("\n--- En-têtes de sécurité ---")
    for entete, role in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            print(f"[OK] {entete}")
        else:
            print(f"[!] {entete} manquant : {role}")

def verifier_serveur(reponse):
    print("\n--- Informations serveur ---")
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                print(f"[!] {entete} affiche une version : {valeur}")
            else:
                print(f"[OK] {entete} : {valeur} (pas de version)")
        else:
            print(f"[OK] {entete} absent")


def verifier_cookies(reponse):
    print("\n--- Cookies ---")
    if not reponse.cookies:
        print("[OK] Aucun cookie envoyé")
        return
    for cookie in reponse.cookies:
        if not cookie.secure:
            print(f"[!] {cookie.name} : attribut Secure manquant (envoyé aussi en HTTP)")
        else:
            print(f"[OK] {cookie.name} : Secure présent")
        if not cookie.has_nonstandard_attr("HttpOnly"):
            print(f"[!] {cookie.name} : attribut HttpOnly manquant (lisible par JavaScript)")
        else:
            print(f"[OK] {cookie.name} : HttpOnly présent")


def verifier_fichiers_sensibles(url):
    print("\n--- Fichiers sensibles ---")
    trouves = 0
    for fichier in FICHIERS_SENSIBLES:
        adresse = urljoin(url, fichier)
        try:
            r = requests.get(adresse, timeout=5, allow_redirects=False)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            print(f"[!] Fichier accessible : {adresse}")
            trouves += 1
    if trouves == 0:
        print("[OK] Aucun fichier sensible accessible")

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

    # reponse.url = l'adresse finale, après d'éventuelles redirections
    verifier_https(reponse.url)
    verifier_entetes(reponse)
    verifier_serveur(reponse)
    verifier_cookies(reponse)
    verifier_fichiers_sensibles(reponse.url)


if __name__ == "__main__":
    main()