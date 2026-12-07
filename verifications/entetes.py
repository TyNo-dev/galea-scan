from rapport import afficher, titre

# En-têtes de sécurité à vérifier, avec leur rôle
ENTETES_SECURITE = {
    "Strict-Transport-Security": "force l'utilisation du HTTPS",
    "Content-Security-Policy": "limite les scripts autorisés (protège contre les XSS)",
    "X-Frame-Options": "empêche d'afficher le site dans une iframe (clickjacking)",
    "X-Content-Type-Options": "empêche le navigateur de deviner le type des fichiers",
}


def verifier_entetes(reponse):
    titre("En-têtes de sécurité")
    problemes = 0
    for entete, role in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            afficher(f"[OK] {entete}")
        else:
            afficher(f"[!] {entete} manquant : {role}")
            problemes += 1
    return problemes
