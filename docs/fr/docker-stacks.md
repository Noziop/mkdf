# Stacks Docker

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
cd my-stack
docker compose up -d
```

MKDF génère un dossier de projet avec un `docker-compose.yml`, un `.env`, le code de chaque service et les fichiers de configuration nécessaires. Chaque service est construit à partir des sources générées : vous modifiez directement le code dans `backend/` et `frontend/` (ils sont montés en bind mount dans les conteneurs).

## Catalogue de composants

| Type | Composants | Port du conteneur |
|---|---|---|
| Backend | `fastapi`, `django`, `symfony` | 8000 |
| Backend | `flask` | 5000 |
| Backend | `express`, `gofiber` | 3000 |
| Backend | `laravel` (Laravel 12, `php -S`) | 8000 |
| Frontend | `react`, `vue`, `nextjs`, `nuxtjs` | 3000 |
| Frontend | `angular` | 4200 |
| Frontend | `svelte` | 5173 |
| Base de données | `postgresql` (5432), `mysql` (3306), `mariadb` (3306), `mongodb` (27017) | |
| Cache / file | `redis` (6379), `rabbitmq`, `celery` (ajoute `redis` automatiquement) | |
| Proxy | `traefik`, `nginx` | |
| Monitoring | `prometheus` (9090), `grafana` (3000), `loki`, `promtail` | |

Combinaisons typiques : un backend + un frontend + une base, avec en option Redis, un proxy et du monitoring. L'ordre des composants n'a pas d'importance.

## Ports et sous-réseau

- Pour chaque service, MKDF cherche un port **hôte** libre à partir du port habituel du service, et un **sous-réseau** Docker libre.
- Un port est considéré comme pris si quelque chose écoute dessus **ou** si un conteneur Docker (même arrêté ou en redémarrage) l'a réservé.
- Les ports que vous donnez (`--backend-port`, `--frontend-port`, `--db-port`, ...) sont respectés s'ils sont libres ; sinon le suivant libre est utilisé. Voir [Utilisation](usage.md#options-de-mkdf-create).
- Le résultat est écrit dans `docker-compose.yml` : lisez-le pour savoir où chaque service écoute.

## Comment frontend et backend sont câblés

Vous n'avez rien à configurer :

1. **URL de l'API.** Le frontend reçoit l'URL qu'un *navigateur* peut atteindre (pas un nom interne de conteneur) :
   - avec Traefik : `http://<projet>.localhost:<port traefik>/api`
   - sans Traefik : `http://localhost:<port hôte du backend>/api`
2. **Point de santé.** Chaque backend HTTP (`fastapi`, `flask`, `django`, `express`, `gofiber`, `symfony`, `laravel`) répond à `GET /api/health` par `{"status": "ok"}`. Chaque frontend l'appelle au chargement et affiche « API status: ... ».
3. **CORS.** Le backend lit `CORS_ORIGINS` (liste séparée par des virgules, injectée par MKDF avec la vraie origine du frontend) pour que le navigateur accepte la réponse. Laravel le lit dans `config/cors.php`.
4. **Routage Traefik.** Avec `traefik`, `http://<projet>.localhost:<port>/` va vers le frontend et `/api` vers le backend. `*.localhost` se résout en 127.0.0.1 dans les navigateurs récents et avec `curl`.
5. **Rechargement à chaud (React).** Le serveur de développement React ouvre sa WebSocket de rechargement sur le port que le navigateur utilise réellement (`WDS_SOCKET_PORT` : le port publié, ou celui de Traefik quand il route), donc la page se recharge quand vous modifiez le code, même si le port de l'hôte n'est pas 3000.

## Bases de données et ordre de démarrage

- Les bases ont des healthchecks et le backend déclare `depends_on: ... condition: service_healthy` : il ne démarre que lorsque la base accepte les connexions.
- Les paramètres de connexion sont écrits dans le `.env` généré et dans la configuration propre à chaque framework (par exemple `settings.py` de Django, `DATABASE_URL` d'Express).
- Les données vivent dans un volume nommé (par exemple `postgresql_data`). `docker compose down -v` le supprime.

## Arborescence générée (exemple)

```text
my-stack/
├── docker-compose.yml
├── .env
├── backend/          # le projet du framework (Dockerfile, requirements, code)
├── frontend/         # la SPA (Dockerfile, package.json, src/)
└── traefik/          # traefik.yml (quand Traefik est choisi)
```

Les autres composants ajoutent leurs dossiers (`prometheus/`, `grafana/`, `nginx/`...).

## Lancer, arrêter, nettoyer

```bash
docker compose up -d          # construit et démarre
docker compose ps             # état et ports publiés
docker compose logs -f backend
docker compose down           # arrête et supprime les conteneurs (garde les volumes)
docker compose down -v        # supprime aussi les volumes de bases de données
```

Le premier démarrage peut être long : les frontends lancent `npm install` dans le conteneur (plusieurs minutes avec une connexion lente). Suivez-le avec `docker compose logs -f <service>`.

Les services Node (tous les frontends et `express`) tournent sur `node:22-alpine`.

## Sécurité : environnements de développement

Les stacks sont conçues pour le **développement local** :

- chaque `*_PASSWORD` et `SECRET_KEY` du `.env` est une valeur aléatoire générée pour chaque projet (jamais partagée entre services ni entre projets). Gardez `.env` hors du dépôt git ; le `.gitignore` créé par `--git` le fait déjà ;
- les bases de données, Redis, RabbitMQ, Prometheus, Grafana, Loki et le tableau de bord Traefik ne sont publiés que sur `127.0.0.1` : accessibles depuis votre machine, pas depuis le réseau. Les ports du backend et du frontend restent accessibles (modifiez le mapping si vous ne le souhaitez pas) ;
- `DEBUG=true`.

Ne déployez pas une stack générée telle quelle.

## Limites connues

- `laravel` est une application Laravel 12 minimale (`artisan`, routes, `/api/health`, CORS, `APP_KEY` aléatoire) servie par le serveur intégré de PHP : adaptée au développement, pas à la production. Elle gère PostgreSQL, MySQL et MariaDB (PDO) ainsi que MongoDB (`mongodb/laravel-mongodb`, avec l'extension PHP compilée à la construction, ce qui ajoute environ une minute). Le premier démarrage lance `composer install` pendant la construction de l'image (environ deux minutes).
- Vérifié avec de vrais `docker compose up` et des requêtes HTTP, et dans un vrai navigateur (Chromium sans interface) : chaque frontend avec FastAPI, Vue avec chacun des autres backends, et React avec Traefik affichent tous `API status: ok` sans requête échouée (donc le CORS fonctionne). Les requêtes à la base depuis l'application générée ne sont vérifiées que pour Laravel (PostgreSQL, MariaDB, MongoDB) ; pour les autres backends, elles ne le sont pas encore.
