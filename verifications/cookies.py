from rapport import ok, probleme, titre


def a_httponly(cookie):
    """Vrai si le cookie a l'attribut HttpOnly, quelle que soit la casse (HttpOnly, httponly...)."""
    # Python range les attributs non standards (comme HttpOnly) dans cookie._rest, avec la casse d'origine
    return any(nom.lower() == "httponly" for nom in cookie._rest)


def verifier_cookies(reponse):
    titre("Cookies")
    trouve = False
    # On regarde aussi les réponses intermédiaires (redirections)
    toutes_les_reponses = reponse.history + [reponse]
    # Un même cookie peut apparaître dans plusieurs réponses (redirection + page finale) :
    # on ne garde que le premier de chaque nom, pour ne pas le pénaliser deux fois dans le score.
    deja_vus = set()
    for r in toutes_les_reponses:
        for cookie in r.cookies:
            if cookie.name in deja_vus:
                continue
            deja_vus.add(cookie.name)
            trouve = True
            if not cookie.secure:
                probleme(
                    "moyen",
                    f"{cookie.name} : attribut Secure manquant (le cookie peut être envoyé en clair, en HTTP)",
                    f"Ajoute l'attribut Secure au cookie {cookie.name} (PHP : session.cookie_secure = 1 dans php.ini, "
                    "ou 'secure' => true dans setcookie). Le site doit être en HTTPS.",
                    "S",    # vol du cookie de session -> usurpation d'identité (Spoofing)
                )
            else:
                ok(f"{cookie.name} : Secure présent")
            if not a_httponly(cookie):
                probleme(
                    "moyen",
                    f"{cookie.name} : attribut HttpOnly manquant (lisible par JavaScript, donc volable par une XSS)",
                    f"Ajoute l'attribut HttpOnly au cookie {cookie.name} (PHP : session.cookie_httponly = 1 dans php.ini, "
                    "ou 'httponly' => true dans setcookie)",
                    "S",    # vol du cookie de session -> usurpation d'identité (Spoofing)
                )
            else:
                ok(f"{cookie.name} : HttpOnly présent")
    if not trouve:
        ok("Aucun cookie envoyé")
