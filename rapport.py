import os
from datetime import datetime
from urllib.parse import urlparse

# Niveaux de gravité, du plus grave au moins grave : (points retirés au score, étiquette, pastille)
GRAVITES = {
    "critique": (25, "CRITIQUE", "🔴"),
    "eleve": (15, "ÉLEVÉ", "🟠"),
    "moyen": (8, "MOYEN", "🟡"),
    "faible": (3, "FAIBLE", "🔵"),
    "info": (0, "INFO", "⚪"),
}

# Tous les résultats du scan, remplis au fur et à mesure.
# Chaque résultat est un dictionnaire, par exemple :
# {"section": "Cookies", "gravite": "moyen", "message": "...", "conseil": "..."}
# Un point positif a la gravité "ok".
RESULTATS = []

# Liens trouvés pendant le scan (crawler, pages cachées...), affichés dans la partie "Liens trouvés" du rapport.
# Chaque lien est un dictionnaire : {"adresse": "...", "origine": "...", "etat": "..."}
LIENS = []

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
    RESULTATS.append({"section": section_courante, "gravite": "ok", "message": message})


def probleme(gravite, message, conseil):
    """Enregistre un problème avec sa gravité et le conseil pour le corriger."""
    etiquette = GRAVITES[gravite][1]
    print(f"[{etiquette}] {message}")
    print(f"    → {conseil}")
    RESULTATS.append({"section": section_courante, "gravite": gravite, "message": message, "conseil": conseil})


def info(message):
    """Enregistre une simple information (gravité info, ne retire aucun point)."""
    print(f"[INFO] {message}")
    RESULTATS.append({"section": section_courante, "gravite": "info", "message": message})


def lien(adresse, origine, etat):
    """Enregistre un lien trouvé (sans doublon) pour la partie "Liens trouvés" du rapport."""
    for deja in LIENS:
        if deja["adresse"] == adresse:
            return
    LIENS.append({"adresse": adresse, "origine": origine, "etat": etat})


def calculer_score():
    """Part de 100 et retire les points de chaque problème selon sa gravité."""
    score = 100
    for resultat in RESULTATS:
        if resultat["gravite"] in GRAVITES:
            score -= GRAVITES[resultat["gravite"]][0]
    return max(score, 0)


def problemes_tries():
    """Renvoie les problèmes et infos, du plus grave au moins grave."""
    ordre = list(GRAVITES)  # ["critique", "eleve", "moyen", "faible", "info"]
    problemes = [r for r in RESULTATS if r["gravite"] != "ok"]
    return sorted(problemes, key=lambda r: ordre.index(r["gravite"]))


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

    # Résumé : nombre de problèmes par gravité
    lignes.append("\n## Résumé\n")
    lignes.append("| Gravité | Nombre |")
    lignes.append("|---|---|")
    for gravite, (points, etiquette, pastille) in GRAVITES.items():
        nombre = len([r for r in RESULTATS if r["gravite"] == gravite])
        lignes.append(f"| {pastille} {etiquette} | {nombre} |")

    # Problèmes triés du plus grave au moins grave
    lignes.append("\n## Problèmes détectés\n")
    problemes = problemes_tries()
    if not problemes:
        lignes.append("Aucun problème détecté.")
    for r in problemes:
        pastille, etiquette = GRAVITES[r["gravite"]][2], GRAVITES[r["gravite"]][1]
        lignes.append(f"- {pastille} **{etiquette}** · *{r['section']}* · {r['message']}")
        if "conseil" in r:
            lignes.append(f"  - 💡 **Correction** : {r['conseil']}")

    # Liens trouvés (pages explorées et pages cachées qui existent)
    lignes.append("\n## Liens trouvés\n")
    if not LIENS:
        lignes.append("✅ Aucun lien trouvé")
    else:
        lignes.append("| Lien | Trouvé via | État |")
        lignes.append("|---|---|---|")
        for l in LIENS:
            lignes.append(f"| [{l['adresse']}]({l['adresse']}) | {l['origine']} | {l['etat']} |")

    # Points conformes
    lignes.append("\n## Points conformes\n")
    for r in RESULTATS:
        if r["gravite"] == "ok":
            lignes.append(f"- ✅ *{r['section']}* · {r['message']}")

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")

    print(f"\nRapport enregistré : {chemin}")
