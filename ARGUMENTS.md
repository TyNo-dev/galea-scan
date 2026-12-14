# Arguments de Galea

Rappel de toutes les options que l'on peut mettre au lancement, et quand les utiliser.
Pour afficher cette liste directement dans le terminal : `python galea.py -h`

## Forme générale

```bash
python galea.py URL [--actif | --actif-complet] [--ia | --sans-ia] [--html]
```

- `URL` est le **seul argument obligatoire**. Elle doit commencer par `http://` ou `https://`.
- Les options entre crochets sont facultatives et peuvent se combiner.

---

## `URL` (obligatoire)

L'adresse du site à analyser.

```bash
python galea.py https://monsite.fr
```

**Pourquoi** : c'est la cible du scan. Sans elle, Galea ne sait pas quoi analyser.
N'utilise Galea que sur un site qui t'appartient ou pour lequel tu as une autorisation écrite.

---

## Les tests actifs : `--actif` et `--actif-complet`

Le scan par défaut est *passif* : il observe seulement, sans rien envoyer qui modifie le site.
Les tests actifs vont plus loin en **envoyant des données de test** (un marqueur XSS, une apostrophe
pour l'injection SQL) dans les points d'entrée de la page, pour voir si le site est vulnérable.

Leurs résultats apparaissent dans une section **« Tests actifs »** à part dans le rapport.

**Dans les deux cas** :
- Galea **demande une confirmation** au lancement : il faut taper `oui`. Sinon, seul le scan passif est fait.
- À réserver **strictement** à tes propres sites : envoyer ces tests sur un site tiers est illégal
  (article 323-1 du Code pénal).

### `--actif` (recommandé)

```bash
python galea.py http://127.0.0.1:8080/ --actif
```

Teste les **paramètres d'URL** (ex : `?id=3`) et les **formulaires GET** (recherche, filtres…).
**Ne soumet PAS les formulaires POST.**

**Pourquoi l'utiliser** : c'est le bon équilibre. Un GET n'est pas censé modifier le site, donc ces
tests ne créent rien. C'est l'option à prendre par défaut pour tester des failles.

### `--actif-complet`

```bash
python galea.py http://127.0.0.1:8080/ --actif-complet
```

Comme `--actif`, **mais soumet aussi les formulaires POST**.

**Pourquoi l'utiliser** : pour un test plus complet, incluant les formulaires d'envoi (connexion,
commentaire…). Un POST **peut créer des données** sur le site : faux commentaire, inscription de test,
e-mail envoyé. À n'utiliser que sur **tes propres sites**, quand tu acceptes ces effets de bord.

---

## L'analyse par IA

Après le scan, Galea peut faire expliquer les résultats par une IA. Trois comportements :

### Par défaut (aucune option) : un prompt à copier

```bash
python galea.py https://monsite.fr
```

Galea écrit un fichier **`prompt_ia.txt`**. Tu l'ouvres, tu copies tout, et tu colles dans l'IA de ton
choix (Claude, ChatGPT…) pour obtenir un résumé, les priorités et les risques.

**Pourquoi l'utiliser** : aucune clé, aucun coût, aucune installation en plus. C'est le plus simple.

### `--ia` : analyse automatique par l'API

```bash
python galea.py https://monsite.fr --ia
```

Galea appelle lui-même l'API Claude et **ajoute l'analyse directement dans le rapport**, section « Analyse IA ».

**Pourquoi l'utiliser** : tout se fait en une seule commande, sans copier-coller, et l'analyse est intégrée
au rapport. Pratique pour une démonstration propre.

**À savoir** :
- Il faut une clé API dans un fichier `.env` (voir le README). Sans clé, ou si l'appel échoue, Galea
  affiche un message et **continue sans l'analyse**.
- Chaque analyse coûte quelques centimes.

### `--sans-ia` : rien du tout

```bash
python galea.py https://monsite.fr --sans-ia
```

Galea ne crée **ni** le `prompt_ia.txt`, **ni** d'analyse par l'API.

**Pourquoi l'utiliser** : quand tu veux seulement le scan et le rapport, sans fichier en plus.

> `--ia` l'emporte sur `--sans-ia` : si tu mets les deux, c'est l'API qui est utilisée.

---

## `--html`

Enregistre le rapport **aussi au format HTML**, en plus du Markdown, dans le dossier `rapports/`.

```bash
python galea.py https://monsite.fr --html
```

**Pourquoi l'utiliser** : le rapport HTML s'ouvre dans un navigateur, avec le score en couleur (vert,
orange ou rouge selon la note), des badges de gravité et les problèmes triés. Pratique à montrer ou à
présenter. Le Markdown, lui, reste pratique pour GitHub ou un éditeur de texte.

**À savoir** : tout le texte venant du site est échappé dans le HTML, donc le rapport ne peut pas être
détourné par du code malveillant trouvé sur la cible.

---

## `-h` / `--help`

Affiche l'aide et la liste des options, puis quitte sans rien analyser.

```bash
python galea.py -h
```

**Pourquoi l'utiliser** : pour retrouver rapidement les options sans ouvrir ce fichier.

---

## Exemples combinés

```bash
# Scan passif + prompt à coller (le plus courant)
python galea.py https://monsite.fr

# Scan complet (passif + actif, formulaires POST compris) avec analyse automatique par l'IA
python galea.py http://127.0.0.1:8080/ --actif-complet --ia

# Scan passif seul, sans aucun fichier IA, avec rapport HTML
python galea.py https://monsite.fr --sans-ia --html
```
