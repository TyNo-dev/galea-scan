import os
from datetime import datetime
from urllib.parse import urlparse

# Tous les résultats du scan, remplis au fur et à mesure.
# Chaque résultat est un dictionnaire, par exemple :
# {"section": "Cookies", "type": "probleme", "message": "...", "conseil": "..."}
RESULTATS = []

# Section en cours (modifiée par titre())
section_courante = ""


def titre(texte):
    """Commence une nouvelle section du scan."""
    global section_courante
    section_courante = texte
    print(f"\n--- {texte} ---")


def ok(message):
    """Enregistre un point positif."""
    print(f"[OK] {message}")
    RESULTATS.append({"section": section_courante, "type": "ok", "message": message})


def probleme(message, conseil):
    """Enregistre un problème, avec le conseil pour le corriger."""
    print(f"[!] {message}")
    print(f"    → {conseil}")
    RESULTATS.append({"section": section_courante, "type": "probleme", "message": message, "conseil": conseil})


def info(message):
    """Enregistre une simple information (ni bien ni mal)."""
    print(f"[i] {message}")
    RESULTATS.append({"section": section_courante, "type": "info", "message": message})


def enregistrer_rapport(url, score):
    """Écrit le rapport Markdown dans le dossier rapports/."""
    os.makedirs("rapports", exist_ok=True)
    site = urlparse(url).netloc.replace(":", "_")
    date = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = os.path.join("rapports", f"rapport_{site}_{date}.md")

    lignes = [
        "# Rapport de sécurité Galea\n",
        f"- **Site analysé** : {url}",
        f"- **Date** : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"- **Score** : **{score}/100**",
    ]

    section = None
    for resultat in RESULTATS:
        # Nouveau titre quand on change de section
        if resultat["section"] != section:
            section = resultat["section"]
            lignes.append(f"\n## {section}\n")

        if resultat["type"] == "ok":
            lignes.append(f"- ✅ {resultat['message']}")
        elif resultat["type"] == "info":
            lignes.append(f"- ℹ️ {resultat['message']}")
        else:
            lignes.append(f"- ⚠️ {resultat['message']}")
            lignes.append(f"  - 💡 **Correction** : {resultat['conseil']}")

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")

    print(f"\nRapport enregistré : {chemin}")
