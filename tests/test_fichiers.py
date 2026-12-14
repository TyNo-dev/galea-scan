import rapport
from verifications.fichiers import ressemble, verifier_fichiers_sensibles


def test_ressemble():
    page = "<html>" + "contenu " * 100 + "</html>"
    # Presque identique -> True
    assert ressemble(page, page + "x", "a") is True
    # Totalement différent -> False
    assert ressemble(page, "rien a voir", "a") is False


def test_fichier_sensible_detecte(monkeypatch, reponse):
    # On simule un serveur : 200 pour /.env, 404 pour tout le reste
    def faux_get(url, **kwargs):
        if url.endswith("/.env"):
            return reponse(200, text="DB_PASSWORD=secret")
        return reponse(404)
    monkeypatch.setattr("requests.get", faux_get)

    verifier_fichiers_sensibles("http://test.local/")
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    assert len(problemes) == 1
    assert ".env" in problemes[0]["message"]
    assert problemes[0]["gravite"] == "critique"


def test_aucun_fichier_sensible(monkeypatch, reponse):
    # Le serveur répond 404 partout
    monkeypatch.setattr("requests.get", lambda url, **kwargs: reponse(404))
    verifier_fichiers_sensibles("http://test.local/")
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)
