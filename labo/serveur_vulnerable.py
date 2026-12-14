"""Labo Galea : petit site VOLONTAIREMENT VULNÉRABLE pour tester les tests actifs en local.

    python labo/serveur_vulnerable.py
    puis : python galea.py http://127.0.0.1:8080/ --actif

Il n'écoute que sur 127.0.0.1 (inaccessible depuis le réseau). Ne jamais le mettre en ligne.

Pages :
- /recherche?q=...   VULNÉRABLE à la XSS réfléchie (q est affiché sans échappement)
- /article?id=...    VULNÉRABLE à l'injection SQL (requête construite en collant id)
- /commentaire       SÉCURISÉ (formulaire POST, texte échappé avec html.escape)
- /produit?id=...    SÉCURISÉ (requête préparée)

Pages cachées (aucun lien ne pointe vers elles) :
- /admin/            administration ouverte SANS mot de passe
- /backoffice/       page de connexion à l'administration
- /private/          interdite (403)
- /dev/              ancienne version de développement oubliée
- /espace-membres/   citée dans robots.txt, accessible sans connexion

Pages aux noms vraiment cachés (trouvées par l'exploration) :
- /xk42-gestion/              citée dans un commentaire HTML de /equipe (2 clics depuis l'accueil)
- /api/interne/utilisateurs   appelée par le fichier JavaScript /static/app.js
- /api/produits               appelée par /static/app.js (normale)
- /soldes-hiver/              listée dans sitemap.xml
- /deconnexion                lien que le crawler ne doit PAS suivre
"""
import html
import sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

# Petite base de données en mémoire
base = sqlite3.connect(":memory:", check_same_thread=False)
base.execute("CREATE TABLE articles (id TEXT, titre TEXT)")
base.executemany("INSERT INTO articles VALUES (?, ?)", [("1", "Bienvenue"), ("2", "Les cookies")])

ACCUEIL = """<html><head><title>Labo Galea</title><script src="/static/app.js"></script></head><body>
<h1>Labo Galea (site volontairement vulnérable)</h1>
<ul>
  <li><a href="/article?id=1">Article 1</a> · <a href="/article?id=2">Article 2</a></li>
  <li><a href="/produit?id=1">Produit 1</a></li>
  <li><a href="/a-propos">À propos</a> · <a href="/deconnexion">Déconnexion</a></li>
</ul>
<form action="/recherche" method="get">
  <input type="text" name="q"> <input type="submit" value="Rechercher">
</form>
<form action="/commentaire" method="post">
  <textarea name="texte"></textarea>
  <input type="hidden" name="jeton" value="abc123">
  <input type="submit" value="Envoyer">
</form>
</body></html>"""


class Labo(BaseHTTPRequestHandler):
    def repondre(self, contenu):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(contenu.encode("utf-8"))

    def do_GET(self):
        adresse = urlparse(self.path)
        parametres = parse_qs(adresse.query)

        if adresse.path == "/":
            self.repondre(ACCUEIL)

        elif adresse.path == "/recherche":
            q = parametres.get("q", [""])[0]
            # FAILLE XSS : q est inséré dans la page tel quel
            self.repondre(f"<p>Résultats pour : {q}</p>")

        elif adresse.path == "/article":
            id_article = parametres.get("id", [""])[0]
            # FAILLE SQL : la requête est construite en collant le texte de l'utilisateur
            requete = f"SELECT titre FROM articles WHERE id = '{id_article}'"
            try:
                ligne = base.execute(requete).fetchone()
                self.repondre(f"<h1>{html.escape(ligne[0]) if ligne else 'Article introuvable'}</h1>")
            except sqlite3.Error as erreur:
                # 2e erreur : afficher le message d'erreur SQL au visiteur
                self.repondre(f"<p>Erreur SQL : {html.escape(str(erreur))}</p>")

        elif adresse.path == "/produit":
            id_produit = parametres.get("id", [""])[0]
            # SÉCURISÉ : requête préparée, le ? est rempli par SQLite sans jamais casser la requête
            ligne = base.execute("SELECT titre FROM articles WHERE id = ?", (id_produit,)).fetchone()
            self.repondre(f"<h1>{html.escape(ligne[0]) if ligne else 'Produit introuvable'}</h1>")

        # --- Pages cachées ---
        elif adresse.path == "/robots.txt":
            self.repondre("User-agent: *\nDisallow: /private/\nDisallow: /espace-membres/\n")
        elif adresse.path == "/admin/":
            # FAILLE : administration accessible sans se connecter
            self.repondre("<h1>Administration</h1><a href='?supprimer=1'>Supprimer un article</a>")
        elif adresse.path == "/backoffice/":
            self.repondre("<form method='post'><input name='login'><input type='password' name='mdp'></form>")
        elif adresse.path == "/private/":
            self.send_response(403)
            self.end_headers()
        elif adresse.path == "/dev/":
            self.repondre("<h1>Version de développement (ne pas utiliser)</h1>")
        elif adresse.path == "/espace-membres/":
            self.repondre("<h1>Liste des membres</h1><p>alice@exemple.fr, bob@exemple.fr</p>")

        # --- Pages aux noms vraiment cachés ---
        elif adresse.path == "/a-propos":
            self.repondre("<h1>À propos</h1><a href='/equipe'>L'équipe</a>")
        elif adresse.path == "/equipe":
            # FAILLE : un commentaire HTML (visible dans le code source) cite une page interne
            self.repondre("<h1>L'équipe</h1><!-- ancienne gestion des comptes : /xk42-gestion/ -->")
        elif adresse.path == "/xk42-gestion/":
            self.repondre("<h1>Gestion des comptes</h1><p>Réinitialiser un mot de passe</p>")
        elif adresse.path == "/static/app.js":
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.end_headers()
            self.wfile.write(b'fetch("/api/produits");\n'
                             b'// reserve a l\'equipe\nfetch("/api/interne/utilisateurs");\n')
        elif adresse.path == "/api/produits":
            self.repondre('[{"id": 1, "nom": "Casque"}]')
        elif adresse.path == "/api/interne/utilisateurs":
            # FAILLE : API interne sans authentification
            self.repondre('[{"login": "alice", "role": "admin"}]')
        elif adresse.path == "/sitemap.xml":
            self.repondre("<urlset><url><loc>http://127.0.0.1:8080/</loc></url>"
                          "<url><loc>http://127.0.0.1:8080/soldes-hiver/</loc></url></urlset>")
        elif adresse.path == "/soldes-hiver/":
            self.repondre("<h1>Soldes d'hiver</h1>")
        elif adresse.path == "/deconnexion":
            print("!!! /deconnexion a été visitée (le crawler n'aurait pas dû la suivre)")
            self.repondre("<p>Déconnecté</p>")

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/commentaire":
            taille = int(self.headers.get("Content-Length", 0))
            donnees = parse_qs(self.rfile.read(taille).decode("utf-8"))
            texte = donnees.get("texte", [""])[0]
            # SÉCURISÉ : le texte est échappé avant d'être affiché
            self.repondre(f"<p>Merci pour ton commentaire : {html.escape(texte)}</p>")
        else:
            self.send_response(404)
            self.end_headers()


if __name__ == "__main__":
    print("Labo Galea sur http://127.0.0.1:8080/ (Ctrl+C pour arrêter)")
    HTTPServer(("127.0.0.1", 8080), Labo).serve_forever()
