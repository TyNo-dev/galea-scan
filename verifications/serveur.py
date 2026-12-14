from rapport import ok, probleme, titre

# Conseil pour masquer la version, selon l'en-tête
CONSEILS = {
    "Server": "Apache : mets ServerTokens Prod et ServerSignature Off dans httpd.conf (Nginx : server_tokens off;)",
    "X-Powered-By": "PHP : mets expose_php = Off dans php.ini",
}


def verifier_serveur(reponse):
    titre("Informations serveur")
    problemes = 0
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                probleme(
                    f"{entete} affiche une version : {valeur} (aide un attaquant à chercher des failles connues)",
                    CONSEILS[entete],
                )
                problemes += 1
            else:
                ok(f"{entete} : {valeur} (pas de version)")
        else:
            ok(f"{entete} absent")
    return problemes
