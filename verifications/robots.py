from urllib.parse import urljoin

import requests

from rapport import info, ok, titre
from verifications import http


def lire_robots(url):
    """Renvoie la liste des chemins 'Disallow' de robots.txt, ou None s'il n'y a pas de robots.txt."""
    # robots.txt est toujours à la racine du site ("/robots.txt"), même si on analyse un sous-dossier
    try:
        r = http.get(urljoin(url, "/robots.txt"), timeout=5)
    except requests.RequestException:
        return None
    if r.status_code != 200:
        return None

    # On garde ce qui suit "Disallow:" sur chaque ligne
    chemins = []
    for ligne in r.text.splitlines():
        if ligne.lower().startswith("disallow:"):
            chemin = ligne.split(":", 1)[1].strip()
            if chemin and chemin not in chemins:
                chemins.append(chemin)
    return chemins


def verifier_robots(url):
    """Lit robots.txt : les chemins 'Disallow' montrent souvent des zones que le site veut cacher."""
    titre("robots.txt")
    chemins = lire_robots(url)
    if chemins is None:
        ok("Pas de fichier robots.txt")
    elif chemins:
        info(f"robots.txt demande de ne pas explorer {len(chemins)} chemin(s) : {', '.join(chemins[:15])}"
             " (robots.txt est public : ne pas y lister de zones secrètes)")
    else:
        ok("robots.txt ne cache aucun chemin")
