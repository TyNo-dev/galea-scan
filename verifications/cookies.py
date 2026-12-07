from rapport import afficher, titre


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
            if not cookie.has_nonstandard_attr("HttpOnly"):
                afficher(f"[!] {cookie.name} : attribut HttpOnly manquant (lisible par JavaScript)")
                problemes += 1
            else:
                afficher(f"[OK] {cookie.name} : HttpOnly présent")
    if not trouve:
        afficher("[OK] Aucun cookie envoyé")
    return problemes
