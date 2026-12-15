"""Exploration du site : on suit les liens (crawler), puis on fouille les commentaires HTML,
les fichiers JavaScript et sitemap.xml pour trouver des chemins vers des pages qui ne sont liées nulle part."""
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup, Comment

from rapport import info, lien, ok, probleme, titre
from verifications import http
from verifications.fichiers import recuperer_modele
from verifications.pages_cachees import ETATS, tester_page

# Limites pour ne pas surcharger le site
PROFONDEUR_MAX = 2      # accueil -> pages liées -> pages liées à ces pages
MAX_PAGES = 30
MAX_SCRIPTS = 20
MAX_CHEMINS = 30

# Le crawler ne suit jamais ces liens : ils pourraient déclencher une action (déconnexion, suppression...)
MOTS_EVITES = ["logout", "deconnexion", "déconnexion", "signout", "delete", "supprimer", "remove", "destroy"]

# Fichiers qui ne sont pas des pages (images, styles, polices...)
EXTENSIONS_IGNOREES = (".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
                       ".woff", ".woff2", ".ttf", ".eot", ".mp3", ".mp4", ".pdf", ".zip")

# Mots qui rendent un chemin découvert intéressant pour un attaquant
MOTS_SENSIBLES = ["admin", "gestion", "backoffice", "dashboard", "interne", "internal", "private", "prive",
                  "secret", "dev", "debug", "test", "config", "backup", "manager"]

# Un chemin dans du texte : "/" suivi d'un nom, précédé d'un guillemet, d'un espace, d'une parenthèse ou d'un "="
# ex : fetch("/api/users")   <!-- ancien admin : /xk42-gestion/ -->   href="/contact"
REGEX_CHEMIN = re.compile(r"""["'\s(=](/[\w\-][\w\-./]*)""")
# Une adresse complète : http://... ou https://...
REGEX_URL = re.compile(r"""https?://[^\s"'<>)]+""")


def est_suivable(adresse, hote):
    """Vrai si le crawler peut visiter cette adresse sans risque."""
    morceaux = urlparse(adresse)
    if morceaux.scheme not in ["http", "https"] or morceaux.netloc != hote:
        return False                                    # autre site, mailto:, javascript:...
    if morceaux.path.lower().endswith(EXTENSIONS_IGNOREES):
        return False                                    # image, style... : pas une page
    return not any(mot in adresse.lower() for mot in MOTS_EVITES)


def explorer(url):
    """Crawler : visite les pages du site en suivant les liens, niveau par niveau.
    Renvoie (pages, scripts) : pages = {adresse: html}, scripts = liste des fichiers JavaScript trouvés."""
    hote = urlparse(url).netloc
    pages = {}
    scripts = []
    a_visiter = [url]

    for profondeur in range(PROFONDEUR_MAX + 1):
        suivants = []
        for adresse in a_visiter:
            if adresse in pages or len(pages) >= MAX_PAGES:
                continue
            try:
                r = http.get(adresse, timeout=5)
            except requests.RequestException:
                continue
            # On ne garde que les pages HTML (sans Content-Type, on suppose que c'est du HTML)
            if r.status_code != 200 or "text/html" not in r.headers.get("Content-Type", "text/html"):
                continue
            pages[adresse] = r.text

            soupe = BeautifulSoup(r.text, "html.parser")
            # Fichiers JavaScript chargés par la page
            for balise in soupe.find_all("script", src=True):
                script = urljoin(adresse, balise["src"])
                if urlparse(script).netloc == hote and script not in scripts:
                    scripts.append(script)
            # Liens à visiter au niveau suivant (sans les paramètres ?... ni les ancres #...)
            # (variable nommée balise_a pour ne pas masquer la fonction lien() de rapport)
            for balise_a in soupe.find_all("a", href=True):
                suivant = urljoin(adresse, balise_a["href"]).split("#")[0].split("?")[0]
                if est_suivable(suivant, hote) and suivant not in pages:
                    suivants.append(suivant)
        a_visiter = suivants

    return pages, scripts


def extraire_chemins(texte, hote):
    """Renvoie les chemins (ex : /api/users) trouvés dans un texte : code JavaScript, commentaire..."""
    chemins = REGEX_CHEMIN.findall(texte)
    # Les adresses complètes du même site : on garde seulement leur chemin
    for adresse in REGEX_URL.findall(texte):
        if urlparse(adresse).netloc == hote and urlparse(adresse).path:
            chemins.append(urlparse(adresse).path)
    return [c for c in chemins if not c.lower().endswith(EXTENSIONS_IGNOREES)]


def verifier_exploration(url):
    titre("Exploration du site")
    hote = urlparse(url).netloc
    pages, scripts = explorer(url)

    # 1. On fouille les sources. Chaque chemin trouvé garde son origine.
    trouves = {}    # chemin -> origine ("commentaire HTML", "code JavaScript" ou "sitemap.xml")
    for html in pages.values():
        soupe = BeautifulSoup(html, "html.parser")
        # Commentaires HTML <!-- ... -->
        for commentaire in soupe.find_all(string=lambda texte: isinstance(texte, Comment)):
            for chemin in extraire_chemins(" " + commentaire, hote):
                trouves.setdefault(chemin, "commentaire HTML")
        # Scripts écrits directement dans la page
        for balise in soupe.find_all("script", src=False):
            for chemin in extraire_chemins(balise.get_text(), hote):
                trouves.setdefault(chemin, "code JavaScript")

    # Fichiers JavaScript
    for script in scripts[:MAX_SCRIPTS]:
        try:
            r = http.get(script, timeout=5)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            for chemin in extraire_chemins(r.text, hote):
                trouves.setdefault(chemin, "code JavaScript")

    # sitemap.xml : les adresses sont entre <loc> et </loc>
    try:
        r = http.get(urljoin(url, "/sitemap.xml"), timeout=5)
        if r.status_code == 200:
            for adresse in re.findall(r"<loc>\s*(.*?)\s*</loc>", r.text):
                if urlparse(adresse).netloc == hote and urlparse(adresse).path:
                    trouves.setdefault(urlparse(adresse).path, "sitemap.xml")
    except requests.RequestException:
        pass

    info(f"{len(pages)} page(s) explorée(s), {len(scripts)} fichier(s) JavaScript analysé(s)")
    for adresse in pages:
        if adresse != url:      # la page de départ n'est pas une découverte
            lien(adresse, "crawler (lien du site)", "✅ visitée")

    # 2. On garde les chemins que le crawler n'a pas atteints : ce sont les pages vraiment cachées
    chemins_visites = [urlparse(adresse).path for adresse in pages]
    caches = [c for c in trouves if c not in chemins_visites][:MAX_CHEMINS]

    # 3. On teste chaque chemin caché
    modele = recuperer_modele(url)
    autres = []
    signales = 0
    for chemin in caches:
        adresse = urljoin(url, chemin)
        origine = trouves[chemin]
        etat = tester_page(url, chemin, modele)
        if etat == "absente":
            continue
        lien(adresse, origine, ETATS[etat])
        sensible = any(mot in chemin.lower() for mot in MOTS_SENSIBLES)

        if etat == "ouverte" and origine == "commentaire HTML":
            probleme(
                "faible",
                f"Page citée dans un commentaire HTML et accessible : {adresse}",
                "Retire des pages les commentaires qui citent des adresses internes (les visiteurs voient le code source), "
                "et protège la page par un mot de passe si elle est sensible",
                "I",    # Information disclosure
            )
            signales += 1
        elif etat == "ouverte" and sensible:
            probleme(
                "moyen",
                f"Page sensible trouvée dans le {origine} et accessible sans connexion : {adresse}",
                "Un nom difficile à deviner ne protège pas une page : il finit toujours par fuiter (JavaScript, historique...). "
                "Protège-la par une authentification.",
                "I",    # Information disclosure
            )
            signales += 1
        else:
            autres.append(f"{adresse} ({origine})")

    if autres:
        info(f"{len(autres)} chemin(s) non lié(s) mais existant(s) : {', '.join(autres[:15])}")
    if signales == 0:
        ok("Aucune page sensible découverte dans les commentaires, le JavaScript ou le sitemap")
