from urllib.parse import urljoin

import requests

from rapport import info, ok, titre


def verifier_robots(url):
    """Lit robots.txt : les chemins 'Disallow' montrent souvent des zones que le site veut cacher."""
    titre("robots.txt")
    # robots.txt est toujours à la racine du site ("/robots.txt"), même si on analyse un sous-dossier
    adresse = urljoin(url, "/robots.txt")
    try:
        r = requests.get(adresse, timeout=5)
    except requests.RequestException:
        return

    if r.status_code != 200:
        ok("Pas de fichier robots.txt")
        return

    # On garde ce qui suit "Disallow:" sur chaque ligne
    chemins = []
    for ligne in r.text.splitlines():
        if ligne.lower().startswith("disallow:"):
            chemin = ligne.split(":", 1)[1].strip()
            if chemin and chemin not in chemins:
                chemins.append(chemin)

    if chemins:
        info(f"robots.txt demande de ne pas explorer {len(chemins)} chemin(s) : {', '.join(chemins[:15])}"
             " (robots.txt est public : ne pas y lister de zones secrètes)")
    else:
        ok("robots.txt ne cache aucun chemin")
