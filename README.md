    # Galea

    *Le casque de tes sites web.*

    Galea est un scanner de sécurité web simple, écrit en Python. Il analyse un site, repère les erreurs de configuration les plus courantes, attribue une note sur 100 et génère un rapport en Markdown.

    > **Galea** : le casque du légionnaire romain.

    > ⚠️ **Avertissement** : n'utilisez Galea que sur des sites qui vous appartiennent ou pour lesquels vous avez une autorisation écrite. Tester la sécurité d'un système sans autorisation est illégal en France (article 323-1 du Code pénal).

    ---

    ## Fonctionnalités

    | Vérification | Ce qui est contrôlé |
    |---|---|
    | **HTTPS** | Le site est-il servi en HTTPS ? |
    | **En-têtes de sécurité** | Présence de `Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options` |
    | **Informations serveur** | Les en-têtes `Server` et `X-Powered-By` révèlent-ils des numéros de version ? |
    | **Cookies** | Les cookies ont-ils les attributs `Secure` et `HttpOnly` ? (redirections comprises) |
    | **Fichiers sensibles** | Plus de 50 fichiers testés : `.env`, `.git/`, sauvegardes, logs, clés privées, `phpinfo.php`… |
    | **Score** | Note sur 100, pondérée selon la gravité des problèmes |
    | **Rapport** | Export automatique en Markdown dans le dossier `rapports/` |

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

    ## Utilisation

    ```bash
    python galea.py https://monsite.fr
    ```

    Le résultat s'affiche dans le terminal, et un rapport est enregistré dans `rapports/`.

    ## Exemple

    Scan d'un site PHP de test hébergé en local :

    ```
    Analyse de http://localhost/edt-app/index.php

    Code de réponse : 200

    --- HTTPS ---
    [!] Le site n'utilise pas HTTPS

    --- En-têtes de sécurité ---
    [!] Strict-Transport-Security manquant : force l'utilisation du HTTPS
    [!] Content-Security-Policy manquant : limite les scripts autorisés (protège contre les XSS)
    [!] X-Frame-Options manquant : empêche d'afficher le site dans une iframe (clickjacking)
    [!] X-Content-Type-Options manquant : empêche le navigateur de deviner le type des fichiers

    --- Informations serveur ---
    [!] Server affiche une version : Apache/2.4.9 (Win64) PHP/5.5.12
    [OK] X-Powered-By absent

    --- Cookies ---
    [OK] Aucun cookie envoyé

    --- Fichiers sensibles ---
    [OK] Aucun fichier sensible accessible

    === Score de sécurité : 60/100 ===
    ```

    Ici, Galea révèle que le serveur utilise **Apache 2.4.9 et PHP 5.5.12**, des versions de 2014 qui ne reçoivent plus de correctifs de sécurité.

    ## Calcul du score

    On part de 100 points et chaque problème en retire selon sa gravité :

    | Problème | Points retirés |
    |---|---|
    | Fichier sensible accessible | 20 |
    | Pas de HTTPS | 15 |
    | Cookie sans `Secure` ou `HttpOnly` | 10 |
    | En-tête de sécurité manquant | 5 |
    | Version du serveur visible | 5 |

    ## Limites connues

    - Certains sites répondent `200` à toutes les adresses, même inexistantes. Galea peut alors signaler de faux fichiers sensibles.
    - Galea fait uniquement des vérifications **passives** : il ne teste pas encore les injections (XSS, SQL).

    ## Pistes d'amélioration

    - [ ] Détection des faux positifs sur les fichiers sensibles
    - [ ] Tests actifs basiques (XSS, injection SQL)
    - [ ] Rapport HTML
    - [ ] Conseils de correction pour chaque problème détecté

    ## Structure du projet
    ```
    galea-scan/
    ├── venv/                
    ├── rapports/   
    ├── verifications/
    │   ├── __init__.py
    │   ├── https.py
    │   ├── entetes.py
    │   ├── serveur.py
    │   ├── cookies.py
    │   └── fichiers.py
    ├── galea.py
    ├── rapport.py
    ├── requirements.txt
    ├── README.md
    └── .gitignore
    ```
    ## Technologies

    - Python 3
    - [requests](https://pypi.org/project/requests/)

    ## Auteur

    **Titouan Dambreville**, étudiant en BUT Informatique.