from rapport import afficher, titre


def verifier_serveur(reponse):
    titre("Informations serveur")
    problemes = 0
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                afficher(f"[!] {entete} affiche une version : {valeur}")
                problemes += 1
            else:
                afficher(f"[OK] {entete} : {valeur} (pas de version)")
        else:
            afficher(f"[OK] {entete} absent")
    return problemes
