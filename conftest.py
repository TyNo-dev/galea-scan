"""Outils communs aux tests (fixtures pytest).

Ce fichier est à la racine : sa présence met le dossier du projet dans le chemin d'import,
pour que les tests puissent faire `import rapport` ou `from verifications.xxx import ...`.
Aucun test n'envoie de vraie requête HTTP : on simule les réponses.
"""
import pytest

import rapport
from verifications import fichiers, http


@pytest.fixture(autouse=True)
def reset_rapport():
    """Avant chaque test, on vide les résultats du scan précédent (variables globales de rapport.py)."""
    rapport.RESULTATS.clear()
    rapport.LIENS.clear()
    rapport.ANALYSE_IA = None
    rapport.section_courante = ""
    fichiers._modeles.clear()   # vide le cache des fausses pages (sinon il fuite d'un test à l'autre)
    http.configurer(scope=None, delai=0)    # pas de périmètre ni d'attente pendant les tests
    yield


class FausseReponse:
    """Imite un objet réponse de la bibliothèque requests, sans réseau."""
    def __init__(self, status_code=200, headers=None, text="", url="http://test.local/",
                 cookies=None, history=None):
        self.status_code = status_code
        self.headers = headers or {}
        self.text = text
        self.url = url
        self.cookies = cookies or []
        self.history = history or []


class FauxCookie:
    """Imite un cookie de requests (seulement ce dont on a besoin)."""
    def __init__(self, name, secure=False, httponly=False):
        self.name = name
        self.secure = secure
        # requests range HttpOnly dans _rest, avec la casse d'origine
        self._rest = {"HttpOnly": None} if httponly else {}


@pytest.fixture
def reponse():
    """Renvoie la classe FausseReponse, pour construire une réponse dans un test."""
    return FausseReponse


@pytest.fixture
def cookie():
    """Renvoie la classe FauxCookie."""
    return FauxCookie
