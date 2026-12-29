# MKDF – Make Directories and Files

![PyPI](https://img.shields.io/pypi/v/mkdf)
![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue)
![Poetry](https://img.shields.io/badge/poetry-managed-blue)
![FastAPI](https://img.shields.io/badge/fastapi-async-green)
![SQLite](https://img.shields.io/badge/sqlite-embedded-lightgrey)
![AGPL](https://img.shields.io/badge/license-AGPL-blue)
![Release](https://img.shields.io/github/v/release/Noziop/mkdf?include_prereleases)
![Issues](https://img.shields.io/github/issues/Noziop/mkdf)
![Cherish your git flow or perish](https://img.shields.io/badge/Cherish%20your%20gitflow-or%20perish-red)
![Survived rm -rf *](https://img.shields.io/badge/SURVIVED-rm%20--rf%20*-red)

[English](README.md) · [Documentation](docs/fr/index.md) · [Changelog](CHANGELOG.md)

---

> **Une commande pour tout créer,  
> une commande pour trouver tous les ports et le sous-réseau,  
> et dans le docker-compose les lier.**

---

## Pourquoi mkdf ?

**Vous en avez marre du boilerplate.**  
Moi aussi.  
MKDF existe parce qu'on ne veut plus perdre sa vie dans l'échafaudage de projets.  
Dossiers, fichiers, stacks Docker : tout est automatisé.

_En bref : tapez, validez, et mkdf fait en quelques secondes ce qui vous prenait des heures._

---

## Installation

```bash
pipx install mkdf      # recommandé (isolé, fonctionne avec PEP 668, ex. Ubuntu 24.04)
mkdf --version
```

Docker n'est nécessaire que pour *lancer* les stacks générées : Docker Engine + Compose v2 (`docker compose`).
Autres méthodes (pip dans un venv, depuis les sources) : [guide d'installation](docs/fr/installation.md).

---

## Démarrage rapide

```bash
mkdf                    # menu interactif, suivez les questions
mkdf create             # création guidée
mkdf --help
```

### Une stack complète en une ligne

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
cd my-stack
docker compose up -d
```

Vous obtenez un `docker-compose.yml`, un `backend/` et un `frontend/` qui se parlent déjà :

- des ports hôte libres et un sous-réseau libre sont trouvés pour vous (les ports réservés par des conteneurs Docker arrêtés sont aussi évités) ;
- le frontend connaît l'URL réelle de l'API et affiche `GET /api/health` ;
- le backend autorise l'origine du frontend (CORS) et expose `/api/health` ;
- les bases de données ont des healthchecks et le backend les attend (`depends_on: service_healthy`) ;
- avec Traefik, tout est servi sur `http://my-stack.localhost:<port>` (`/api` va vers le backend).

Et sur GitHub aussi ? Ajoutez `--github` (dépôt privé ; `--public` pour un dépôt public ; `--org nom` pour une organisation) : MKDF fait le `git init`, le commit et le push avec le CLI `gh`.

Choisissez vos ports si vous voulez :

```bash
mkdf create my-stack docker fastapi vue redis traefik --backend-port 8080 --frontend-port 3000
```

### Expansion d'accolades

```bash
mkdf my-app/{src/{api,models,services},docs/{README.md,INSTALL.md},tests/test_api.py,.env}
mkdf 'api/{models,routes}/{user,order}.py'      # entre guillemets : c'est mkdf qui développe
tree my-app
```

### Modèles simples

```bash
mkdf create my-api fastapi        # flask, express, django, laravel, slim ...
mkdf create my-site vue           # react, nextjs, nuxtjs, angular, svelte ...
mkdf create notes simple          # static, low_level
```

---

## Que mettre dans une stack Docker ?

| Type | Composants |
|---|---|
| Backends | `fastapi`, `flask`, `django`, `express`, `gofiber`, `symfony`, `laravel` (squelette) |
| Frontends | `react`, `vue`, `nextjs`, `nuxtjs`, `angular`, `svelte` |
| Bases de données | `postgresql`, `mysql`, `mariadb`, `mongodb` |
| Cache / file | `redis`, `rabbitmq`, `celery` (ajoute `redis` automatiquement) |
| Proxy | `traefik`, `nginx` |
| Monitoring | `prometheus`, `grafana`, `loki`, `promtail` |

Détails, ports et règles de câblage : [Stacks Docker](docs/fr/docker-stacks.md).

---

## État (v0.2.x)

- **Testé pour de vrai** (`docker compose up`, requêtes HTTP) : backends FastAPI, Flask, Django, Express, Go Fiber et Symfony ; frontends React, Vue, Next.js, Nuxt, Angular et Svelte ; PostgreSQL, MySQL/MariaDB et MongoDB ; Traefik, Prometheus, Grafana, Loki.
- **Testé à chaque commit** (CI) : une matrice de 66 combinaisons de stacks passe `docker compose config`, plus des tests unitaires et de bout en bout du CLI et de l'API web.
- **Limites connues** :
  - `laravel` n'est qu'un squelette (pas d'`artisan`, pas de serveur web devant php-fpm, ni health ni CORS).
  - Les applications générées sont des environnements de développement : secrets factices, ports de base de données publiés sur l'hôte. Ne les déployez pas telles quelles.
  - L'interface web est expérimentale : voir [Interface web](docs/fr/web-ui.md).
  - Pas encore vérifié : le `fetch` du frontend dans un vrai navigateur, ni les requêtes à la base depuis les applications générées.
- **Ensuite** : Laravel en vrai projet, valeurs par défaut plus sûres (secrets aléatoires), système de plugins. Les PRs sont bienvenues.

---

## Documentation

- [Installation](docs/fr/installation.md)
- [Utilisation (CLI, modèles, accolades)](docs/fr/usage.md)
- [Stacks Docker](docs/fr/docker-stacks.md)
- [Interface web](docs/fr/web-ui.md)
- [Développement et publication](docs/fr/development.md)
- [Mantra](docs/mantra.md)

---

## Contribution et retours

- Un bug, une idée ? [Ouvrez une issue](https://github.com/Noziop/mkdf/issues).
- Utilisez. Cassez. Contribuez. PR. Fork. Râlez.
- Un outil *fait par un dev, pour des devs*.

---

## Licence

[GNU AGPL v3.0](LICENSE) — libre comme dans liberté, pas comme dans « SaaS qui se sert ».  
Usage commercial / SaaS ? [license@buildme.it](mailto:license@buildme.it)

---

> **Get shit done. Fast. Survive your next rm -rf.  
> mkdf — built by the person who needed it most.**
