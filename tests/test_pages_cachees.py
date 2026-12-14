# tester_page est importée sous un autre nom : sinon pytest la prendrait pour un test (préfixe "test")
from verifications.pages_cachees import a_champ_mot_de_passe
from verifications.pages_cachees import tester_page as verifier_etat_page


def test_a_champ_mot_de_passe():
    assert a_champ_mot_de_passe('<input type="password">') is True
    assert a_champ_mot_de_passe('<input type="text">') is False


def test_page_absente(monkeypatch, reponse):
    monkeypatch.setattr("requests.get", lambda url, **k: reponse(404))
    assert verifier_etat_page("http://test.local/", "admin/", None) == "absente"


def test_page_protegee(monkeypatch, reponse):
    monkeypatch.setattr("requests.get", lambda url, **k: reponse(403))
    assert verifier_etat_page("http://test.local/", "admin/", None) == "protegee"


def test_page_ouverte(monkeypatch, reponse):
    monkeypatch.setattr("requests.get", lambda url, **k: reponse(200, text="<h1>Admin</h1>"))
    assert verifier_etat_page("http://test.local/", "admin/", None) == "ouverte"


def test_page_connexion(monkeypatch, reponse):
    monkeypatch.setattr("requests.get",
                        lambda url, **k: reponse(200, text='<input type="password">'))
    assert verifier_etat_page("http://test.local/", "admin/", None) == "connexion"
