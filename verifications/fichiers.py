from urllib.parse import urljoin

import requests

from rapport import afficher, titre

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


def verifier_fichiers_sensibles(url):
    titre("Fichiers sensibles")

    # 1. On teste une page qui ne peut pas exister
    modele = None
    try:
        fausse = requests.get(urljoin(url, "galea-test-123456.html"), timeout=5, allow_redirects=False)
        if fausse.status_code == 200:                                   # le site répond 200 ?
            modele = fausse.text                                        # on garde son contenu
            print("[i] Le site répond 200 aux pages inexistantes, comparaison activée")
    except requests.RequestException:
        pass

    # 2. On teste les fichiers
    trouves = 0
    for fichier in FICHIERS_SENSIBLES:
        adresse = urljoin(url, fichier)
        try:
            r = requests.get(adresse, timeout=5, allow_redirects=False)
        except requests.RequestException:
            continue
        if r.status_code != 200:
            continue                                                            # pas trouvé, on passe au suivant
        if modele is not None and abs(len(r.text) - len(modele)) < 50:          # ressemble à la fausse page ?
            continue                                                            # faux positif, on ignore
        afficher(f"[!] Fichier accessible : {adresse}")
        trouves += 1

    if trouves == 0:
        afficher("[OK] Aucun fichier sensible accessible")
    return trouves