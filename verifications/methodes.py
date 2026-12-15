import requests

from rapport import ok, probleme, titre
from verifications import http

# Méthodes qui permettent de modifier ou supprimer des fichiers sur le serveur
METHODES_DANGEREUSES = ["PUT", "DELETE", "CONNECT"]


def verifier_methodes(url):
    """Regarde les méthodes HTTP annoncées par le serveur et teste TRACE.
    On n'envoie jamais PUT ni DELETE : on se contente de lire ce que le serveur annonce."""
    titre("Méthodes HTTP")

    # 1. OPTIONS : le serveur liste les méthodes acceptées dans l'en-tête Allow
    try:
        r = http.requete("OPTIONS", url, timeout=5)
        allow = r.headers.get("Allow", "")
    except requests.RequestException:
        allow = ""

    methodes = [m.strip().upper() for m in allow.split(",") if m.strip()]
    dangereuses = [m for m in METHODES_DANGEREUSES if m in methodes]
    if dangereuses:
        probleme(
            "moyen",
            f"Le serveur annonce les méthodes {', '.join(dangereuses)} (Allow : {allow})",
            "Si le site n'en a pas besoin, limite les méthodes (Apache : <LimitExcept GET POST HEAD> Require all denied </LimitExcept>)",
            "T",    # PUT/DELETE permettent de modifier ou supprimer des ressources (Tampering)
        )
    elif methodes:
        ok(f"Méthodes annoncées : {allow}")
    else:
        ok("Le serveur ne liste pas ses méthodes (pas d'en-tête Allow)")

    # 2. TRACE : si activé, le serveur renvoie la requête telle quelle (attaque Cross-Site Tracing)
    try:
        r = http.requete("TRACE", url, timeout=5)
        trace_actif = r.status_code == 200 and r.text.startswith("TRACE")
    except requests.RequestException:
        trace_actif = False

    if trace_actif:
        probleme(
            "moyen",
            "La méthode TRACE est activée : le serveur renvoie la requête reçue, en-têtes compris",
            "Apache : ajoute TraceEnable Off dans httpd.conf",
            "SI",   # Cross-Site Tracing : vol de cookies/identifiants (Spoofing + Information disclosure)
        )
    else:
        ok("TRACE désactivé")
