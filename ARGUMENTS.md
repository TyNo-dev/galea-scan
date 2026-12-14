# Arguments de Galea

Rappel de toutes les options que l'on peut mettre au lancement, et quand les utiliser.
Pour afficher cette liste directement dans le terminal : `python galea.py -h`

## Forme générale

```bash
python galea.py URL [--actif] [--ia | --sans-ia]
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

## `--actif`

Lance **en plus** les tests actifs : XSS réfléchie et injection SQL.

```bash
python galea.py http://127.0.0.1:8080/ --actif
```

**Pourquoi l'utiliser** : le scan par défaut est *passif* (il observe seulement). `--actif` va plus
loin en **envoyant des données de test** dans les formulaires et les paramètres d'URL, pour voir si le
site est vulnérable. C'est plus complet, mais plus intrusif.

**À savoir** :
- Galea **demande une confirmation** au lancement : il faut taper `oui`. Sinon, seul le scan passif est fait.
- À réserver **strictement** à tes propres sites : envoyer ces tests sur un site tiers est illégal.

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

# Scan complet (passif + actif) avec analyse automatique par l'IA
python galea.py http://127.0.0.1:8080/ --actif --ia

# Scan passif seul, sans aucun fichier IA
python galea.py https://monsite.fr --sans-ia
```
