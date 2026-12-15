"""Tests de la couche HTTP partagée (périmètre, User-Agent). Aucune vraie requête réseau."""
import pytest

from verifications import http


def test_sans_scope_tout_est_autorise():
    http.configurer(scope=None)
    assert http.autorisee("http://nimporte.com/page")


def test_domaine_dans_le_scope_est_autorise():
    http.configurer(scope=["site.fr"])
    assert http.autorisee("http://site.fr/")
    assert http.autorisee("https://site.fr/page?x=1")


def test_sous_domaine_est_autorise():
    http.configurer(scope=["site.fr"])
    assert http.autorisee("http://www.site.fr/")


def test_domaine_hors_scope_est_refuse():
    http.configurer(scope=["site.fr"])
    assert not http.autorisee("http://autre-site.com/")
    # un domaine qui contient le nom autorisé sans en être un sous-domaine est refusé
    assert not http.autorisee("http://site.fr.pirate.com/")


def test_get_hors_scope_leve_horsperimetre():
    http.configurer(scope=["site.fr"], delai=0)
    with pytest.raises(http.HorsPerimetre):
        http.get("http://autre-site.com/")


def test_horsperimetre_est_une_erreur_requests():
    # HorsPerimetre hérite de requests.RequestException : les vérifications existantes
    # (qui attrapent RequestException) ignorent donc proprement une URL hors périmètre.
    import requests
    assert issubclass(http.HorsPerimetre, requests.RequestException)


def test_preparer_ajoute_le_user_agent():
    kwargs = http._preparer({})
    assert kwargs["headers"]["User-Agent"] == http.USER_AGENT
    assert kwargs["timeout"] == http.TIMEOUT
