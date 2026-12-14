import rapport
import verifications.sqli as sqli


def test_erreur_sql_reconnue():
    assert sqli.erreur_sql("You have an error in your SQL syntax") is not None
    assert sqli.erreur_sql("Page normale sans erreur") is None


def test_injection_detectee(monkeypatch, reponse):
    html = '<a href="/article?id=1">Article</a>'

    # Réponse normale : pas d'erreur. Avec une apostrophe : erreur SQL.
    def faux_envoyer(entree, champ=None, valeur=None):
        if valeur and valeur.endswith("'"):
            return "You have an error in your SQL syntax near '1''"
        return "page normale"
    monkeypatch.setattr(sqli, "envoyer", faux_envoyer)

    sqli.verifier_sqli(reponse(text=html, url="http://test.local/"))
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    assert len(problemes) == 1
    assert problemes[0]["gravite"] == "critique"


def test_pas_injection_si_erreur_deja_presente(monkeypatch, reponse):
    html = '<a href="/article?id=1">Article</a>'
    # L'erreur SQL est là AVANT le test : elle ne doit pas compter (faux positif évité)
    monkeypatch.setattr(sqli, "envoyer",
                        lambda e, c=None, v=None: "You have an error in your SQL syntax")
    sqli.verifier_sqli(reponse(text=html, url="http://test.local/"))
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)
