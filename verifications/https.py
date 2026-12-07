from rapport import afficher, titre


def verifier_https(url):
    titre("HTTPS")
    if url.startswith("https://"):
        afficher("[OK] Le site utilise HTTPS")
        return 0
    else:
        afficher("[!] Le site n'utilise pas HTTPS")
        return 1
