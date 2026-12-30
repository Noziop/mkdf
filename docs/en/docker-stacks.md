# Docker stacks

```bash
mkdf create my-stack docker fastapi vue postgresql traefik
cd my-stack
docker compose up -d
```

MKDF generates a project directory with a `docker-compose.yml`, a `.env`, the code of each service and the config files they need. Every service is built from the generated sources, so you edit the code in `backend/` and `frontend/` directly (they are bind-mounted into the containers).

## Component catalog

| Kind | Components | Container port |
|---|---|---|
| Backend | `fastapi`, `django`, `symfony` | 8000 |
| Backend | `flask` | 5000 |
| Backend | `express`, `gofiber` | 3000 |
| Backend | `laravel` (Laravel 12, `php -S`) | 8000 |
| Frontend | `react`, `vue`, `nextjs`, `nuxtjs` | 3000 |
| Frontend | `angular` | 4200 |
| Frontend | `svelte` | 5173 |
| Database | `postgresql` (5432), `mysql` (3306), `mariadb` (3306), `mongodb` (27017) | |
| Cache / queue | `redis` (6379), `rabbitmq`, `celery` (adds `redis` automatically) | |
| Proxy | `traefik`, `nginx` | |
| Monitoring | `prometheus` (9090), `grafana` (3000), `loki`, `promtail` | |

Typical combinations: one backend + one frontend + one database, optionally Redis, a proxy and monitoring. Component order does not matter.

## Ports and subnet

- For each service, MKDF looks for a free **host** port starting from the service's usual port, and a free Docker **subnet**.
- A port is considered taken if something listens on it **or** if any Docker container (even stopped or restarting) has reserved it.
- Ports you pass (`--backend-port`, `--frontend-port`, `--db-port`, ...) are honoured when free; otherwise the next free one is used. See [Usage](usage.md#options-of-mkdf-create).
- The mapping is written in `docker-compose.yml`; read it to know where each service listens.

## How the frontend and the backend are wired

You do not have to configure anything:

1. **API URL.** The frontend receives the URL a *browser* can reach (not an internal container name):
   - with Traefik: `http://<project>.localhost:<traefik port>/api`
   - without Traefik: `http://localhost:<backend host port>/api`
2. **Health endpoint.** Every HTTP backend (`fastapi`, `flask`, `django`, `express`, `gofiber`, `symfony`, `laravel`) answers `GET /api/health` with `{"status": "ok"}`. Each frontend calls it on load and shows "API status: ...".
3. **CORS.** The backend reads `CORS_ORIGINS` (comma-separated list injected by MKDF with the real frontend origin) so the browser accepts the answer. Laravel reads it in `config/cors.php`.
4. **Traefik routing.** With `traefik`, `http://<project>.localhost:<port>/` goes to the frontend and `/api` goes to the backend. `*.localhost` resolves to 127.0.0.1 in modern browsers and with `curl`.
5. **Hot reload (React).** The React dev server opens its reload WebSocket on the port the browser really uses (`WDS_SOCKET_PORT`: the published port, or the Traefik one when routed), so the page reloads when you edit the code even though the host port differs from 3000.

## Databases and startup order

- Databases have healthchecks, and the backend declares `depends_on: ... condition: service_healthy`, so it starts only when the database accepts connections.
- Connection settings are written in the generated `.env` and in each framework's own configuration (for example Django `settings.py`, Express `DATABASE_URL`).
- Database data lives in a named volume (for example `postgresql_data`). `docker compose down -v` deletes it.

## Generated layout (example)

```text
my-stack/
├── docker-compose.yml
├── .env
├── backend/          # the framework project (Dockerfile, requirements, app code)
├── frontend/         # the SPA (Dockerfile, package.json, src/)
└── traefik/          # traefik.yml (when Traefik is selected)
```

Other components add their own folders (`prometheus/`, `grafana/`, `nginx/`...).

## Running, stopping, cleaning

```bash
docker compose up -d          # build and start
docker compose ps             # state and published ports
docker compose logs -f backend
docker compose down           # stop and remove containers (keeps volumes)
docker compose down -v        # also deletes the database volumes
```

The first start can be slow: frontends run `npm install` inside the container (several minutes on a slow connection). Use `docker compose logs -f <service>` to follow it.

Node-based services (every frontend and `express`) run on `node:22-alpine`.

## Security: development setups

The stacks are meant for **local development**:

- every `*_PASSWORD` and `SECRET_KEY` in `.env` is a random value generated for each project (never shared between services or projects). Keep `.env` out of version control; the `.gitignore` created by `--git` already does;
- databases, Redis, RabbitMQ, Prometheus, Grafana, Loki and the Traefik dashboard are published on `127.0.0.1` only: they are reachable from your machine, not from the network. Your backend and frontend ports stay reachable (change the mapping if you do not want that);
- `DEBUG=true`.

Do not deploy a generated stack as is.

## Known limits

- `laravel` is a minimal Laravel 12 app (`artisan`, routes, `/api/health`, CORS, a random `APP_KEY`) served by PHP's built-in server: fine for development, not for production. It supports PostgreSQL, MySQL and MariaDB (PDO) and MongoDB (`mongodb/laravel-mongodb`, with the PHP extension compiled at build time, which adds about a minute). The first start runs `composer install` in the image build (about two minutes).
- Verified with real `docker compose up` and HTTP requests, and in a real browser (headless Chromium): every frontend with FastAPI, Vue with every other backend, and React with Traefik all display `API status: ok` with no failed request (so CORS works). Database queries from the generated app are verified for Laravel only (PostgreSQL, MariaDB, MongoDB); for the other backends they are not verified yet.
