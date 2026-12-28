# Interface web (expérimentale)

MKDF fournit une petite interface dans le navigateur et son API. Elle couvre les trois mêmes actions que le CLI : créer dossiers/fichiers à partir d'un motif d'accolades (avec aperçu), créer un projet depuis un modèle, et créer une stack Docker (avec aperçu du `docker-compose.yml`).

> **État : expérimentale.** L'interface fonctionne, mais la commande `mkdf web` est encore en cours de refonte (voir plus bas). Préférez le CLI pour un vrai travail.

## Lancer l'interface

L'interface complète (pages + API) est l'application FastAPI `mkdf.web.server:app`. Une fois le paquet installé :

```bash
python -m uvicorn mkdf.web.server:app --port 9500
```

Avec une installation pipx, utilisez le Python de l'environnement MKDF : `~/.local/share/pipx/venvs/mkdf/bin/python -m uvicorn mkdf.web.server:app --port 9500` (le dossier exact dépend de votre configuration pipx, voir `pipx environment`). uvicorn est déjà une dépendance de MKDF.

Ouvrez ensuite <http://localhost:9500>. Les projets sont créés relativement au dossier où le serveur a été lancé.

## Commande `mkdf web`

```bash
mkdf web start --back-port 9500 --front-port 3000
mkdf web status
mkdf web stop
```

`mkdf web start` démarre une API minimale sur le port backend et tente de lancer un serveur de développement Vite pour une application Vue séparée. Cette seconde partie ne marche que depuis les sources après `npm install` dans `src/mkdf/web/frontend` ; avec une installation PyPI elle échoue avec `vite: not found`. `mkdf web status` et `mkdf web stop` s'appuient sur un fichier PID que `start` n'écrit pas encore : ils répondent « not running ». Faire démarrer l'interface complète par `mkdf web` est prévu.

## Points d'entrée de l'API

| Méthode | Chemin | Corps | Résultat |
|---|---|---|---|
| GET | `/api/themes` | | Thèmes disponibles |
| GET | `/api/templates` | | Modèles disponibles (hors Docker) |
| POST | `/preview_pattern` | `{"pattern": "app/{src,docs}"}` | Chemins développés |
| POST | `/create_pattern` | `{"pattern": "..."}` | Les crée |
| POST | `/create_template` | `{"project_name": "x", "template_type": "fastapi"}` | Crée un projet depuis un modèle |
| POST | `/preview_docker_compose` | `{"components": ["fastapi", "vue"]}` | Le `docker-compose.yml` généré |
| POST | `/create_docker` | `{"project_name": "x", "components": [...]}` | Crée une stack |

Chaque point de création ou d'aperçu répond `{"success": true|false, ...}`.

uvicorn écoute sur `127.0.0.1` par défaut. Le serveur peut créer des fichiers partout où son processus peut écrire : ne l'exposez pas sur un réseau.
