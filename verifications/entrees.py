"""Outils communs aux tests actifs : trouver les points d'entrée d'une page et leur envoyer des valeurs de test.

Une "entrée" est un dictionnaire, par exemple :
{"methode": "get", "action": "http://site/recherche", "champs": {"q": "test"}}
"""
from urllib.parse import parse_qsl, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from verifications import http

# Limite pour ne pas envoyer trop de requêtes au site
MAX_ENTREES = 10

# Champs de formulaire qu'on ne remplit pas
TYPES_IGNORES = ["submit", "button", "reset", "file", "image"]


def deja_vue(entrees, nouvelle):
    """Vrai si une entrée avec la même méthode, la même adresse et les mêmes champs est déjà dans la liste."""
    for entree in entrees:
        if (entree["methode"] == nouvelle["methode"] and entree["action"] == nouvelle["action"]
                and sorted(entree["champs"]) == sorted(nouvelle["champs"])):
            return True
    return False


def trouver_entrees(url, html, inclure_post=False):
    """Liste les points d'entrée de la page : paramètres d'URL (de la page et de ses liens) et formulaires.
    On reste sur le site analysé : les liens et formulaires vers un autre site sont ignorés.
    Par défaut, les formulaires POST sont ignorés : les soumettre pourrait créer des données sur le site
    (commentaire, inscription...). inclure_post=True les teste aussi (réservé à ses propres sites)."""
    hote = urlparse(url).netloc
    soupe = BeautifulSoup(html, "html.parser")
    entrees = []

    # 1. Adresses avec des paramètres (?id=3) : la page elle-même et les liens qu'elle contient
    adresses = [url] + [urljoin(url, lien["href"]) for lien in soupe.find_all("a", href=True)]
    for adresse in adresses:
        morceaux = urlparse(adresse)
        if morceaux.netloc != hote or not morceaux.query:
            continue
        entree = {
            "methode": "get",
            "action": adresse.split("?")[0],
            "champs": dict(parse_qsl(morceaux.query, keep_blank_values=True)),
        }
        if not deja_vue(entrees, entree):
            entrees.append(entree)

    # 2. Formulaires
    for formulaire in soupe.find_all("form"):
        methode = formulaire.get("method", "get").lower()
        if methode == "post" and not inclure_post:
            continue    # un POST peut modifier le site : on l'ignore sauf en mode complet
        action = urljoin(url, formulaire.get("action", ""))
        if urlparse(action).netloc != hote:
            continue
        champs = {}
        for champ in formulaire.find_all(["input", "textarea", "select"]):
            nom = champ.get("name")
            if nom and champ.get("type", "text").lower() not in TYPES_IGNORES:
                champs[nom] = champ.get("value") or "test"    # valeur par défaut du champ, sinon "test"
        entree = {"methode": methode, "action": action, "champs": champs}
        if champs and not deja_vue(entrees, entree):
            entrees.append(entree)

    return entrees[:MAX_ENTREES]


def envoyer(entree, champ=None, valeur=None):
    """Envoie l'entrée au site. Si champ est donné, sa valeur est remplacée par la valeur de test.
    Renvoie le texte de la réponse ("" en cas d'erreur)."""
    champs = dict(entree["champs"])     # copie, pour ne pas modifier l'entrée d'origine
    if champ is not None:
        champs[champ] = valeur
    try:
        if entree["methode"] == "post":
            r = http.post(entree["action"], data=champs)
        else:
            r = http.get(entree["action"], params=champs)
        return r.text
    except requests.RequestException:
        return ""


def decrire(entree, champ):
    """Texte lisible pour désigner un champ dans le rapport."""
    return f"paramètre « {champ} » de {entree['action']} ({entree['methode'].upper()})"
