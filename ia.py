"""Analyse des résultats du scan par une IA.

Deux usages :
- analyser_avec_api() : appelle l'API Claude et renvoie l'analyse (option --ia, clé nécessaire)
- ecrire_prompt()     : écrit un fichier prompt_ia.txt à coller dans une IA (comportement par défaut, sans clé ; désactivable avec --sans-ia)

On n'envoie à l'IA que l'URL, le score et les résultats du scan. Jamais le code des pages.
"""
import json
import os

# Consignes données à l'IA. Communes aux deux usages pour un résultat identique.
CONSIGNES = (
    "Tu es un expert en cybersécurité qui explique les résultats d'un scan à une personne "
    "qui n'y connaît rien. À partir des résultats JSON ci-dessous, réponds en français et en "
    "Markdown, avec exactement ces trois sections :\n"
    "## Résumé\n"
    "Explique en quelques phrases simples l'état de sécurité du site, sans jargon.\n"
    "## Les 3 priorités\n"
    "Liste les 3 problèmes à corriger en premier, du plus urgent au moins urgent, et pourquoi.\n"
    "## Risques concrets\n"
    "Explique ce qu'une personne malveillante pourrait faire si rien n'est corrigé.\n\n"
    "Chaque problème porte un champ \"stride\" : une ou plusieurs lettres du modèle de menaces STRIDE "
    "(S = usurpation d'identité, T = altération des données, R = répudiation, I = fuite d'informations, "
    "D = déni de service, E = élévation de privilèges). Appuie-toi dessus pour expliquer le type de risque, "
    "sans citer les lettres brutes.\n"
    "N'invente aucun problème qui n'est pas dans les données."
)


def construire_prompt(url, score, resultats):
    """Assemble les consignes et les données du scan en un seul texte."""
    donnees = {"url": url, "score": score, "resultats": resultats}
    donnees_json = json.dumps(donnees, ensure_ascii=False, indent=2)
    return f"{CONSIGNES}\n\nRésultats du scan :\n```json\n{donnees_json}\n```"


def ecrire_prompt(url, score, resultats, chemin="prompt_ia.txt"):
    """Écrit le prompt dans un fichier à copier-coller dans une IA. Renvoie le chemin du fichier."""
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(construire_prompt(url, score, resultats))
    return chemin


def analyser_avec_api(url, score, resultats):
    """Envoie les résultats à l'API Claude et renvoie l'analyse (texte Markdown).
    Renvoie None si la clé est absente, si l'appel échoue ou si l'IA refuse de répondre :
    dans tous ces cas, Galea continue normalement sans l'analyse."""
    # On charge le fichier .env si python-dotenv est installé (sinon, on lit l'environnement tel quel)
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    cle = os.environ.get("ANTHROPIC_API_KEY")
    if not cle:
        print("[IA] Aucune clé trouvée (ANTHROPIC_API_KEY dans un fichier .env) : analyse IA ignorée.")
        return None

    try:
        import anthropic
    except ImportError:
        print("[IA] Le module anthropic n'est pas installé (pip install anthropic) : analyse IA ignorée.")
        return None

    print("[IA] Analyse des résultats en cours...")
    try:
        client = anthropic.Anthropic(api_key=cle, timeout=60)
        reponse = client.messages.create(
            model="claude-opus-5-5",
            max_tokens=2000,
            messages=[{"role": "user", "content": construire_prompt(url, score, resultats)}],
        )
    except anthropic.APIError as erreur:
        print(f"[IA] L'appel à l'API a échoué ({erreur}) : analyse IA ignorée.")
        return None

    # Le modèle peut refuser de répondre (sujet sensible) : dans ce cas on continue sans analyse
    if reponse.stop_reason == "refusal":
        print("[IA] L'IA a refusé de répondre : analyse IA ignorée.")
        return None

    # On rassemble le texte de la réponse
    texte = "".join(bloc.text for bloc in reponse.content if bloc.type == "text")
    return texte or None
