from difflib import SequenceMatcher
from urllib.parse import urljoin

import requests

from rapport import info, ok, probleme, titre
from verifications import http

# Page qui ne peut pas exister, pour savoir si le site répond 200 à tout
PAGE_INEXISTANTE = "galea-test-123456.html"

# Fichiers qui ne devraient jamais être accessibles depuis Internet,
# rangés par groupe : chaque groupe a sa gravité et son conseil de correction
FICHIERS_SENSIBLES = [
    {
        "gravite": "critique",
        "conseil": "Retire ce fichier du dossier public immédiatement et change tous les mots de passe ou clés "
                   "qu'il contient : considère-les comme compromis.",
        "fichiers": [
            # Variables d'environnement (mots de passe, clés d'API)
            ".env", ".env.local", ".env.production", ".env.backup",
            # Clés privées et certificats
            "id_rsa", "id_ed25519", "private.key", "server.key", "server.pem",
        ],
    },
    {
        "gravite": "critique",
        "conseil": "Ne déploie pas le dossier de versionnement sur le serveur, ou bloque-le "
                   "(Apache : RedirectMatch 404 /\\.(git|svn)). Il permet de télécharger tout le code source.",
        "fichiers": [".git/HEAD", ".git/config", ".svn/entries"],
    },
    {
        "gravite": "critique",
        "conseil": "Supprime cette sauvegarde du serveur et range les sauvegardes hors du dossier public : "
                   "elles contiennent le code, les identifiants ou toute la base de données.",
        "fichiers": [
            # Copies de fichiers PHP (affichées en texte brut, avec les identifiants)
            "config.php.bak", "config.php.old", "config.php~", "wp-config.php.bak", "db.php.bak",
            # Archives et exports de base de données
            "backup.zip", "backup.tar", "backup.tar.gz", "backup.sql", "database.sql", "dump.sql",
            "site-backup.zip", "www.zip", "archive.zip", "old.zip", "old.tar.gz",
        ],
    },
    {
        "gravite": "eleve",
        "conseil": "Place ce fichier de configuration hors du dossier public (DocumentRoot), "
                   "ou bloque son accès (Apache : <Files \"nom\"> Require all denied </Files>).",
        "fichiers": [
            "config.yml", "config.yaml", "settings.py", "web.config", ".htaccess",
            "database.yml", "database.json",
        ],
    },
    {
        "gravite": "eleve",
        "conseil": "Supprime ce fichier de test du serveur : il dévoile toute la configuration PHP.",
        "fichiers": ["phpinfo.php", "info.php", "test.php"],
    },
    {
        "gravite": "eleve",
        "conseil": "Protège l'outil d'administration (accès par IP ou mot de passe supplémentaire), "
                   "ou supprime-le s'il ne sert pas.",
        "fichiers": ["phpmyadmin/", "adminer.php"],
    },
    {
        "gravite": "moyen",
        "conseil": "Écris les journaux hors du dossier public : ils peuvent contenir des adresses IP, "
                   "des chemins du serveur ou des erreurs détaillées.",
        "fichiers": ["error.log", "debug.log", "access.log", "application.log"],
    },
    {
        "gravite": "moyen",
        "conseil": "Désactive mod_status / mod_info, ou limite-les au serveur lui-même (Require local).",
        "fichiers": ["server-status", "server-info"],
    },
    {
        "gravite": "faible",
        "conseil": "Ne déploie pas ce fichier de développement : il révèle les versions utilisées "
                   "ou la structure du projet.",
        "fichiers": [
            ".DS_Store", "composer.json", "composer.lock", "package.json", "docker-compose.yml", "TODO.txt",
        ],
    },
]


def ressemble(page, fausse_page, fichier):
    """Vrai si la page reçue est presque identique à la fausse page (donc un faux positif)."""
    # Beaucoup de pages d'erreur réaffichent l'adresse demandée : on retire le nom avant de comparer
    page = page.replace(fichier, "")[:5000]
    fausse_page = fausse_page.replace(PAGE_INEXISTANTE, "")[:5000]
    # ratio() donne un taux de ressemblance entre 0 (rien en commun) et 1 (identiques)
    return SequenceMatcher(None, page, fausse_page).ratio() > 0.9


# Mémoire des modèles déjà récupérés : plusieurs vérifications appellent recuperer_modele()
# pour la même URL, on évite de redemander la fausse page à chaque fois.
_modeles = {}


def recuperer_modele(url):
    """Demande une page qui ne peut pas exister. Si le site répond quand même 200,
    renvoie son contenu (le "modèle" de fausse page), sinon None.
    Le résultat est mis en cache pour ne faire qu'une seule requête par URL."""
    if url in _modeles:
        return _modeles[url]
    try:
        fausse = http.get(urljoin(url, PAGE_INEXISTANTE), timeout=5, allow_redirects=False)
    except requests.RequestException:
        _modeles[url] = None
        return None
    modele = fausse.text if fausse.status_code == 200 else None
    _modeles[url] = modele
    return modele


def verifier_fichiers_sensibles(url):
    titre("Fichiers sensibles")

    # 1. On regarde si le site répond 200 même aux pages qui n'existent pas
    modele = recuperer_modele(url)
    if modele is not None:
        info("Le site répond 200 aux pages inexistantes, comparaison activée")

    # 2. On teste les fichiers, groupe par groupe
    trouves = 0
    for groupe in FICHIERS_SENSIBLES:
        for fichier in groupe["fichiers"]:
            adresse = urljoin(url, fichier)
            try:
                r = http.get(adresse, timeout=5, allow_redirects=False)
            except requests.RequestException:
                continue
            if r.status_code != 200:
                continue                                                        # pas trouvé, on passe au suivant
            if modele is not None and ressemble(r.text, modele, fichier):      # ressemble à la fausse page ?
                continue                                                        # faux positif, on ignore
            probleme(groupe["gravite"], f"Fichier accessible : {adresse}", groupe["conseil"], "I")
            trouves += 1

    if trouves == 0:
        ok("Aucun fichier sensible accessible")
