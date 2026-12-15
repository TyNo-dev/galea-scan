# Galea

*Le casque de tes sites web.*

Galea est un scanner de sécurité web écrit en Python. Il analyse un site, repère les erreurs de
configuration les plus courantes, attribue une note sur 100 et génère un rapport clair, en Markdown
et en HTML. Il peut aussi faire expliquer ses résultats par une IA.

> **Galea** : le casque du légionnaire romain.

> ⚠️ **Avertissement légal** : n'utilisez Galea que sur des sites qui vous appartiennent ou pour
> lesquels vous avez une autorisation écrite. C'est particulièrement vrai pour les **tests actifs**
> (`--actif`), qui envoient des données au site. Tester la sécurité d'un système sans autorisation est
> illégal en France (article 323-1 du Code pénal, jusqu'à 3 ans de prison et 100 000 € d'amende).

---

## Fonctionnalités

### Vérifications passives (par défaut)

Elles observent le site sans jamais le modifier.

| Vérification | Ce qui est contrôlé |
|---|---|
| **HTTPS** | Le site est-il servi en HTTPS ? |
| **Redirection** | La version HTTP du site redirige-t-elle vers HTTPS ? |
| **Certificat SSL** | Le certificat est-il valide ? Quand expire-t-il ? |
| **En-têtes de sécurité** | `Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options` |
| **Informations serveur** | Les en-têtes `Server` et `X-Powered-By` révèlent-ils des numéros de version ? |
| **Cookies** | Les cookies ont-ils les attributs `Secure` et `HttpOnly` ? |
| **Méthodes HTTP** | Des méthodes risquées (`PUT`, `DELETE`, `TRACE`) sont-elles autorisées ? |
| **Listing de répertoires** | Des dossiers affichent-ils la liste de leurs fichiers ? |
| **Fichiers sensibles** | Plus de 50 fichiers testés : `.env`, `.git/`, sauvegardes, logs, clés privées, `phpinfo.php`… |
| **Pages cachées** | Pages non liées mais existantes (administration, installation, API…) |
| **Exploration** | Crawler du site, puis recherche de chemins dans les commentaires HTML, le JavaScript et `sitemap.xml` |
| **robots.txt** | Chemins que le site demande de ne pas explorer |

### Tests actifs (option `--actif`)

- **XSS réfléchie** : un marqueur inoffensif est envoyé dans les paramètres et les formulaires ; s'il
  revient sans échappement, le site est vulnérable.
- **Injection SQL** (par erreurs) : une apostrophe est envoyée ; si le serveur renvoie une erreur SQL,
  l'injection est probable. Aucune donnée n'est extraite.

### Autres

- **Score sur 100**, pondéré selon la gravité (critique, élevé, moyen, faible, info).
- **Rapport Markdown**, et **HTML** avec l'option `--html` (score en couleur, problèmes triés).
- **Analyse par IA** : un prompt à coller dans une IA (par défaut), ou une analyse automatique via
  l'API Claude (option `--ia`).

---

## Installation

Prérequis : Python 3.10 ou plus récent.

```bash
git clone https://github.com/TyNo-dev/galea-scan.git
cd galea-scan
python -m venv venv
```

Activer l'environnement virtuel :

```bash
# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

---

## Utilisation

```bash
python galea.py https://monsite.fr
```

Le résultat s'affiche dans le terminal, et les rapports sont enregistrés dans le dossier `rapports/`.

### Options

| Option | Rôle |
|---|---|
| `--actif` | Lance aussi les tests actifs (XSS, SQL), sans soumettre les formulaires POST |
| `--actif-complet` | Comme `--actif`, mais soumet aussi les formulaires POST (peut créer des données) |
| `--ia` | Analyse automatique des résultats par l'API Claude |
| `--sans-ia` | N'écrit aucun fichier pour l'IA (par défaut, un `prompt_ia.txt` est créé) |
| `--html` | Enregistre aussi le rapport au format HTML |
| `-h`, `--help` | Affiche l'aide |

Le détail de chaque option est dans [ARGUMENTS.md](ARGUMENTS.md).

```bash
# Scan passif + rapport HTML
python galea.py https://monsite.fr --html

# Scan complet avec analyse automatique par l'IA
python galea.py https://monsite.fr --actif --ia
```

---

## Configuration de la clé API (pour `--ia`)

L'option `--ia` utilise l'API Claude (SDK officiel `anthropic`). La clé n'est **jamais écrite dans le
code** : elle est lue dans un fichier `.env`, qui n'est pas suivi par git.

1. Crée une clé sur [console.anthropic.com](https://console.anthropic.com) (rubrique *API Keys*).
2. Copie le modèle fourni :

   ```bash
   cp .env.example .env
   ```

3. Mets ta clé dans `.env` :

   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```

Si la clé est absente ou si l'appel échoue, Galea affiche un message et **continue sans l'analyse IA**.
Sans `--ia`, Galea écrit à la place un fichier `prompt_ia.txt` à coller dans l'IA de ton choix, sans clé.

---

## Exemple

Scan du labo de test local (voir plus bas), avec `--actif` :

```
Analyse de http://127.0.0.1:8080/

--- HTTPS ---
[ÉLEVÉ] Le site n'utilise pas HTTPS : les échanges (mots de passe, cookies) circulent en clair
    → Installe un certificat SSL gratuit avec Let's Encrypt (Certbot), puis redirige tout le trafic HTTP vers HTTPS

--- En-têtes de sécurité ---
[MOYEN] Content-Security-Policy manquant : limite les scripts autorisés (protège contre les XSS)
    → Ajoute : Header set Content-Security-Policy "default-src 'self'" ...

--- Pages cachées ---
[ÉLEVÉ] Page d'administration accessible sans connexion : http://127.0.0.1:8080/admin/
    → Protège cet espace par une authentification ...

--- Exploration du site ---
[MOYEN] Page sensible trouvée dans le code JavaScript et accessible sans connexion : http://127.0.0.1:8080/api/interne/utilisateurs
    → Un nom difficile à deviner ne protège pas une page : il finit toujours par fuiter ...

--- Test actif : injection SQL ---
[CRITIQUE] Injection SQL probable : le paramètre « id » de http://127.0.0.1:8080/article (GET) provoque une erreur SQL

=== Score de sécurité : 0/100 ===
```

Chaque problème est accompagné d'un **conseil de correction**. Le rapport complet (triés par gravité,
liens trouvés, analyse IA) est dans `rapports/`.

---

## Calcul du score

On part de 100 points et chaque problème en retire selon sa gravité :

| Gravité | Points retirés | Exemples |
|---|---|---|
| 🔴 Critique | 25 | `.env` ou `.git/` accessible, clé privée, certificat invalide, injection SQL |
| 🟠 Élevé | 15 | pas de HTTPS, XSS réfléchie, `phpinfo.php`, administration ouverte |
| 🟡 Moyen | 8 | CSP absente, cookie sans `Secure`/`HttpOnly`, TRACE activé, listing de répertoires |
| 🔵 Faible | 3 | autres en-têtes manquants, version du serveur visible |
| ⚪ Info | 0 | contenu de robots.txt (information, ne retire aucun point) |

Le score ne descend jamais en dessous de 0.

---

## Modèle de menaces STRIDE

En plus de la gravité, chaque problème est rattaché à une ou plusieurs catégories du modèle
**STRIDE** (une grille classique d'analyse de menaces, créée par Microsoft). Chaque lettre
correspond à un type de menace et à la propriété de sécurité qu'il met en défaut :

| Lettre | Menace | Propriété cassée | Exemple dans Galea |
|---|---|---|---|
| **S** | Spoofing (usurpation d'identité) | Authentification | cookie de session volable, certificat invalide |
| **T** | Tampering (altération) | Intégrité | pas de HTTPS, méthode `PUT`/`DELETE` ouverte |
| **R** | Repudiation (répudiation) | Non-répudiation | *non couvert* |
| **I** | Information disclosure (fuite d'informations) | Confidentialité | `.env` accessible, version du serveur visible |
| **D** | Denial of service (déni de service) | Disponibilité | *non couvert* |
| **E** | Elevation of privilege (élévation de privilèges) | Autorisation | administration ouverte, injection SQL |

Les lettres apparaissent à côté de chaque problème (ex. `[I,T,E]`) dans le terminal et les rapports,
et une **Synthèse STRIDE** à la fin du rapport compte les problèmes par catégorie.

> **R et D ne sont pas couverts** : la répudiation (traçabilité des actions) et le déni de service
> se vérifient depuis l'intérieur du système ou par des tests de charge. Un scanner externe et passif
> comme Galea ne peut pas les évaluer de façon fiable.

Si l'analyse IA est activée (`--ia`), ces catégories sont transmises au modèle pour qu'il en tienne
compte dans son explication des risques.

---

## Labo de test

Pour essayer les tests actifs sans risque, le projet fournit un petit site **volontairement
vulnérable**, qui n'écoute que sur `127.0.0.1` (inaccessible depuis le réseau).

```bash
# Terminal 1 : lancer le labo
python labo/serveur_vulnerable.py

# Terminal 2 : le scanner
python galea.py http://127.0.0.1:8080/ --actif --html
```

---

## Tests

Le projet a une suite de tests automatisés (pytest). Ils simulent les réponses HTTP et n'envoient
**aucune vraie requête**.

```bash
python -m pytest
```

---

## Structure du projet

```
galea-scan/
├── galea.py                  # point d'entrée (arguments, déroulé du scan, score)
├── rapport.py                # résultats, score, rapports Markdown et HTML
├── ia.py                     # analyse IA (prompt à coller ou appel API)
├── verifications/            # une vérification par fichier
│   ├── https.py
│   ├── redirection.py
│   ├── certificat.py
│   ├── entetes.py
│   ├── serveur.py
│   ├── cookies.py
│   ├── methodes.py
│   ├── listing.py
│   ├── fichiers.py
│   ├── pages_cachees.py
│   ├── exploration.py
│   ├── robots.py
│   ├── entrees.py            # points d'entrée communs aux tests actifs
│   ├── xss.py
│   └── sqli.py
├── labo/
│   └── serveur_vulnerable.py # site de test volontairement vulnérable (127.0.0.1)
├── tests/                    # tests pytest
├── conftest.py               # fixtures des tests
├── rapports/                 # rapports générés (ignoré par git)
├── requirements.txt
├── ARGUMENTS.md              # détail de toutes les options
├── .env.example              # modèle pour la clé API
└── README.md
```

---

## Technologies

- Python 3
- [requests](https://pypi.org/project/requests/) — requêtes HTTP
- [BeautifulSoup](https://pypi.org/project/beautifulsoup4/) — analyse du HTML
- [anthropic](https://pypi.org/project/anthropic/) + [python-dotenv](https://pypi.org/project/python-dotenv/) — analyse IA (optionnelle)
- [pytest](https://pypi.org/project/pytest/) — tests

---

## Auteur

**Titouan Dambreville**, étudiant en BUT Informatique.
