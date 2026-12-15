from urllib.parse import urljoin

import requests

from rapport import ok, probleme, titre
from verifications import http

# Dossiers courants à tester ("./" = le dossier du site lui-même)
DOSSIERS = ["./", "images/", "img/", "uploads/", "css/", "js/", "assets/", "files/", "includes/", "backup/"]

# Textes qui apparaissent sur une page de listing automatique
SIGNATURES = [
    "<title>Index of /",        # Apache et Nginx
    "Directory listing for",    # serveur Python
    "[To Parent Directory]",    # IIS
]


def verifier_listing(url):
    """Cherche les dossiers dont le serveur affiche la liste des fichiers."""
    titre("Listing de répertoires")
    trouves = 0
    for dossier in DOSSIERS:
        adresse = urljoin(url, dossier)
        try:
            r = http.get(adresse, timeout=5)
        except requests.RequestException:
            continue
        if r.status_code == 200 and any(signature in r.text for signature in SIGNATURES):
            probleme(
                "moyen",
                f"Listing activé : {adresse} affiche la liste de ses fichiers",
                "Apache : ajoute Options -Indexes dans la configuration ou le .htaccess (Nginx : autoindex off;)",
                "I",    # Information disclosure
            )
            trouves += 1
    if trouves == 0:
        ok("Aucun listing de répertoire trouvé")
