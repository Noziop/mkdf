# Utilisation

```text
mkdf [OPTIONS] COMMANDE [ARGS]...
```

| Commande | Effet |
|---|---|
| `mkdf` ou `mkdf -i` | Menu interactif |
| `mkdf create` | Création guidée (questions) |
| `mkdf create NOM MODELE [COMPOSANTS...]` | Mode expert, en une ligne |
| `mkdf CHEMIN...` | Crée dossiers et fichiers à partir de chemins / motifs d'accolades |
| `mkdf web ...` | Interface web, voir [Interface web](web-ui.md) |
| `mkdf --version`, `-V` | Affiche la version |

## Modèles simples

```bash
mkdf create my-api fastapi
mkdf create my-site vue
mkdf create notes simple
```

| Catégorie | Modèles |
|---|---|
| API backend | `fastapi`, `flask`, `django`, `express`, `laravel`, `slim` |
| Frontend SPA | `react`, `vue`, `nextjs`, `nuxtjs`, `angular`, `svelte` |
| Statique / minimal | `simple` (un README), `static` (un `index.html`), `low_level` (C : `Makefile` + `src/main.c`) |

## Stacks Docker

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
```

Le mot `docker` après le nom du projet active le mode stack ; les mots suivants sont les composants. Catalogue complet et comportement : [Stacks Docker](docker-stacks.md).

## Options de `mkdf create`

| Option | Sens |
|---|---|
| `-f`, `--force` | Écrase un dossier de projet existant **(son contenu est supprimé)** sans demander |
| `-v`, `--verbose` | Sortie détaillée |
| `--backend-port N` | Port hôte du backend |
| `--frontend-port N` | Port hôte du frontend |
| `--db-port N` | Port hôte de la base de données |
| `--redis-port N` | Port hôte de Redis |
| `--prometheus-port N`, `--grafana-port N` | Ports hôte de Prometheus / Grafana |
| `--traefik-port N`, `--traefik-https-port N`, `--traefik-dashboard-port N` | Ports Traefik |
| `--subnet CIDR` | Sous-réseau Docker (un sous-réseau libre est choisi si omis) |

Un port donné est utilisé s'il est libre ; sinon MKDF prend le suivant libre. Si le dossier du projet existe déjà et que vous n'avez pas mis `--force`, MKDF demande deux confirmations avant de le supprimer.

## Expansion d'accolades

MKDF développe les accolades lui-même : les motifs fonctionnent dans les shells sans expansion (`sh`, `dash`), entre guillemets, en mode interactif et dans l'interface web.

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'     # entre guillemets : développé par mkdf, pas par le shell
mkdf 'img/{1..3}.png'                           # plages numériques et lettres : 1..3, a..c
```

À savoir :

- Un chemin qui se termine par un nom de fichier avec extension (ou un fichier caché) crée un **fichier** ; tout le reste crée un **dossier**.
- Les groupes imbriqués et plusieurs groupes par chemin sont gérés.
- Différence connue avec bash : quand un préfixe littéral contenant déjà un `/` est directement suivi de texte puis d'un groupe d'accolades (par exemple `'a/f_{1,2}.py'`), MKDF insère un `/` avant le groupe. Mettez le nom de fichier dans le groupe (`'a/{f_1,f_2}.py'`) ou laissez votre shell développer les accolades.

## Configuration

Fichier optionnel `~/.config/mkdf/config.json` ; il suffit d'y mettre les clés à changer. Valeurs par défaut :

| Clé | Défaut | Sens |
|---|---|---|
| `default_project_path` | `~/projects` | Où le mode guidé propose de créer les projets |
| `preferred_templates` | `{"backend": "fastapi", "frontend": "vue", "fullstack": "nextjs"}` | Utilisé par `mkdf create NOM preferred` |
| `web_port_start` | `9500` | Premier port essayé par l'interface web |
| `enable_logging`, `log_level` | `true`, `"INFO"` | Journalisation |

## Où les projets sont-ils créés ?

En mode expert : dans le dossier courant, sous `./NOM`. Les modes guidé et interactif demandent un emplacement.
