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

# Analyse rédigée par l'IA (option --ia), ajoutée au rapport si elle existe
ANALYSE_IA = None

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


# Mots dans un nom de page qui méritent un coup d'œil (zone privée, administration...)
MOTS_SENSIBLES = ["admin", "compte", "account", "mes-", "mon-", "user", "membre", "interne", "internal",
                  "prive", "private", "secret", "config", "backup", "gestion", "dashboard", "dev", "debug"]

# À partir de ce nombre de pages dans un même dossier, on les regroupe en une seule ligne
SEUIL_FAMILLE = 5


def definir_analyse_ia(texte):
    """Mémorise l'analyse de l'IA pour l'ajouter au rapport."""
    global ANALYSE_IA
    ANALYSE_IA = texte


def dossier_parent(adresse):
    """Renvoie le dossier parent d'une adresse, ou None si la page est à la racine du site.
    Ex : https://site/livres/1984 -> https://site/livres ; https://site/contact -> None"""
    morceaux = urlparse(adresse)
    segments = [s for s in morceaux.path.split("/") if s]
    if len(segments) < 2:
        return None     # page à la racine (ex : /contact) : jamais regroupée
    parent = "/".join(segments[:-1])
    return f"{morceaux.scheme}://{morceaux.netloc}/{parent}"


def est_sensible(adresse):
    """Vrai si le nom de la page contient un mot qui mérite un coup d'œil."""
    return any(mot in urlparse(adresse).path.lower() for mot in MOTS_SENSIBLES)


def calculer_score():
    """Part de 100 et retire les points de chaque problème selon sa gravité."""
    score = 100
    for resultat in RESULTATS:
        if resultat["gravite"] in GRAVITES:
            score -= GRAVITES[resultat["gravite"]][0]
    return max(score, 0)


def est_actif(section):
    """Vrai si la section vient d'un test actif (XSS, injection SQL)."""
    return section.startswith("Test actif")


def problemes_tries():
    """Renvoie les problèmes passifs (hors tests actifs), du plus grave au moins grave."""
    ordre = list(GRAVITES)  # ["critique", "eleve", "moyen", "faible", "info"]
    problemes = [r for r in RESULTATS if r["gravite"] != "ok" and not est_actif(r["section"])]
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

    # Tests actifs (XSS, injection SQL) : section à part, présente seulement si --actif a été lancé
    resultats_actifs = [r for r in RESULTATS if est_actif(r["section"])]
    if resultats_actifs:
        lignes.append("\n## Tests actifs\n")
        for r in resultats_actifs:
            if r["gravite"] == "ok":
                lignes.append(f"- ✅ *{r['section']}* · {r['message']}")
            else:
                pastille, etiquette = GRAVITES[r["gravite"]][2], GRAVITES[r["gravite"]][1]
                lignes.append(f"- {pastille} **{etiquette}** · *{r['section']}* · {r['message']}")
                if "conseil" in r:
                    lignes.append(f"  - 💡 **Correction** : {r['conseil']}")

    # Liens trouvés : on sépare les familles (beaucoup de pages d'un même dossier, souvent
    # du contenu comme des fiches produit) des pages isolées (plus susceptibles d'être cachées).
    lignes.append("\n## Liens trouvés\n")
    if not LIENS:
        lignes.append("✅ Aucun lien trouvé")
    else:
        # On range chaque lien sous son dossier parent, puis on ne garde comme "famille"
        # que les dossiers qui dépassent le seuil
        familles = {}
        for l in LIENS:
            parent = dossier_parent(l["adresse"])
            if parent:
                familles.setdefault(parent, []).append(l)
        regroupes = {p: membres for p, membres in familles.items() if len(membres) >= SEUIL_FAMILLE}

        # Les pages isolées : tout ce qui n'est pas dans une famille regroupée
        isolees = [l for l in LIENS if dossier_parent(l["adresse"]) not in regroupes]
        # On remonte les pages sensibles, puis celles trouvées hors des liens du site (vraiment cachées)
        isolees.sort(key=lambda l: (est_sensible(l["adresse"]),
                                     l["origine"] != "crawler (lien du site)"), reverse=True)

        lignes.append("### Pages isolées (à vérifier en priorité)\n")
        lignes.append("| Lien | Trouvé via | État |")
        lignes.append("|---|---|---|")
        for l in isolees:
            etoile = "⭐ " if est_sensible(l["adresse"]) else ""
            lignes.append(f"| {etoile}[{l['adresse']}]({l['adresse']}) | {l['origine']} | {l['etat']} |")

        if regroupes:
            lignes.append("\n### Familles de pages (même modèle, souvent du contenu)\n")
            lignes.append("| Dossier | Pages | Exemple |")
            lignes.append("|---|---|---|")
            for parent, membres in sorted(regroupes.items(), key=lambda x: len(x[1]), reverse=True):
                exemple = membres[0]["adresse"]
                lignes.append(f"| {parent}/* | {len(membres)} | [{exemple}]({exemple}) |")

    # Analyse rédigée par l'IA (option --ia)
    if ANALYSE_IA:
        lignes.append("\n# Analyse IA\n")
        lignes.append(ANALYSE_IA)

    # Points conformes
    lignes.append("\n## Points conformes\n")
    for r in RESULTATS:
        if r["gravite"] == "ok" and not est_actif(r["section"]):
            lignes.append(f"- ✅ *{r['section']}* · {r['message']}")

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")

    print(f"\nRapport enregistré : {chemin}")
