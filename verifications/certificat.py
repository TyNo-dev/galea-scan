import socket
import ssl
import time
from urllib.parse import urlparse

from rapport import ok, probleme, titre

# En dessous de ce nombre de jours, on prévient que le certificat expire bientôt
JOURS_ALERTE = 30


def jours_restants(date_expiration):
    """Nombre de jours avant la date d'expiration du certificat (ex : 'Jun  1 12:00:00 2027 GMT')."""
    expiration = ssl.cert_time_to_seconds(date_expiration)   # date -> secondes depuis 1970
    return int((expiration - time.time()) / 86400)          # 86400 secondes = 1 jour


def verifier_certificat(url):
    """Vérifie que le certificat SSL est valide et regarde quand il expire."""
    titre("Certificat SSL")
    hote = urlparse(url).hostname
    port = urlparse(url).port or 443

    # Le contexte par défaut vérifie le certificat comme un navigateur (autorité reconnue, bon nom de domaine, dates)
    contexte = ssl.create_default_context()
    try:
        with socket.create_connection((hote, port), timeout=5) as connexion:
            with contexte.wrap_socket(connexion, server_hostname=hote) as connexion_ssl:
                certificat = connexion_ssl.getpeercert()
    except ssl.SSLCertVerificationError as erreur:
        # Certificat expiré, auto-signé, ou pour un autre nom de domaine
        probleme(
            "critique",
            f"Certificat SSL invalide : {erreur.verify_message} (les navigateurs affichent une alerte de sécurité)",
            "Installe un certificat reconnu et valide pour ce nom de domaine, par exemple avec Let's Encrypt (Certbot), "
            "et active son renouvellement automatique",
            "ST",   # Spoofing (usurpation d'identité du site) + Tampering
        )
        return
    except OSError:
        # Connexion impossible : pas la peine d'aller plus loin
        return

    jours = jours_restants(certificat["notAfter"])
    if jours < JOURS_ALERTE:
        probleme(
            "moyen",
            f"Le certificat SSL expire dans {jours} jours ({certificat['notAfter']})",
            "Renouvelle le certificat dès maintenant et active le renouvellement automatique (Certbot : certbot renew)",
            "ST",   # un certificat expiré ouvre la porte à l'usurpation (Spoofing) et à l'interception (Tampering)
        )
    else:
        ok(f"Certificat SSL valide, expire dans {jours} jours ({certificat['notAfter']})")
