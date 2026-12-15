from rapport import ok, probleme, titre


def verifier_https(url):
    titre("HTTPS")
    if url.startswith("https://"):
        ok("Le site utilise HTTPS")
    else:
        probleme(
            "eleve",
            "Le site n'utilise pas HTTPS : les échanges (mots de passe, cookies) circulent en clair",
            "Installe un certificat SSL gratuit avec Let's Encrypt (Certbot), puis redirige tout le trafic HTTP vers HTTPS",
            "TI",   # Tampering (données modifiables en transit) + Information disclosure (lues en clair)
        )
