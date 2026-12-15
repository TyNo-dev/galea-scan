from rapport import ok, probleme, titre
from verifications.entrees import decrire, envoyer, trouver_entrees

# Morceaux de messages d'erreur SQL, en minuscules, pour les bases de données courantes
ERREURS_SQL = [
    "you have an error in your sql syntax",                 # MySQL / MariaDB
    "warning: mysql",                                       # anciennes fonctions PHP mysql_*
    "mysqli_",                                              # PHP mysqli
    "sqlstate[",                                            # PHP PDO (toutes les bases)
    "unclosed quotation mark after the character string",  # SQL Server
    "quoted string not properly terminated",                # Oracle
    "ora-01756",                                            # Oracle
    "pg_query()",                                           # PostgreSQL (PHP)
    "unterminated quoted string",                           # PostgreSQL
    "unrecognized token",                                   # SQLite
    "sqlite3.operationalerror",                             # SQLite (Python)
]


def erreur_sql(texte):
    """Renvoie le message d'erreur SQL trouvé dans le texte, ou None."""
    texte = texte.lower()
    for erreur in ERREURS_SQL:
        if erreur in texte:
            return erreur
    return None


def verifier_sqli(reponse, inclure_post=False):
    """Injection SQL, approche par erreurs uniquement : on ajoute une apostrophe à chaque champ
    et on regarde si le serveur renvoie un message d'erreur SQL. Aucune donnée n'est extraite."""
    titre("Test actif : injection SQL")
    entrees = trouver_entrees(reponse.url, reponse.text, inclure_post)
    if not entrees:
        ok("Aucun paramètre ni formulaire à tester sur cette page")
        return

    trouvees = 0
    testes = 0
    for entree in entrees:
        # Réponse normale, avec les valeurs d'origine : si elle contient déjà une erreur SQL,
        # cette erreur ne vient pas de notre test (évite les faux positifs)
        erreur_avant = erreur_sql(envoyer(entree))

        for champ in entree["champs"]:
            # Une apostrophe en trop casse une requête SQL construite en collant le texte de l'utilisateur
            valeur = entree["champs"][champ] + "'"
            testes += 1
            erreur = erreur_sql(envoyer(entree, champ, valeur))
            if erreur and erreur != erreur_avant:
                probleme(
                    "critique",
                    f"Injection SQL probable : le {decrire(entree, champ)} provoque une erreur SQL (« {erreur} »)",
                    "Utilise des requêtes préparées (PDO : $pdo->prepare('SELECT ... WHERE id = ?') puis execute([$id])) "
                    "et n'affiche jamais les erreurs SQL aux visiteurs (php.ini : display_errors = Off)",
                    "ITE",  # lecture de la base (I), modification des données (T), contournement des droits (E)
                )
                trouvees += 1

    if trouvees == 0:
        ok(f"Aucune erreur SQL provoquée ({testes} champ(s) testé(s))")
