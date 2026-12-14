from verifications.entrees import trouver_entrees

HTML = """
<a href="/article?id=3">lien</a>
<form method="get" action="/recherche"><input name="q"></form>
<form method="post" action="/commentaire"><textarea name="texte"></textarea></form>
"""


def test_trouve_parametres_et_formulaire_get():
    entrees = trouver_entrees("http://test.local/", HTML)
    actions = {(e["methode"], e["action"]) for e in entrees}
    assert ("get", "http://test.local/article") in actions
    assert ("get", "http://test.local/recherche") in actions


def test_post_ignore_par_defaut():
    entrees = trouver_entrees("http://test.local/", HTML)
    assert all(e["methode"] != "post" for e in entrees)


def test_post_inclus_en_mode_complet():
    entrees = trouver_entrees("http://test.local/", HTML, inclure_post=True)
    assert any(e["methode"] == "post" for e in entrees)


def test_lien_vers_autre_site_ignore():
    html = '<a href="http://autre-site.com/page?x=1">externe</a>'
    entrees = trouver_entrees("http://test.local/", html)
    assert entrees == []
