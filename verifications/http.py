"""Couche HTTP partagée par toutes les vérifications.

Un seul endroit applique les règles communes à chaque requête :
- le périmètre autorisé (--scope) : Galea refuse toute requête hors de ce périmètre ;
- un délai entre les requêtes (--delai) pour ne pas marteler le serveur ;
- un User-Agent clair qui annonce que c'est Galea.

Les vérifications appellent http.get(...) / http.post(...) au lieu de requests.get / requests.post.
"""
import time
from urllib.parse import urlparse

import requests

# Configuration posée une fois au lancement par galea.py (voir configurer()).
_scope = None       # ensemble de domaines autorisés, ou None = pas encore configuré
_delai = 0.5        # secondes d'attente avant chaque requête
_dernier_appel = 0  # horodatage de la dernière requête, pour espacer les appels

USER_AGENT = "Galea/3.0 (scanner de securite - usage autorise uniquement)"
TIMEOUT = 10        # secondes avant d'abandonner une requête


class HorsPerimetre(requests.RequestException):
    """Levée quand une requête viserait un domaine hors du périmètre autorisé.
    Elle hérite de RequestException : les vérifications qui attrapent déjà
    requests.RequestException ignorent donc proprement une URL hors périmètre."""


def configurer(scope=None, delai=0.5):
    """Règle le périmètre et le délai. scope = liste de domaines autorisés (ou None)."""
    global _scope, _delai
    _scope = set(scope) if scope else None
    _delai = delai


def autorisee(url):
    """Vrai si l'URL vise un domaine du périmètre autorisé.
    Si aucun périmètre n'est configuré, tout est autorisé (cas des tests)."""
    if _scope is None:
        return True
    hote = urlparse(url).hostname or ""
    # On autorise le domaine exact et ses sous-domaines (ex : scope "site.fr" -> "www.site.fr" ok)
    return any(hote == domaine or hote.endswith("." + domaine) for domaine in _scope)


def _attendre():
    """Attend le délai configuré depuis la dernière requête (politesse envers le serveur)."""
    global _dernier_appel
    if _delai > 0:
        ecart = time.time() - _dernier_appel
        if ecart < _delai:
            time.sleep(_delai - ecart)
    _dernier_appel = time.time()


def _preparer(kwargs):
    """Ajoute le User-Agent et le timeout par défaut aux options de la requête."""
    entetes = dict(kwargs.pop("headers", {}) or {})
    entetes.setdefault("User-Agent", USER_AGENT)
    kwargs["headers"] = entetes
    kwargs.setdefault("timeout", TIMEOUT)
    return kwargs


def _avant(url):
    """Contrôles communs à faire avant toute requête : périmètre puis délai."""
    if not autorisee(url):
        raise HorsPerimetre(f"{url} est hors du périmètre autorisé")
    _attendre()


def get(url, **kwargs):
    """Comme requests.get, mais applique périmètre, délai et User-Agent."""
    _avant(url)
    return requests.get(url, **_preparer(kwargs))


def post(url, **kwargs):
    """Comme requests.post, mais applique périmètre, délai et User-Agent."""
    _avant(url)
    return requests.post(url, **_preparer(kwargs))


def requete(methode, url, **kwargs):
    """Pour les autres méthodes (OPTIONS, TRACE...), avec périmètre, délai et User-Agent."""
    _avant(url)
    return requests.request(methode, url, **_preparer(kwargs))
