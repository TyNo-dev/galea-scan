import os
from datetime import datetime
from urllib.parse import urlparse

# Lignes du rapport Markdown, remplies au fur et à mesure du scan
RAPPORT = []


def afficher(texte):
    """Affiche une ligne dans le terminal et l'ajoute au rapport."""
    print(texte)
    ligne = texte.replace("[OK]", "- ✅").replace("[!]", "- ⚠️").replace("[i]", "- ℹ️")
    RAPPORT.append(ligne)

def conseil(texte):
    """Affiche un conseil de correction sous un problème."""
    print(f"    → {texte}")
    RAPPORT.append(f"  -  {texte}")

def titre(texte):
    """Affiche un titre de section dans le terminal et dans le rapport."""
    print(f"\n--- {texte} ---")
    RAPPORT.append(f"\n## {texte}\n")


def enregistrer_rapport(url, score):
    """Écrit le rapport dans le dossier rapports/."""
    os.makedirs("rapports", exist_ok=True)
    site = urlparse(url).netloc.replace(":", "_")
    date = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = os.path.join("rapports", f"rapport_{site}_{date}.md")

    entete = [
        "# Rapport de sécurité Galea\n",
        f"- **Site analysé** : {url}",
        f"- **Date** : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"- **Score** : **{score}/100**",
    ]

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(entete + RAPPORT) + "\n")

    print(f"\nRapport enregistré : {chemin}")
