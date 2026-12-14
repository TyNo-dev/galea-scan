import rapport
from verifications.serveur import verifier_serveur


def test_version_visible(reponse):
    verifier_serveur(reponse(headers={"Server": "Apache/2.4.9 PHP/5.5.12"}))
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    assert len(problemes) == 1
    assert problemes[0]["gravite"] == "faible"


def test_serveur_sans_version(reponse):
    verifier_serveur(reponse(headers={"Server": "Apache"}))
    # "Apache" sans chiffre : pas de problème
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)


def test_entetes_serveur_absents(reponse):
    verifier_serveur(reponse(headers={}))
    # Server et X-Powered-By absents : deux points OK, aucun problème
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)
