import rapport
from verifications.entetes import verifier_entetes


def test_tous_les_entetes_presents(reponse):
    entetes = {
        "Strict-Transport-Security": "max-age=31536000",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
    }
    verifier_entetes(reponse(headers=entetes))
    # Aucun problème, seulement des points OK
    assert all(r["gravite"] == "ok" for r in rapport.RESULTATS)


def test_entetes_manquants(reponse):
    verifier_entetes(reponse(headers={}))
    problemes = [r for r in rapport.RESULTATS if r["gravite"] != "ok"]
    # Les 4 en-têtes manquent
    assert len(problemes) == 4
    # La CSP est de gravité moyenne, les autres faibles
    csp = [r for r in problemes if "Content-Security-Policy" in r["message"]][0]
    assert csp["gravite"] == "moyen"
