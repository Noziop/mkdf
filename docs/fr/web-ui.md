# Interface web (expérimentale)

MKDF fournit une petite interface dans le navigateur et son API. Elle couvre les trois mêmes actions que le CLI : créer dossiers/fichiers à partir d'un motif d'accolades (avec aperçu), créer un projet depuis un modèle, et créer une stack Docker (avec aperçu du `docker-compose.yml`).

> **État : expérimentale.** L'interface fonctionne, mais attendez-vous à des aspérités. Préférez le CLI pour un vrai travail.

## Lancer l'interface

```bash
mkdf web start                 # serveur en arrière-plan sur le premier port libre à partir de 9500
mkdf web start --port 9600     # choisir le port (le suivant libre est pris s'il est occupé)
mkdf web start --no-detach     # lancer dans ce terminal, Ctrl+C pour arrêter
mkdf web status                # PID et URL
mkdf web stop
```

Ouvrez ensuite l'URL affichée par `start` (par défaut <http://localhost:9500>). Le serveur en arrière-plan écrit son journal dans `~/.config/mkdf/web.log`. Les projets sont créés relativement au dossier où `mkdf web start` a été lancé.

Le port par défaut vient de `web_port_start` dans `~/.config/mkdf/config.json` (voir [Utilisation](usage.md#configuration)).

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
