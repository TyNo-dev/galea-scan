from difflib import SequenceMatcher
from urllib.parse import urljoin

import requests

from rapport import info, ok, probleme, titre

# Page qui ne peut pas exister, pour savoir si le site répond 200 à tout
PAGE_INEXISTANTE = "galea-test-123456.html"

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


def conseil_pour(fichier):
    """Renvoie le conseil de correction adapté au fichier trouvé."""
    if fichier.startswith((".git", ".svn")):
        return ("Ne déploie pas le dossier de versionnement sur le serveur, ou bloque-le "
                "(Apache : RedirectMatch 404 /\\.(git|svn)). Il permet de télécharger tout le code source.")
    if fichier in ["phpinfo.php", "info.php", "test.php"]:
        return "Supprime ce fichier de test du serveur : il dévoile toute la configuration PHP."
    if fichier in ["server-status", "server-info"]:
        return "Désactive mod_status / mod_info, ou limite-les au serveur lui-même (Require local)."
    if fichier in ["phpmyadmin/", "adminer.php"]:
        return "Protège l'outil d'administration (accès par IP ou mot de passe supplémentaire), ou supprime-le s'il ne sert pas."
    if fichier.startswith(".env") or fichier in ["id_rsa", "id_ed25519", "private.key", "server.key", "server.pem"]:
        return ("Retire ce fichier du dossier public immédiatement et change tous les mots de passe ou clés "
                "qu'il contient : considère-les comme compromis.")
    return ("Supprime ce fichier du serveur, ou place-le hors du dossier public (DocumentRoot). "
            "À défaut, bloque son accès (Apache : <Files \"nom\"> Require all denied </Files>).")


def ressemble(page, fausse_page, fichier):
    """Vrai si la page reçue est presque identique à la fausse page (donc un faux positif)."""
    # Beaucoup de pages d'erreur réaffichent l'adresse demandée : on retire le nom avant de comparer
    page = page.replace(fichier, "")[:5000]
    fausse_page = fausse_page.replace(PAGE_INEXISTANTE, "")[:5000]
    # ratio() donne un taux de ressemblance entre 0 (rien en commun) et 1 (identiques)
    return SequenceMatcher(None, page, fausse_page).ratio() > 0.9


def verifier_fichiers_sensibles(url):
    titre("Fichiers sensibles")

    # 1. On teste une page qui ne peut pas exister
    modele = None
    try:
        fausse = requests.get(urljoin(url, PAGE_INEXISTANTE), timeout=5, allow_redirects=False)
        if fausse.status_code == 200:                                   # le site répond 200 ?
            modele = fausse.text                                        # on garde son contenu
            info("Le site répond 200 aux pages inexistantes, comparaison activée")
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
        if modele is not None and ressemble(r.text, modele, fichier):          # ressemble à la fausse page ?
            continue                                                            # faux positif, on ignore
        probleme(f"Fichier accessible : {adresse}", conseil_pour(fichier))
        trouves += 1

    if trouves == 0:
        ok("Aucun fichier sensible accessible")
    return trouves