import rapport


def test_calculer_score():
    rapport.titre("Test")
    rapport.probleme("critique", "grave", "corrige")   # -25
    rapport.probleme("faible", "petit", "corrige")      # -3
    assert rapport.calculer_score() == 72


def test_score_minimum_zero():
    rapport.titre("Test")
    for _ in range(10):
        rapport.probleme("critique", "grave", "corrige")   # 10 x -25
    assert rapport.calculer_score() == 0    # jamais négatif


def test_problemes_tries_par_gravite():
    rapport.titre("Test")
    rapport.probleme("faible", "f", "c")
    rapport.probleme("critique", "c", "c")
    rapport.probleme("moyen", "m", "c")
    gravites = [r["gravite"] for r in rapport.problemes_tries()]
    assert gravites == ["critique", "moyen", "faible"]


def test_tests_actifs_exclus_des_problemes():
    rapport.titre("HTTPS")
    rapport.probleme("eleve", "pas de https", "c")
    rapport.titre("Test actif : XSS réfléchie")
    rapport.probleme("eleve", "xss", "c")
    # problemes_tries ne garde que les problèmes passifs
    messages = [r["message"] for r in rapport.problemes_tries()]
    assert "pas de https" in messages
    assert "xss" not in messages


def test_dossier_parent():
    assert rapport.dossier_parent("http://s/livres/1984") == "http://s/livres"
    assert rapport.dossier_parent("http://s/contact") is None


def test_est_sensible():
    assert rapport.est_sensible("http://s/admin") is True
    assert rapport.est_sensible("http://s/contact") is False


def test_couleur_score():
    assert rapport.couleur_score(90) == "#2e7d32"   # vert
    assert rapport.couleur_score(60) == "#ef6c00"   # orange
    assert rapport.couleur_score(10) == "#c62828"   # rouge
