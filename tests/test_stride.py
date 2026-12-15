"""Tests de la classification STRIDE et de son comptage.
Aucune vraie requête réseau : on simule les réponses ou on appelle directement probleme()."""
import rapport
from rapport import compter_stride, probleme, titre
from verifications.entetes import verifier_entetes
from verifications.https import verifier_https


def gravite_de(message_debut):
    """Renvoie le premier résultat dont le message commence par message_debut."""
    for r in rapport.RESULTATS:
        if r["message"].startswith(message_debut):
            return r
    return None


# --- Classification : chaque vérification pose la bonne catégorie ---

def test_https_absent_est_tampering_et_information():
    verifier_https("http://test.local/")
    resultat = gravite_de("Le site n'utilise pas HTTPS")
    assert resultat is not None
    assert resultat["stride"] == "TI"


def test_csp_manquant_est_spoofing_et_tampering(reponse):
    # Réponse sans aucun en-tête de sécurité
    verifier_entetes(reponse(headers={}))
    resultat = gravite_de("Content-Security-Policy manquant")
    assert resultat["stride"] == "ST"


def test_xcontenttype_manquant_est_tampering(reponse):
    verifier_entetes(reponse(headers={}))
    resultat = gravite_de("X-Content-Type-Options manquant")
    assert resultat["stride"] == "T"


# --- Comptage : un problème à plusieurs lettres compte dans chacune ---

def test_comptage_additionne_chaque_lettre():
    titre("Section de test")
    probleme("critique", "Problème A", "conseil", "ITE")   # I, T, E
    probleme("moyen", "Problème B", "conseil", "T")        # T
    comptes = compter_stride()
    assert comptes["I"] == 1
    assert comptes["T"] == 2      # présent dans les deux problèmes
    assert comptes["E"] == 1
    assert comptes["S"] == 0


def test_info_sans_stride_ne_compte_pas():
    titre("Section de test")
    rapport.info("Simple information")   # pas de catégorie STRIDE
    comptes = compter_stride()
    assert all(nombre == 0 for nombre in comptes.values())


def test_r_et_d_restent_a_zero():
    titre("Section de test")
    # On pose un problème de chaque autre catégorie
    probleme("moyen", "Un problème", "conseil", "STIE")
    comptes = compter_stride()
    assert comptes["R"] == 0
    assert comptes["D"] == 0
