import html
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

# Modèle de menaces STRIDE : chaque lettre = un type de menace et la propriété de sécurité qu'il casse.
# Chaque problème détecté porte une ou plusieurs de ces lettres (voir le paramètre "stride" de probleme()).
STRIDE_NOMS = {
    "S": ("Spoofing", "Authentification"),
    "T": ("Tampering", "Intégrité"),
    "R": ("Repudiation", "Non-répudiation"),
    "I": ("Information disclosure", "Confidentialité"),
    "D": ("Denial of service", "Disponibilité"),
    "E": ("Elevation of privilege", "Autorisation"),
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


def probleme(gravite, message, conseil, stride=""):
    """Enregistre un problème avec sa gravité, le conseil pour le corriger et sa/ses catégorie(s) STRIDE.
    stride est une chaîne de lettres, ex. "TI" (Tampering + Information disclosure) ou "" (sans catégorie)."""
    etiquette = GRAVITES[gravite][1]
    categories = f" [{','.join(stride)}]" if stride else ""     # ex : " [T,I]"
    print(f"[{etiquette}]{categories} {message}")
    print(f"    → {conseil}")
    RESULTATS.append({"section": section_courante, "gravite": gravite, "message": message,
                      "conseil": conseil, "stride": stride})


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


def compter_stride():
    """Compte le nombre de problèmes pour chaque catégorie STRIDE.
    Un problème portant plusieurs lettres (ex. "ITE") est compté dans chacune."""
    comptes = {lettre: 0 for lettre in STRIDE_NOMS}
    for resultat in RESULTATS:
        for lettre in resultat.get("stride", ""):
            if lettre in comptes:
                comptes[lettre] += 1
    return comptes


def est_actif(section):
    """Vrai si la section vient d'un test actif (XSS, injection SQL)."""
    return section.startswith("Test actif")


def problemes_tries():
    """Renvoie les problèmes passifs (hors tests actifs), du plus grave au moins grave."""
    ordre = list(GRAVITES)  # ["critique", "eleve", "moyen", "faible", "info"]
    problemes = [r for r in RESULTATS if r["gravite"] != "ok" and not est_actif(r["section"])]
    return sorted(problemes, key=lambda r: ordre.index(r["gravite"]))


def trier_liens():
    """Sépare les liens trouvés en deux listes :
    - isolees : les pages seules, triées (sensibles et vraiment cachées en premier)
    - regroupes : liste de (dossier, membres) pour les dossiers qui dépassent le seuil
    Utilisé par le rapport Markdown et le rapport HTML."""
    familles = {}
    for l in LIENS:
        parent = dossier_parent(l["adresse"])
        if parent:
            familles.setdefault(parent, []).append(l)
    regroupes = {p: membres for p, membres in familles.items() if len(membres) >= SEUIL_FAMILLE}

    isolees = [l for l in LIENS if dossier_parent(l["adresse"]) not in regroupes]
    isolees.sort(key=lambda l: (est_sensible(l["adresse"]),
                                l["origine"] != "crawler (lien du site)"), reverse=True)

    regroupes_tries = sorted(regroupes.items(), key=lambda x: len(x[1]), reverse=True)
    return isolees, regroupes_tries


def echapper_md(texte):
    """Neutralise les caractères qui cassent un tableau Markdown (venant du site analysé) :
    le « | » séparerait les colonnes et un retour à la ligne couperait la ligne."""
    return str(texte).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


def couleur_score(score):
    """Couleur du score selon la note : vert (bon), orange (moyen), rouge (mauvais)."""
    if score >= 80:
        return "#2e7d32"    # vert
    if score >= 50:
        return "#ef6c00"    # orange
    return "#c62828"        # rouge


def enregistrer_rapport(url, score):
    """Écrit le rapport Markdown dans le dossier rapports/."""
    os.makedirs("rapports", exist_ok=True)
    site = urlparse(url).netloc.replace(":", "_")
    date = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = os.path.join("rapports", f"rapport_{site}_{date}.md")

    # Résultats des tests actifs : comptés dans le Résumé et le score, mais affichés dans leur propre section
    resultats_actifs = [r for r in RESULTATS if est_actif(r["section"])]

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
    if resultats_actifs:
        lignes.append("\n*Les tests actifs sont comptés dans ce tableau et le score ; ils sont détaillés "
                      "dans la section « Tests actifs » plus bas.*")

    # Problèmes triés du plus grave au moins grave (hors tests actifs, qui ont leur propre section)
    lignes.append("\n## Problèmes détectés\n")
    problemes = problemes_tries()
    if not problemes:
        if resultats_actifs:
            lignes.append("Aucun problème passif détecté (voir la section « Tests actifs » ci-dessous).")
        else:
            lignes.append("Aucun problème détecté.")
    for r in problemes:
        pastille, etiquette = GRAVITES[r["gravite"]][2], GRAVITES[r["gravite"]][1]
        cats = f"`[{','.join(r['stride'])}]` · " if r.get("stride") else ""
        lignes.append(f"- {pastille} **{etiquette}** · {cats}*{r['section']}* · {r['message']}")
        if "conseil" in r:
            lignes.append(f"  - 💡 **Correction** : {r['conseil']}")

    # Tests actifs (XSS, injection SQL) : section à part, présente seulement si --actif a été lancé
    if resultats_actifs:
        lignes.append("\n## Tests actifs\n")
        for r in resultats_actifs:
            if r["gravite"] == "ok":
                lignes.append(f"- ✅ *{r['section']}* · {r['message']}")
            else:
                pastille, etiquette = GRAVITES[r["gravite"]][2], GRAVITES[r["gravite"]][1]
                cats = f"`[{','.join(r['stride'])}]` · " if r.get("stride") else ""
                lignes.append(f"- {pastille} **{etiquette}** · {cats}*{r['section']}* · {r['message']}")
                if "conseil" in r:
                    lignes.append(f"  - 💡 **Correction** : {r['conseil']}")

    # Liens trouvés : on sépare les familles (beaucoup de pages d'un même dossier, souvent
    # du contenu comme des fiches produit) des pages isolées (plus susceptibles d'être cachées).
    lignes.append("\n## Liens trouvés\n")
    if not LIENS:
        lignes.append("✅ Aucun lien trouvé")
    else:
        isolees, regroupes = trier_liens()

        lignes.append("### Pages isolées (à vérifier en priorité)\n")
        lignes.append("| Lien | Trouvé via | État |")
        lignes.append("|---|---|---|")
        for l in isolees:
            etoile = "⭐ " if est_sensible(l["adresse"]) else ""
            adr = echapper_md(l["adresse"])
            lignes.append(f"| {etoile}[{adr}]({adr}) | {echapper_md(l['origine'])} | {echapper_md(l['etat'])} |")

        if regroupes:
            lignes.append("\n### Familles de pages (même modèle, souvent du contenu)\n")
            lignes.append("| Dossier | Pages | Exemple |")
            lignes.append("|---|---|---|")
            for parent, membres in regroupes:
                exemple = echapper_md(membres[0]["adresse"])
                lignes.append(f"| {echapper_md(parent)}/* | {len(membres)} | [{exemple}]({exemple}) |")

    # Analyse rédigée par l'IA (option --ia)
    if ANALYSE_IA:
        lignes.append("\n# Analyse IA\n")
        lignes.append(ANALYSE_IA)

    # Points conformes
    lignes.append("\n## Points conformes\n")
    for r in RESULTATS:
        if r["gravite"] == "ok" and not est_actif(r["section"]):
            lignes.append(f"- ✅ *{r['section']}* · {r['message']}")

    # Synthèse STRIDE : nombre de problèmes par catégorie de menace
    lignes.append("\n## Synthèse STRIDE\n")
    comptes = compter_stride()
    lignes.append("| Catégorie | Propriété de sécurité | Problèmes |")
    lignes.append("|---|---|---|")
    for lettre, (nom, propriete) in STRIDE_NOMS.items():
        nombre = "non couvert" if lettre in ("R", "D") else comptes[lettre]
        lignes.append(f"| **{lettre}** — {nom} | {propriete} | {nombre} |")
    lignes.append("\n*R (répudiation) et D (déni de service) ne sont pas couverts : "
                  "un scanner externe ne peut pas les vérifier.*")

    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")

    print(f"\nRapport enregistré : {chemin}")


# --- Rapport HTML (option --html) ---

# Modèle de page HTML : le CSS est intégré, pas de bibliothèque externe
GABARIT_HTML = """<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Rapport Galea - {site}</title>
<style>
body {{ font-family: Arial, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; color: #222; }}
h1 {{ border-bottom: 2px solid #ddd; padding-bottom: .3rem; }}
h2 {{ margin-top: 2rem; }}
.score {{ font-size: 3rem; font-weight: bold; color: {couleur}; }}
.meta {{ color: #666; }}
table {{ border-collapse: collapse; width: 100%; margin-top: .5rem; }}
th, td {{ border: 1px solid #ddd; padding: .5rem; text-align: left; vertical-align: top; }}
th {{ background: #f5f5f5; }}
.badge {{ color: #fff; padding: .1rem .5rem; border-radius: .3rem; font-size: .85rem; white-space: nowrap; }}
.conseil {{ color: #555; font-size: .9rem; }}
.ia {{ background: #f5f8ff; border-left: 4px solid #3b6fd4; padding: .5rem 1rem; white-space: pre-wrap; }}
</style>
</head>
<body>
<h1>Rapport de sécurité Galea</h1>
<p class="meta">Site analysé : <a href="{url}">{url}</a><br>Date : {date}</p>
<p>Score de sécurité : <span class="score">{score}/100</span></p>
{corps}
</body>
</html>
"""

# Couleur de fond du badge selon la gravité
COULEURS_BADGE = {
    "critique": "#c62828", "eleve": "#ef6c00", "moyen": "#f9a825",
    "faible": "#1565c0", "info": "#757575",
}


def badge(gravite):
    """Petit rectangle coloré avec l'étiquette de la gravité (ex : CRITIQUE)."""
    etiquette = GRAVITES[gravite][1]
    return f'<span class="badge" style="background:{COULEURS_BADGE[gravite]}">{etiquette}</span>'


def ligne_probleme_html(r):
    """Une ligne de tableau HTML pour un problème (ou un point OK dans les tests actifs).
    Colonnes : gravité, catégories STRIDE, section, problème + correction."""
    e = html.escape
    cats = ",".join(r.get("stride", ""))    # lettres STRIDE, ex : "I,T,E"
    if r["gravite"] == "ok":
        return f"<tr><td>✅</td><td></td><td>{e(r['section'])}</td><td>{e(r['message'])}</td></tr>"
    conseil = e(r["conseil"]) if "conseil" in r else ""
    return (f"<tr><td>{badge(r['gravite'])}</td><td>{cats}</td><td>{e(r['section'])}</td>"
            f"<td>{e(r['message'])}<br><span class=\"conseil\">💡 {conseil}</span></td></tr>")


def enregistrer_html(url, score):
    """Écrit le rapport au format HTML dans le dossier rapports/.
    Tout texte venant du site est échappé (html.escape) : le rapport ne doit pas être
    lui-même vulnérable à une injection de code (XSS)."""
    e = html.escape
    os.makedirs("rapports", exist_ok=True)
    site = urlparse(url).netloc.replace(":", "_")
    date = datetime.now().strftime("%Y-%m-%d_%H-%M")
    chemin = os.path.join("rapports", f"rapport_{site}_{date}.html")

    corps = []

    # Résultats des tests actifs : comptés dans le Résumé et le score, mais affichés dans leur propre section
    resultats_actifs = [r for r in RESULTATS if est_actif(r["section"])]

    # Résumé
    corps.append("<h2>Résumé</h2><table><tr><th>Gravité</th><th>Nombre</th></tr>")
    for gravite, (points, etiquette, pastille) in GRAVITES.items():
        nombre = len([r for r in RESULTATS if r["gravite"] == gravite])
        corps.append(f"<tr><td>{badge(gravite)}</td><td>{nombre}</td></tr>")
    corps.append("</table>")
    if resultats_actifs:
        corps.append("<p class=\"meta\">Les tests actifs sont comptés dans ce tableau et le score ; "
                     "ils sont détaillés dans la section « Tests actifs » plus bas.</p>")

    # Problèmes détectés (hors tests actifs, qui ont leur propre section)
    corps.append("<h2>Problèmes détectés</h2>")
    problemes = problemes_tries()
    if not problemes:
        if resultats_actifs:
            corps.append("<p>Aucun problème passif détecté (voir la section « Tests actifs » ci-dessous).</p>")
        else:
            corps.append("<p>Aucun problème détecté.</p>")
    else:
        corps.append("<table><tr><th>Gravité</th><th>STRIDE</th><th>Section</th><th>Problème et correction</th></tr>")
        corps += [ligne_probleme_html(r) for r in problemes]
        corps.append("</table>")

    # Tests actifs
    if resultats_actifs:
        corps.append("<h2>Tests actifs</h2>")
        corps.append("<table><tr><th>Gravité</th><th>STRIDE</th><th>Section</th><th>Résultat</th></tr>")
        corps += [ligne_probleme_html(r) for r in resultats_actifs]
        corps.append("</table>")

    # Liens trouvés
    corps.append("<h2>Liens trouvés</h2>")
    if not LIENS:
        corps.append("<p>✅ Aucun lien trouvé</p>")
    else:
        isolees, regroupes = trier_liens()
        corps.append("<h3>Pages isolées (à vérifier en priorité)</h3>")
        corps.append("<table><tr><th>Lien</th><th>Trouvé via</th><th>État</th></tr>")
        for l in isolees:
            etoile = "⭐ " if est_sensible(l["adresse"]) else ""
            adr = e(l["adresse"])
            corps.append(f'<tr><td>{etoile}<a href="{adr}">{adr}</a></td>'
                         f"<td>{e(l['origine'])}</td><td>{e(l['etat'])}</td></tr>")
        corps.append("</table>")
        if regroupes:
            corps.append("<h3>Familles de pages (même modèle, souvent du contenu)</h3>")
            corps.append("<table><tr><th>Dossier</th><th>Pages</th><th>Exemple</th></tr>")
            for parent, membres in regroupes:
                exemple = e(membres[0]["adresse"])
                corps.append(f'<tr><td>{e(parent)}/*</td><td>{len(membres)}</td>'
                             f'<td><a href="{exemple}">{exemple}</a></td></tr>')
            corps.append("</table>")

    # Analyse IA : texte Markdown de l'IA, affiché tel quel (échappé) en conservant les retours à la ligne
    if ANALYSE_IA:
        corps.append(f'<h2>Analyse IA</h2><div class="ia">{e(ANALYSE_IA)}</div>')

    # Points conformes
    corps.append("<h2>Points conformes</h2><ul>")
    for r in RESULTATS:
        if r["gravite"] == "ok" and not est_actif(r["section"]):
            corps.append(f"<li>✅ {e(r['section'])} · {e(r['message'])}</li>")
    corps.append("</ul>")

    # Synthèse STRIDE : nombre de problèmes par catégorie de menace
    corps.append("<h2>Synthèse STRIDE</h2>")
    comptes = compter_stride()
    corps.append("<table><tr><th>Catégorie</th><th>Propriété de sécurité</th><th>Problèmes</th></tr>")
    for lettre, (nom, propriete) in STRIDE_NOMS.items():
        nombre = "non couvert" if lettre in ("R", "D") else comptes[lettre]
        corps.append(f"<tr><td><strong>{lettre}</strong> — {e(nom)}</td><td>{e(propriete)}</td><td>{nombre}</td></tr>")
    corps.append("</table>")
    corps.append('<p class="meta">R (répudiation) et D (déni de service) ne sont pas couverts : '
                 "un scanner externe ne peut pas les vérifier.</p>")

    page = GABARIT_HTML.format(site=e(site), url=e(url), date=date, score=score,
                               couleur=couleur_score(score), corps="\n".join(corps))
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(page)

    print(f"Rapport HTML enregistré : {chemin}")
