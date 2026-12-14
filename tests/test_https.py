import rapport
from verifications.https import verifier_https


def test_site_en_https():
    verifier_https("https://test.local/")
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)


def test_site_en_http():
    verifier_https("http://test.local/")
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    assert len(problemes) == 1
    assert problemes[0]["gravite"] == "eleve"
