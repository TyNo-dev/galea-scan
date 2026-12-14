import rapport
import verifications.xss as xss


def test_xss_detectee(monkeypatch, reponse):
    html = '<form method="get" action="/recherche"><input name="q"></form>'
    # Le site renvoie le marqueur tel quel : vulnérable
    monkeypatch.setattr(xss, "envoyer", lambda e, champ=None, valeur=None: valeur or "")
    xss.verifier_xss(reponse(text=html, url="http://test.local/"))
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    assert len(problemes) == 1
    assert problemes[0]["gravite"] == "eleve"


def test_pas_de_xss_si_echappe(monkeypatch, reponse):
    html = '<form method="get" action="/recherche"><input name="q"></form>'
    # Le site échappe : le marqueur ne revient pas tel quel
    monkeypatch.setattr(xss, "envoyer", lambda e, champ=None, valeur=None: "resultat echappe")
    xss.verifier_xss(reponse(text=html, url="http://test.local/"))
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)


def test_aucune_entree(monkeypatch, reponse):
    # Page sans formulaire ni paramètre : rien à tester
    xss.verifier_xss(reponse(text="<p>rien</p>", url="http://test.local/"))
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)
