from urllib.parse import urlparse

import requests

from rapport import ok, probleme, titre
from verifications import http


def verifier_redirection(url):
    """Vérifie que la version HTTP du site redirige vers HTTPS (à lancer seulement si le site est en HTTPS)."""
    titre("Redirection HTTP vers HTTPS")
    # On construit l'adresse en http:// pour le même site.
    # netloc (et non hostname) conserve le port éventuel, ex : site:8443 -> http://site:8443/
    adresse_http = "http://" + urlparse(url).netloc + "/"
    try:
        # allow_redirects=False : on veut voir la redirection elle-même, pas la page d'arrivée
        r = http.get(adresse_http, timeout=5, allow_redirects=False)
    except requests.RequestException:
        ok("La version HTTP du site n'est pas accessible (rien ne circule en clair)")
        return

    destination = r.headers.get("Location", "")
    if r.status_code in [301, 302, 303, 307, 308] and destination.startswith("https://"):
        ok(f"{adresse_http} redirige vers {destination}")
    else:
        probleme(
            "moyen",
            f"{adresse_http} ne redirige pas vers HTTPS (code {r.status_code}) : un visiteur peut rester en HTTP sans le savoir",
            "Apache : ajoute dans le VirtualHost du port 80 : Redirect permanent / https://ton-site/ "
            "(ou RewriteRule avec mod_rewrite)",
            "TI",   # Tampering + Information disclosure (un visiteur reste en HTTP, en clair)
        )
