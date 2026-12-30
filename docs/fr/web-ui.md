# Interface web

MKDF fournit une interface dans le navigateur et son API. Elle couvre les mêmes actions que le CLI, en quatre onglets :

- **Pattern Creator** : créer dossiers et fichiers à partir d'un motif d'accolades, avec aperçu en direct (éventuellement avec un dépôt git ou GitHub, voir plus bas).
- **Templates** : créer un projet depuis un modèle (la liste vient du serveur).
- **Docker Combos** : choisir les composants, régler éventuellement les ports, prévisualiser le `docker-compose.yml` généré, créer la stack.
- **History** : les projets créés depuis l'interface, avec leur emplacement.

Les modèles et composants Docker proposés sont ceux que MKDF sait réellement générer (la même liste que le CLI). La page fonctionne hors ligne : Vue et les icônes sont embarqués (seules les polices des thèmes viennent de Google Fonts, avec une police système de repli sans réseau). Six thèmes sont disponibles.

> **État : bêta.** Chaque onglet et chaque thème ont été vérifiés dans un vrai navigateur, mais le CLI reste l'outil le plus complet.

## Lancer l'interface

```bash
mkdf web                       # identique à `mkdf web start`
mkdf web start --port 9600     # choisir le port (le suivant libre est pris s'il est occupé)
mkdf web start --no-detach     # lancer dans ce terminal, Ctrl+C pour arrêter
mkdf web status                # PID et URL
mkdf web stop
```

`stop` et `status` n'agissent que sur un processus qui est réellement le serveur MKDF : un fichier PID resté après un plantage ou un redémarrage, dont le numéro appartient désormais à un autre programme, est ignoré et supprimé, et ce programme n'est jamais signalé.

Ouvrez ensuite l'URL affichée par `start` (par défaut <http://localhost:9500>). Le serveur en arrière-plan écrit son journal dans `~/.config/mkdf/web.log`.

Le port par défaut vient de `web_port_start` dans `~/.config/mkdf/config.json` (voir [Utilisation](usage.md#configuration)).

## Utiliser les formulaires

- **Create in folder** : où le projet est créé. Le champ est prérempli avec le dernier dossier utilisé depuis l'interface, ou avec le dossier où `mkdf web` a été lancé. Il doit exister et être accessible en écriture.
- **Les projets existants sont protégés.** Si le dossier existe déjà, la création est refusée. Cochez *Replace it if it already exists* pour le supprimer et le recréer (un avertissement s'affiche).
- **Les motifs n'écrasent jamais.** Les dossiers existants sont conservés et les fichiers existants laissés intacts ; le résultat indique combien d'éléments ont été ignorés.
- **Ports** (onglet Docker, facultatif) : backend, frontend, database, redis. Vide = premier port libre à partir du défaut. Les valeurs doivent être entre 1024 et 65535 et différentes entre elles ; l'aperçu les utilise.
- **Git et GitHub dans le Pattern Creator** : les mêmes cases sont disponibles, avec une règle : un motif n'a pas de dossier de projet à lui, donc il doit tenir dans **un seul nouveau dossier de premier niveau** (`my-app/{src/,docs/}`). Le dépôt est créé dans ce dossier, jamais dans le dossier que vous avez choisi. Un motif avec plusieurs dossiers de premier niveau, seulement des fichiers, `..`, ou un dossier qui existe déjà est refusé avant toute création, pour que rien de ce qui était déjà là ne soit commité ou poussé par erreur.
- **Dépôt git local** (onglets Templates et Docker) : *Initialise a local git repository*, comme `--git` ([détails](usage.md#un-dépôt-git-local)) : `.gitignore`, `.env.example` et un premier commit, pour pouvoir revenir en arrière en codant. Il ne demande que `git` (désactivé avec une explication sinon) et disparaît quand vous cochez GitHub, qui l'inclut déjà.
- **GitHub** (onglets Templates et Docker) : *Create a GitHub repository*, avec *Public* et une *Organisation* (vide = votre compte). Même comportement que `--github`, `--public`, `--org` ([détails](usage.md#publier-sur-github)). L'option est désactivée avec une explication si `gh` n'est pas installé ou pas connecté (lancez `gh auth login` dans un terminal, puis rechargez la page). Si l'étape GitHub échoue, le projet est conservé et le message en donne la raison.
- **History** liste ce qui a été créé depuis l'interface. *Clear history* ne vide que la liste, jamais un projet.

## Points d'entrée de l'API

| Méthode | Chemin | Corps | Résultat |
|---|---|---|---|
| GET | `/api/options` | | Version, dossier par défaut, modèles, composants Docker, disponibilité de git et de GitHub |
| GET | `/api/themes` | | Thèmes disponibles |
| GET | `/api/templates` | | Modèles disponibles (hors Docker), par groupe |
| GET | `/api/history` | | Créations récentes (`?limit=`) |
| DELETE | `/api/history` | | Vide la liste |
| POST | `/preview_pattern` | `{"pattern": "app/{src,docs}"}` | Chemins développés |
| POST | `/create_pattern` | `{"pattern": "...", "base_path": "..."}` | Crée ceux qui manquent |
| POST | `/create_template` | `{"project_name": "x", "template_type": "fastapi", "base_path": "...", "overwrite": false, "github": false, "public": false, "org": ""}` | Crée un projet depuis un modèle |
| POST | `/preview_docker_compose` | `{"components": ["fastapi", "vue"], "ports": {"backend": 8800}, "project_name": "x"}` | Le `docker-compose.yml` généré |
| POST | `/create_docker` | `{"project_name": "x", "components": [...], "ports": {...}, "base_path": "...", "overwrite": false, "github": false}` | Crée une stack |

`base_path` est facultatif (par défaut : le dossier où tourne le serveur). Chaque point de création ou d'aperçu répond `{"success": true|false, ...}` ; si `github` a été demandé, la réponse contient aussi `github: {success, message}`.

uvicorn écoute sur `127.0.0.1` par défaut. Le serveur peut créer des fichiers partout où son processus peut écrire : ne l'exposez pas sur un réseau.
