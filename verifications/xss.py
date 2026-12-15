import secrets

from rapport import ok, probleme, titre
from verifications.entrees import decrire, envoyer, trouver_entrees


def verifier_xss(reponse, inclure_post=False):
    """XSS réfléchie : on envoie un marqueur inoffensif dans chaque champ et on regarde
    s'il revient dans la page sans être échappé."""
    titre("Test actif : XSS réfléchie")
    entrees = trouver_entrees(reponse.url, reponse.text, inclure_post)
    if not entrees:
        ok("Aucun paramètre ni formulaire à tester sur cette page")
        return

    trouvees = 0
    testes = 0
    for entree in entrees:
        for champ in entree["champs"]:
            # Marqueur unique et inoffensif : une fausse balise <galea>, aucun script n'est exécuté.
            # S'il revient tel quel, le site insère nos données dans la page sans les échapper.
            # S'il est échappé, il revient sous la forme &lt;galea&gt; et ne correspond plus.
            marqueur = f"galea{secrets.token_hex(3)}<galea>"
            testes += 1
            if marqueur in envoyer(entree, champ, marqueur):
                probleme(
                    "eleve",
                    f"XSS réfléchie : le {decrire(entree, champ)} est renvoyé dans la page sans échappement",
                    "Échappe toute donnée affichée (PHP : htmlspecialchars($valeur, ENT_QUOTES, 'UTF-8')) "
                    "et ajoute une Content-Security-Policy",
                    "ST",   # exécution de script dans le navigateur de la victime (Spoofing + Tampering)
                )
                trouvees += 1

    if trouvees == 0:
        ok(f"Aucune XSS réfléchie trouvée ({testes} champ(s) testé(s))")
