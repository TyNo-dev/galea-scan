from rapport import ok, probleme, titre

# Conseil pour masquer la version, selon l'en-tête
CONSEILS = {
    "Server": "Apache : mets ServerTokens Prod et ServerSignature Off dans httpd.conf (Nginx : server_tokens off;)",
    "X-Powered-By": "PHP : mets expose_php = Off dans php.ini",
}


def verifier_serveur(reponse):
    titre("Informations serveur")
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                probleme(
                    "faible",
                    f"{entete} affiche une version : {valeur} (aide un attaquant à chercher des failles connues)",
                    CONSEILS[entete],
                    "I",    # Information disclosure
                )
            else:
                ok(f"{entete} : {valeur} (pas de version)")
        else:
            ok(f"{entete} absent")
