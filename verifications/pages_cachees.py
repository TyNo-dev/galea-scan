from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from rapport import info, lien, ok, probleme, titre
from verifications import http
from verifications.fichiers import recuperer_modele, ressemble
from verifications.robots import lire_robots

# Pages souvent présentes mais non liées sur le site, rangées par groupe.
# "gravite" = gravité si la page est accessible SANS mot de passe.
PAGES_CACHEES = [
    {
        "nom": "Page d'administration",
        "gravite": "eleve",
        "stride": "IE",     # accès à l'administration = fuite d'info (I) + élévation de privilèges (E)
        "conseil": "Protège cet espace par une authentification et, si possible, limite l'accès à certaines "
                   "adresses IP (Apache : Require ip 1.2.3.4)",
        "chemins": [
            "admin/", "administrator/", "administration/", "admin.php", "backoffice/", "backend/",
            "dashboard/", "panel/", "manager/", "gestion/", "wp-admin/", "wp-login.php", "user/login",
        ],
    },
    {
        "nom": "Script d'installation",
        "gravite": "eleve",
        "stride": "TE",     # réinstaller / reconfigurer le site = modification (T) + prise de contrôle (E)
        "conseil": "Supprime les scripts d'installation après la mise en ligne : ils peuvent permettre de "
                   "réinstaller le site ou de changer sa configuration",
        "chemins": ["install/", "install.php", "installation/", "setup/", "setup.php", "upgrade.php"],
    },
    {
        "nom": "Version de développement",
        "gravite": "moyen",
        "stride": "I",
        "conseil": "Supprime ces versions de développement ou de test, ou protège-les par un mot de passe : "
                   "elles contiennent souvent du code non maintenu ou des données de test",
        "chemins": [
            "dev/", "test/", "tests/", "staging/", "beta/", "demo/", "debug/",
            "old/", "ancien/", "temp/", "tmp/", "private/", "prive/", "secret/",
        ],
    },
    {
        "nom": "Documentation d'API",
        "gravite": "faible",
        "stride": "I",
        "conseil": "Si l'API n'est pas publique, ne publie pas sa documentation (elle décrit toutes les actions possibles)",
        "chemins": ["api/", "swagger/", "swagger.json", "swagger-ui.html", "api-docs/", "openapi.json", "graphql"],
    },
]

# Mots qui indiquent une redirection vers une page de connexion
MOTS_CONNEXION = ["login", "connexion", "signin", "auth"]

# Nombre maximum de chemins de robots.txt testés
MAX_ROBOTS = 15

# États renvoyés par tester_page(), écrits en clair pour la partie "Liens trouvés" du rapport
ETATS = {
    "ouverte": "🔓 accessible sans connexion",
    "connexion": "🔒 formulaire de connexion",
    "protegee": "🔒 protégée",
}


def a_champ_mot_de_passe(html):
    """Vrai si la page contient un champ mot de passe (donc un formulaire de connexion)."""
    soupe = BeautifulSoup(html, "html.parser")
    for champ in soupe.find_all("input"):
        if champ.get("type", "").lower() == "password":
            return True
    return False


def tester_page(url, chemin, modele):
    """Demande la page et renvoie son état : "absente", "protegee", "connexion" (formulaire de connexion)
    ou "ouverte" (accessible sans mot de passe)."""
    adresse = urljoin(url, chemin)
    try:
        r = http.get(adresse, timeout=5, allow_redirects=False)
    except requests.RequestException:
        return "absente"

    if r.status_code in [401, 403]:
        return "protegee"
    if r.status_code in [301, 302, 303, 307, 308]:
        destination = r.headers.get("Location", "").lower()
        if any(mot in destination for mot in MOTS_CONNEXION):
            return "protegee"       # redirige vers une page de connexion
        return "absente"            # autre redirection (souvent vers l'accueil) : on ne conclut rien
    if r.status_code != 200:
        return "absente"
    if modele is not None and ressemble(r.text, modele, chemin):
        return "absente"            # le site répond 200 à tout : faux positif
    if a_champ_mot_de_passe(r.text):
        return "connexion"
    return "ouverte"


def verifier_pages_cachees(url):
    """Cherche des pages qui ne sont liées nulle part mais existent quand même (administration, tests...)."""
    titre("Pages cachées")
    modele = recuperer_modele(url)
    protegees = []
    trouvees = 0

    # 1. Chemins courants
    for groupe in PAGES_CACHEES:
        for chemin in groupe["chemins"]:
            adresse = urljoin(url, chemin)
            etat = tester_page(url, chemin, modele)
            if etat != "absente":
                lien(adresse, f"nom courant ({groupe['nom'].lower()})", ETATS[etat])
            if etat == "ouverte":
                probleme(
                    groupe["gravite"],
                    f"{groupe['nom']} accessible sans connexion : {adresse}",
                    groupe["conseil"],
                    groupe["stride"],
                )
                trouvees += 1
            elif etat == "connexion" and groupe["nom"] == "Page d'administration":
                probleme(
                    "faible",
                    f"Page de connexion à l'administration exposée : {adresse} (cible pour deviner les mots de passe)",
                    "Limite le nombre d'essais de connexion, active la double authentification, "
                    "ou rends l'administration accessible uniquement depuis certaines adresses IP",
                    "I",    # révèle l'emplacement de l'administration (Information disclosure)
                )
                trouvees += 1
            elif etat in ["protegee", "connexion"]:
                protegees.append(adresse)

    # 2. Chemins cités dans robots.txt (le site les signale lui-même comme "à ne pas explorer")
    chemins_robots = lire_robots(url) or []
    for chemin in chemins_robots[:MAX_ROBOTS]:
        if "*" in chemin or "$" in chemin:
            continue                # motif (ex : /*.pdf$), pas une vraie adresse
        adresse = urljoin(url, chemin)
        etat = tester_page(url, chemin, modele)
        if etat != "absente":
            lien(adresse, "robots.txt", ETATS[etat])
        if etat == "ouverte":
            probleme(
                "faible",
                f"Page citée dans robots.txt et accessible sans connexion : {adresse}",
                "Vérifie que cette page peut être publique : robots.txt n'empêche personne d'y accéder, "
                "il indique au contraire où chercher. Protège-la par un mot de passe si elle est sensible.",
                "I",    # Information disclosure
            )
            trouvees += 1
        elif etat in ["protegee", "connexion"] and adresse not in protegees:
            protegees.append(adresse)

    # Les pages protégées existent mais ne sont pas un problème : une seule ligne d'information
    if protegees:
        info(f"{len(protegees)} page(s) existante(s) mais protégée(s) : {', '.join(protegees[:10])}")
    if trouvees == 0:
        ok("Aucune page cachée accessible sans connexion")
