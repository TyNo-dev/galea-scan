import sys
import requests

# En-têtes de sécurité à vérifier, avec leur rôle
ENTETES_SECURITE = {
    "Strict-Transport-Security": "force l'utilisation du HTTPS",
    "Content-Security-Policy": "limite les scripts autorisés (protège contre les XSS)",
    "X-Frame-Options": "empêche d'afficher le site dans une iframe (clickjacking)",
    "X-Content-Type-Options": "empêche le navigateur de deviner le type des fichiers",
}


def verifier_https(url):
    print("--- HTTPS ---")
    if url.startswith("https://"):
        print("[OK] Le site utilise HTTPS")
    else:
        print("[!] Le site n'utilise pas HTTPS")


def verifier_entetes(reponse):
    print("\n--- En-têtes de sécurité ---")
    for entete, role in ENTETES_SECURITE.items():
        if entete in reponse.headers:
            print(f"[OK] {entete}")
        else:
            print(f"[!] {entete} manquant : {role}")

def verifier_serveur(reponse):
    print("\n--- Informations serveur ---")
    for entete in ["Server", "X-Powered-By"]:
        if entete in reponse.headers:
            valeur = reponse.headers[entete]
            if any(c.isdigit() for c in valeur):
                print(f"[!] {entete} affiche une version : {valeur}")
            else:
                print(f"[OK] {entete} : {valeur} (pas de version)")
        else:
            print(f"[OK] {entete} absent")


def verifier_cookies(reponse):
    print("\n--- Cookies ---")
    if not reponse.cookies:
        print("[OK] Aucun cookie envoyé")
        return
    for cookie in reponse.cookies:
        if not cookie.secure:
            print(f"[!] {cookie.name} : attribut Secure manquant (envoyé aussi en HTTP)")
        else:
            print(f"[OK] {cookie.name} : Secure présent")
        if not cookie.has_nonstandard_attr("HttpOnly"):
            print(f"[!] {cookie.name} : attribut HttpOnly manquant (lisible par JavaScript)")
        else:
            print(f"[OK] {cookie.name} : HttpOnly présent")


def main():
    # On vérifie qu'une URL a bien été donnée
    if len(sys.argv) != 2:
        print("Utilisation : python galea.py https://monsite.fr")
        return

    url = sys.argv[1]
    print(f"Analyse de {url}\n")

    # On envoie la requête au site
    try:
        reponse = requests.get(url, timeout=10)
    except requests.RequestException as erreur:
        print(f"Impossible de joindre le site : {erreur}")
        return

    print(f"Code de réponse : {reponse.status_code}\n")

    # reponse.url = l'adresse finale, après d'éventuelles redirections
    verifier_https(reponse.url)
    verifier_entetes(reponse)
    verifier_serveur(reponse)
    verifier_cookies(reponse)


if __name__ == "__main__":
    main()