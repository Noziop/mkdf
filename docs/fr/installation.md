# Installation

## Prérequis

- Python **3.10 ou plus récent**
- Pour *lancer* les stacks Docker générées : Docker Engine et **Docker Compose v2** (la commande `docker compose`, pas l'ancien `docker-compose`)
- Optionnel, pour `--github` : `git` et le [GitHub CLI](https://cli.github.com/) (`gh`), connecté avec `gh auth login`
- Node.js / npm n'est **pas** nécessaire sur votre machine : les frontends sont construits et lancés dans des conteneurs.

## Recommandé : pipx

```bash
pipx install mkdf
mkdf --version
```

pipx installe MKDF dans son propre environnement virtuel et place `mkdf` dans votre `PATH`.
Sur Debian/Ubuntu : `sudo apt install pipx && pipx ensurepath`.

Mise à jour : `pipx upgrade mkdf`. Désinstallation : `pipx uninstall mkdf`.

Si une version a été publiée il y a quelques minutes, pipx peut répondre que vous avez déjà la dernière : son pip garde l'index des paquets en cache. Contournez-le :

```bash
pipx upgrade --pip-args="--no-cache-dir" mkdf
mkdf --version
```

Si l'interface web tournait, redémarrez-la pour qu'elle utilise le nouveau code : `mkdf web stop`, puis `mkdf web`.

## pip dans un environnement virtuel

Les distributions Linux récentes (Ubuntu 24.04, Debian 12...) refusent `pip install` hors d'un environnement virtuel (PEP 668, « externally-managed-environment »). Utilisez un venv :

```bash
python3 -m venv ~/.local/share/mkdf/venv
~/.local/share/mkdf/venv/bin/pip install mkdf
ln -s ~/.local/share/mkdf/venv/bin/mkdf ~/.local/bin/mkdf
```

## Depuis les sources

```bash
git clone https://github.com/Noziop/mkdf.git
cd mkdf
poetry install
poetry run mkdf --version
```

`./rebuild_mkdf.sh` reconstruit le paquet et l'installe dans `~/.local/share/mkdf/venv` avec un lien dans `~/.local/bin`. Voir [Développement](development.md).

## Fichiers créés par MKDF sur votre machine

| Chemin | Rôle |
|---|---|
| `~/.config/mkdf/config.json` | Vos réglages (optionnel, voir [Utilisation](usage.md#configuration)) |
| `~/.config/mkdf/web.db` | Base SQLite de l'interface web : thème, dernier dossier utilisé et historique des projets créés (créée quand le serveur web tourne) |
| `~/.config/mkdf/web.pid`, `web.log` | PID/port et journal du serveur web en arrière-plan (`mkdf web start`) |

Rien d'autre n'est écrit en dehors des dossiers de projet que vous demandez.
