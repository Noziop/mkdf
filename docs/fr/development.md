# Développement

## Installation

```bash
git clone https://github.com/Noziop/mkdf.git
cd mkdf
poetry install --with dev
poetry run mkdf --version
```

## Tests

```bash
poetry run pytest                 # toute la suite
poetry run pytest -m "not docker" # sans les tests qui appellent `docker compose config`
poetry check --lock               # poetry.lock doit correspondre à pyproject.toml
```

| Fichier | Ce qui est vérifié |
|---|---|
| `tests/test_fs.py`, `test_brace_expansion*.py` | Expansion d'accolades, détection fichier/dossier |
| `tests/test_naming_and_ports.py` | Noms de projet (slugs), allocation de ports |
| `tests/test_docker_compose.py` | Contenu du compose : ports, healthchecks, volumes, câblage, nginx |
| `tests/test_templates.py` | Les fichiers générés sont valides (JSON, Python, YAML) pour chaque paire backend/base |
| `tests/test_compose_matrix.py` | 66 combinaisons passées à `docker compose config -q` (marqueur `docker`) |
| `tests/test_cli.py`, `test_cli_basics.py` | CLI de bout en bout (runner Typer, dossiers temporaires), sortie de l'aide |
| `tests/test_cli_overwrite.py` | Rien d'existant n'est écrasé sans `--force`, messages `[SKIP]`, codes de sortie |
| `tests/test_github.py` | `--github` / `--public` / `--org`, aide d'installation de `gh` et proposition de connexion (vrai `git`, faux `gh` : rien n'est créé sur GitHub) |
| `tests/test_web_api.py` | Points d'entrée FastAPI (TestClient, home isolé) : options, historique, ports, protections, étape GitHub, et la page statique (ressources locales, onglets visibles, une feuille de style par thème) |
| `tests/test_web_command.py` | `mkdf web` start / status / stop et `mkdf web` seul |
| `tests/test_docker_ports_yaml.py`, `test_docker_generation.py`, `test_docker_combos.py`, `test_env_generation.py`, `test_*_factory.py` | Régressions ports et YAML, génération, `.env`, une vérification par fabrique |
| `tests/test_source_hygiene.py` | Les fichiers source compilent sans avertissement |

Les tests ne lancent jamais de conteneurs : les vérifications avec un vrai `docker compose up` sont manuelles car les frontends demandent un long `npm install`. Les vérifications dans un vrai navigateur (Chromium sans interface piloté par Playwright) des pages générées et de l'interface web sont manuelles aussi : Playwright n'est pas une dépendance du projet.

La CI (`.github/workflows/ci.yml`) lance la suite sur Python 3.10 et 3.12 et vérifie le fichier de verrouillage.

## Structure

```text
src/mkdf/
├── main.py, cli/            # point d'entrée, app Typer, modes interactif et guidé
├── core.py, fs/             # création depuis motifs et modèles, expansion d'accolades (n'écrase jamais sans --force)
├── github.py                # --github / --org : git init, commit, gh repo create
├── config/                  # ~/.config/mkdf/config.json
├── templates/
│   ├── factories/           # docker_factory (assemblage), fabriques backend/frontend/base/infrastructure
│   └── docker/
│       ├── ports.py, healthchecks.py, naming.py, registry.py
│       └── services/{backends,frontends,databases,infrastructure}/
└── web/                     # serveur FastAPI et interface statique (static/vendor : Vue et Font Awesome embarqués)
```

## Ajouter un service

1. Créez `src/mkdf/templates/docker/services/<type>/<nom>.py` (copiez un service proche).
2. Enregistrez-le dans la fabrique correspondante (`backend_factory.py`, ...) et dans `EnvFactory.DOCKER_COMPONENT_CATEGORIES`.
3. Déclarez son port de conteneur dans `docker/ports.py` (`SERVICE_PORTS`) et, pour une base, son healthcheck dans `docker/healthchecks.py`.
4. Ajoutez-le aux tests : la matrice de `tests/test_compose_matrix.py` et une vérification de validité des fichiers dans `tests/test_templates.py`.
5. Lancez une fois un vrai `docker compose up` et vérifiez la réponse HTTP. Les frontends lisent l'URL de l'API depuis le marqueur `__MKDF_API_URL__`, que la fabrique remplace une fois les ports alloués.

## Commits et branches

[Conventional Commits](https://www.conventionalcommits.org/) : `feat:`, `fix:`, `docs:`, `test:`, `ci:`, `chore:`. Un changement logique par commit. Travaillez sur une branche, ouvrez une pull request vers `main`, attendez une CI verte, fusionnez en squash.

## Publier une version

1. Déplacez les entrées « Unreleased » de `CHANGELOG.md` sous un nouveau titre `[X.Y.Z] - date` et mettez à jour les liens de comparaison.
2. Changez `version` dans `pyproject.toml`.
3. Ouvrez une PR (`chore(release): X.Y.Z`), attendez la CI, fusionnez.
4. Taguez le commit de fusion : `git tag -a vX.Y.Z -m "MKDF X.Y.Z" <sha> && git push origin vX.Y.Z`.
5. Le tag déclenche `.github/workflows/publish.yml` : tests, vérification que le tag correspond à la version, construction, publication sur PyPI par trusted publishing (sans token).
6. Créez la release GitHub à partir du texte du changelog.

Juste après la publication, `pip` et `pipx` peuvent voir encore la version précédente pendant quelques minutes à cause de leur cache d'index : vérifiez avec `--no-cache-dir`.

`./rebuild_mkdf.sh` reconstruit le paquet en local et l'installe dans `~/.local/share/mkdf/venv` (lien `~/.local/bin/mkdf`).
