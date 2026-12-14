import rapport
from verifications.cookies import a_httponly, verifier_cookies


def test_a_httponly_insensible_casse(cookie):
    assert a_httponly(cookie("s", httponly=True)) is True
    assert a_httponly(cookie("s", httponly=False)) is False


def test_cookie_sans_attributs(reponse, cookie):
    r = reponse(cookies=[cookie("session", secure=False, httponly=False)])
    verifier_cookies(r)
    problemes = [x for x in rapport.RESULTATS if x["gravite"] != "ok"]
    # Secure manquant + HttpOnly manquant = 2 problèmes, tous les deux moyens
    assert len(problemes) == 2
    assert all(p["gravite"] == "moyen" for p in problemes)


def test_cookie_bien_configure(reponse, cookie):
    r = reponse(cookies=[cookie("session", secure=True, httponly=True)])
    verifier_cookies(r)
    assert all(x["gravite"] == "ok" for x in rapport.RESULTATS)


def test_aucun_cookie(reponse):
    verifier_cookies(reponse(cookies=[]))
    assert all(x["gravite"] == "ok" for x in rapport.RESULTATS)
