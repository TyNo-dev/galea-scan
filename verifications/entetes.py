from rapport import ok, probleme, titre

# En-têtes de sécurité à vérifier : (gravité, rôle, conseil de correction, catégories STRIDE)
# Les conseils donnent la ligne à ajouter dans la configuration Apache ou dans .htaccess (module mod_headers)
ENTETES_SECURITE = {
    "Strict-Transport-Security": (
        "faible",
        "force l'utilisation du HTTPS",
        'Une fois HTTPS en place, ajoute : Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"',
        "TI",
    ),
    "Content-Security-Policy": (
        "moyen",
        "limite les scripts autorisés (protège contre les XSS)",
        "Ajoute : Header set Content-Security-Policy \"default-src 'self'\" puis autorise au cas par cas les sources externes utiles",
        "ST",
    ),
    "X-Frame-Options": (
        "faible",
        "empêche d'afficher le site dans une iframe (clickjacking)",
        'Ajoute : Header always set X-Frame-Options "DENY"',
        "T",
    ),
    "X-Content-Type-Options": (
        "faible",
        "empêche le navigateur de deviner le type des fichiers",
        'Ajoute : Header always set X-Content-Type-Options "nosniff"',
        "T",
    ),
}


def verifier_entetes(reponse):
    titre("En-têtes de sécurité")
    for entete, (gravite, role, conseil, stride) in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            ok(entete)
        else:
            probleme(gravite, f"{entete} manquant : {role}", conseil, stride)
