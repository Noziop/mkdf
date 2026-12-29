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

Le modèle `laravel` seul (sans Docker) est un projet Laravel 12 minimal qui démarre : `cd my-api && composer install && php artisan serve`, puis ouvrez `http://localhost:8000/api/health`.

## Stacks Docker

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
```

Le mot `docker` après le nom du projet active le mode stack ; les mots suivants sont les composants. Catalogue complet et comportement : [Stacks Docker](docker-stacks.md).

## Options de `mkdf create`

| Option | Sens |
|---|---|
| `-f`, `--force` | Écrase un dossier de projet existant **(son contenu est supprimé)** sans demander |
| `-v`, `--verbose` | Affiche les détails internes (ports libres et sous-réseau trouvés) ; équivaut à `MKDF_LOG_LEVEL=INFO` pour cette exécution |
| `--backend-port N` | Port hôte du backend |
| `--frontend-port N` | Port hôte du frontend |
| `--db-port N` | Port hôte de la base de données |
| `--redis-port N` | Port hôte de Redis |
| `--prometheus-port N`, `--grafana-port N` | Ports hôte de Prometheus / Grafana |
| `--traefik-port N`, `--traefik-https-port N`, `--traefik-dashboard-port N` | Ports Traefik |
| `--subnet CIDR` | Sous-réseau Docker (un sous-réseau libre est choisi si omis) |
| `--git` | Initialise un dépôt git local avec un premier commit (sans GitHub, sans `gh`), voir [plus bas](#un-dépôt-git-local) |
| `--github` | Crée aussi un dépôt GitHub pour le projet, voir [plus bas](#publier-sur-github) |
| `--public` | Avec `--github` : dépôt public (privé par défaut) |
| `--org NOM` | Crée le dépôt dans l'organisation GitHub `NOM` au lieu de votre compte (implique `--github`) |

Les options de port acceptent de 1024 à 65535 et `--subnet` un réseau IPv4 avec son préfixe (`172.20.0.0/16`) ; le reste est refusé avant toute création (code de sortie 2). Une stack Docker demande au moins un composant. Des accolades non équilibrées dans un motif (`mkdf 'a/{b,c'`) sont une erreur, pas une création partielle.

Un port donné est utilisé s'il est libre ; sinon MKDF prend le suivant libre. Si le dossier du projet existe déjà et que vous n'avez pas mis `--force`, MKDF demande deux confirmations avant de le supprimer.

## Un dépôt git local

```bash
mkdf create my-stack docker fastapi vue postgresql --git
```

MKDF ajoute un `.gitignore` (sauf si vous en avez un) et une copie `.env.example` du `.env` (le `.env` lui-même est ignoré par git), puis lance `git init -b main` et fait le commit `chore: initial commit from mkdf`. Seul `git` est nécessaire (votre `user.name` / `user.email` doivent être définis). Vous avez ainsi un point de retour pendant que vous codez : `git restore .` annule les modifications non validées, `git log` / `git revert` annulent des commits. Si le dossier est déjà un dépôt git, rien n'est modifié et MKDF le signale.

En mode guidé et dans le menu interactif, MKDF propose un dépôt local quand vous ne créez pas de dépôt GitHub (ou quand `gh` n'est pas installé). `--github` inclut déjà cette étape, donc `--git` est inutile avec lui.

## Publier sur GitHub

```bash
mkdf create my-stack docker fastapi vue postgresql --github          # dépôt privé
mkdf create my-stack docker fastapi vue postgresql --github --public
mkdf create my-stack docker fastapi vue postgresql --org ma-societe   # dans une organisation (implique --github)
```

Une fois le projet généré, MKDF :

1. vérifie que `git` et le [GitHub CLI](https://cli.github.com/) (`gh`) sont installés et que vous êtes connecté (`gh auth login`) ;
2. ajoute un `.gitignore` (sauf si vous en avez un) et, si le projet a un `.env`, une copie `.env.example`. **Le `.env` lui-même est ignoré par git** pour ne pas pousser la configuration locale ;
3. lance `git init -b main` et fait le commit `chore: initial commit from mkdf` (votre `user.name` / `user.email` git doivent être définis) ;
4. lance `gh repo create <nom> --private|--public --source . --remote origin --push`.

Le dépôt est créé sous votre propre compte GitHub, ou sous l'organisation donnée avec `--org` (il faut avoir le droit d'y créer des dépôts ; le nom est vérifié avant toute création, et en mode guidé comme dans le menu MKDF demande l'organisation, vide signifiant votre compte). Il porte le nom du projet (les caractères refusés par GitHub deviennent `-`). En mode guidé (`mkdf create`) et dans le menu interactif (créateurs de template et de combo Docker), MKDF pose la question une fois le projet créé, uniquement si `gh` est installé et que la création a réussi.

Si `gh` n'est pas installé, MKDF ne l'installe jamais : il affiche seulement la commande d'installation adaptée à votre système (`brew`, `apt`, `dnf`, `pacman`, `winget`...) ou le lien https://cli.github.com/. Si `gh` est installé mais que vous n'êtes pas connecté, le mode guidé et le menu interactif proposent de lancer `gh auth login` pour vous, une fois que vous avez répondu oui à la création d'un dépôt (avec `--github`, l'erreur vous indique de le faire vous-même). MKDF ne lit ni ne stocke jamais vos identifiants.

Si une étape échoue (pas connecté, nom déjà pris, pas d'identité git...), le projet généré est conservé, l'erreur est affichée et `mkdf` se termine avec le code 1. Un dossier qui est déjà un dépôt git n'est jamais modifié.

## Expansion d'accolades

MKDF développe les accolades lui-même : les motifs fonctionnent dans les shells sans expansion (`sh`, `dash`), entre guillemets, en mode interactif et dans l'interface web.

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'     # entre guillemets : développé par mkdf, pas par le shell
mkdf 'img/{1..3}.png'                           # plages numériques et lettres : 1..3, a..c
```

À savoir :

- Un chemin qui se termine par un nom de fichier avec extension (ou un fichier caché) crée un **fichier**, de même que les fichiers connus sans extension (`Makefile`, `Dockerfile`, `LICENSE`, `README`, `Procfile`, `CODEOWNERS`... quelle que soit la casse) ; tout le reste crée un **dossier**. Ajoutez un `/` final pour forcer un dossier.
- Les groupes imbriqués et plusieurs groupes par chemin sont gérés.
- L'expansion suit bash : le texte avant et après un groupe est concaténé tel quel, aucun séparateur n'est jamais ajouté (`'a/f_{1,2}.py'` donne `a/f_1.py` et `a/f_2.py`).

## Rien n'est écrasé

Un dossier ou un fichier qui existe déjà n'est jamais touché : il est signalé (`[SKIP] ... already exists`) et laissé tel quel, donc un motif peut être relancé sans risque et une faute de frappe n'efface rien. C'est vrai aussi pour un chemin simple (`mkdf notes.txt`) et en mode interactif. Ajoutez `--force` (ou `-f`) pour vraiment remplacer ce qui existe : les fichiers sont vidés et **les dossiers existants sont supprimés avec leur contenu**, puis recréés. Code de sortie : `0` si tout a été créé ou existait déjà, `1` si quelque chose n'a pas pu être créé : un chemin, un modèle ou composant inconnu, un remplacement refusé.

`--force` ne supprime jamais le dossier dans lequel vous vous trouvez ni l'un de ses parents, votre dossier personnel, ni `/` (`mkdf create . app --force` est refusé, les liens symboliques sont résolus d'abord). Créez plutôt le projet dans un nouveau sous-dossier.

## Configuration

MKDF n'affiche que les avertissements et les erreurs. Pour voir le détail interne (ports libres trouvés, sous-réseau Docker), définissez `MKDF_LOG_LEVEL=INFO` (ou `DEBUG`) dans l'environnement.

Fichier optionnel `~/.config/mkdf/config.json` ; il suffit d'y mettre les clés à changer. Valeurs par défaut :

| Clé | Défaut | Sens |
|---|---|---|
| `default_project_path` | `~/projects` | Où le mode guidé propose de créer les projets |
| `preferred_templates` | `{"backend": "fastapi", "frontend": "vue", "fullstack": "nextjs"}` | Utilisé par `mkdf create NOM preferred` |
| `web_port_start` | `9500` | Premier port essayé par l'interface web |
| `console_log_level` | `"WARNING"` | Niveau de log affiché dans le terminal (menu des réglages, option 7). `MKDF_LOG_LEVEL` et `--verbose` sont prioritaires |

Le fichier ne garde que les valeurs différentes des valeurs par défaut. S'il n'est pas du JSON valide, MKDF le déplace vers `config.json.bad`, vous le dit, et utilise les valeurs par défaut au lieu de l'écraser plus tard.

## Où les projets sont-ils créés ?

En mode expert : dans le dossier courant, sous `./NOM`. Les modes guidé et interactif demandent un emplacement.
