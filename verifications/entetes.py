from rapport import ok, probleme, titre

# En-têtes de sécurité à vérifier : (rôle, conseil de correction)
# Les conseils donnent la ligne à ajouter dans la configuration Apache ou dans .htaccess (module mod_headers)
ENTETES_SECURITE = {
    "Strict-Transport-Security": (
        "force l'utilisation du HTTPS",
        'Une fois HTTPS en place, ajoute : Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"',
    ),
    "Content-Security-Policy": (
        "limite les scripts autorisés (protège contre les XSS)",
        "Ajoute : Header set Content-Security-Policy \"default-src 'self'\" puis autorise au cas par cas les sources externes utiles",
    ),
    "X-Frame-Options": (
        "empêche d'afficher le site dans une iframe (clickjacking)",
        'Ajoute : Header always set X-Frame-Options "DENY"',
    ),
    "X-Content-Type-Options": (
        "empêche le navigateur de deviner le type des fichiers",
        'Ajoute : Header always set X-Content-Type-Options "nosniff"',
    ),
}


def verifier_entetes(reponse):
    titre("En-têtes de sécurité")
    problemes = 0
    for entete, (role, conseil) in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            ok(entete)
        else:
            probleme(f"{entete} manquant : {role}", conseil)
            problemes += 1
    return problemes
