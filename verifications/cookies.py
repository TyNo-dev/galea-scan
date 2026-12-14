from rapport import afficher, titre


def a_httponly(cookie):
    """Vrai si le cookie a l'attribut HttpOnly, quelle que soit la casse (HttpOnly, httponly...)."""
    # Python range les attributs non standards (comme HttpOnly) dans cookie._rest, avec la casse d'origine
    return any(nom.lower() == "httponly" for nom in cookie._rest)


def verifier_cookies(reponse):
    titre("Cookies")
    problemes = 0
    trouve = False
    # On regarde aussi les réponses intermédiaires (redirections)
    toutes_les_reponses = reponse.history + [reponse]
    for r in toutes_les_reponses:
        for cookie in r.cookies:
            trouve = True
            if not cookie.secure:
                afficher(f"[!] {cookie.name} : attribut Secure manquant (envoyé aussi en HTTP)")
                problemes += 1
            else:
                afficher(f"[OK] {cookie.name} : Secure présent")
            if not a_httponly(cookie):
                afficher(f"[!] {cookie.name} : attribut HttpOnly manquant (lisible par JavaScript)")
                problemes += 1
            else:
                afficher(f"[OK] {cookie.name} : HttpOnly présent")
    if not trouve:
        afficher("[OK] Aucun cookie envoyé")
    return problemes
