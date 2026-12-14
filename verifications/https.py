from rapport import afficher, conseil, titre


def verifier_https(url):
    titre("HTTPS")
    if url.startswith("https://"):
        afficher("[OK] Le site utilise HTTPS")
        return 0
    else:
        afficher("[!] Le site n'utilise pas HTTPS")
        conseil("Installe un certificat SSL gratuit avec Let's Encrypt (Certbot)")
        return 1
