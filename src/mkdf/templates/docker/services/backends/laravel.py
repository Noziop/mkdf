import base64
import os
from mkdf.templates.docker.base.service_template import DockerService
from typing import List, Dict, Any, Optional
from mkdf.templates.docker.base.db_utils import detect_database_service

# Laravel connection settings per database service. The values come from the project's root .env
# (same defaults as the database containers) and are injected as real environment variables, which
# take precedence over backend/.env.
LARAVEL_DB = {
    'postgresql': {
        'connection': 'pgsql', 'port': '5432',
        'database': '${POSTGRES_DB:-dbname}', 'username': '${POSTGRES_USER:-user}', 'password': '${POSTGRES_PASSWORD:-password}',
    },
    'mysql': {
        'connection': 'mysql', 'port': '3306',
        'database': '${MYSQL_DATABASE:-dbname}', 'username': '${MYSQL_USER:-user}', 'password': '${MYSQL_PASSWORD:-password}',
    },
    'mariadb': {
        'connection': 'mariadb', 'port': '3306',
        'database': '${MARIADB_DATABASE:-dbname}', 'username': '${MARIADB_USER:-user}', 'password': '${MARIADB_PASSWORD:-password}',
    },
}

# MongoDB is not a PDO driver: it needs the PHP extension, the mongodb/laravel-mongodb package and a
# connection definition (added by AppServiceProvider, since config/database.php is not overridden).
MONGO_ENV = [
    'DB_CONNECTION=mongodb',
    'DB_DATABASE=${MONGO_INITDB_DATABASE:-dbname}',
    'MONGODB_URI=mongodb://${MONGO_INITDB_ROOT_USERNAME:-user}:${MONGO_INITDB_ROOT_PASSWORD:-password}@mongodb:27017/?authSource=admin',
]

MONGO_CONNECTION = '''        config(['database.connections.mongodb' => [
            'driver' => 'mongodb',
            'dsn' => env('MONGODB_URI', 'mongodb://127.0.0.1:27017'),
            'database' => env('DB_DATABASE', 'dbname'),
        ]]);
'''

KEEP = '*\n!.gitignore\n'


class LaravelService(DockerService):
    def get_service_config(self, components: Optional[List[str]] = None) -> Dict[str, Any]:
        if components is None:
            components = []

        db_config = detect_database_service(components)
        depends_on = []
        environment = []
        if db_config:
            depends_on.append(db_config['service_name'])
            db = LARAVEL_DB.get(db_config['service_name'])
            if db_config['service_name'] == 'mongodb':
                environment += MONGO_ENV
            elif db:
                environment += [
                    f"DB_CONNECTION={db['connection']}",
                    f"DB_HOST={db_config['service_name']}",
                    f"DB_PORT={db['port']}",
                    f"DB_DATABASE={db['database']}",
                    f"DB_USERNAME={db['username']}",
                    f"DB_PASSWORD={db['password']}",
                ]
        if 'redis' in components:
            environment.append('REDIS_HOST=redis')
            depends_on.append('redis')

        config = {
            'build': {
                'context': './backend',
                'dockerfile': 'Dockerfile'
            },
            'container_name': '${PROJECT_NAME:-fullstack}-backend',
            'ports': ['8000'],
            'volumes': ['./backend:/var/www/html', '/var/www/html/vendor'],
            'networks': ['app-network']
        }
        if environment:
            config['environment'] = environment
        if depends_on:
            config['depends_on'] = depends_on

        return config

    def get_dockerfile_content(self, components: Optional[List[str]] = None) -> Optional[str]:
        mongo = ''
        if 'mongodb' in (components or []):
            mongo = '''RUN apk add --no-cache --virtual .build-deps $PHPIZE_DEPS openssl-dev \\
    && pecl install mongodb \\
    && docker-php-ext-enable mongodb \\
    && apk del .build-deps

'''
        return '''FROM php:8.3-cli-alpine

WORKDIR /var/www/html

RUN apk add --no-cache git unzip postgresql-dev \\
    && docker-php-ext-install pdo pdo_mysql pdo_pgsql

''' + mongo + '''
COPY --from=composer:2 /usr/bin/composer /usr/local/bin/composer

COPY . .

RUN composer install --no-interaction --prefer-dist

ENV PHP_CLI_SERVER_WORKERS=4

EXPOSE 8000

CMD ["php", "-S", "0.0.0.0:8000", "-t", "public"]
'''

    def get_files(self, components: Optional[List[str]] = None) -> Dict[str, str]:
        if components is None:
            components = []

        db_config = detect_database_service(components)
        db = LARAVEL_DB.get(db_config['service_name']) if db_config else None
        mongo = bool(db_config and db_config['service_name'] == 'mongodb')
        # a real, random key: Laravel refuses to boot with the old "YOUR_APP_KEY_HERE" placeholder
        app_key = 'base64:' + base64.b64encode(os.urandom(32)).decode()

        if db:
            # inside Docker these DB_* values are overridden by docker-compose (see the backend service)
            db_env = (f"# Inside Docker these DB_* values are overridden by docker-compose\n"
                      f"DB_CONNECTION={db['connection']}\nDB_HOST={db_config['service_name']}\nDB_PORT={db['port']}\n"
                      "DB_DATABASE=dbname\nDB_USERNAME=user\nDB_PASSWORD=password\n\n")
        elif mongo:
            db_env = ("# Inside Docker these values are overridden by docker-compose\n"
                      "DB_CONNECTION=mongodb\nDB_DATABASE=dbname\n"
                      "MONGODB_URI=mongodb://user:password@mongodb:27017/?authSource=admin\n\n")
        else:
            db_env = "# no database selected: Laravel falls back to SQLite (database/database.sqlite)\n\n"

        env_content = f'''APP_NAME=Laravel
APP_ENV=local
APP_KEY={app_key}
APP_DEBUG=true
APP_URL=http://localhost:8000

LOG_CHANNEL=stack
LOG_LEVEL=debug

{db_env}SESSION_DRIVER=file
CACHE_STORE=file
QUEUE_CONNECTION=sync
FILESYSTEM_DISK=local
'''

        return {
            'composer.json': '''{
    "name": "laravel/laravel",
    "type": "project",
    "description": "The Laravel Framework.",
    "keywords": ["framework", "laravel"],
    "license": "MIT",
    "require": {
        "php": "^8.2",
        "laravel/framework": "^12.0",
        "laravel/tinker": "^2.10"''' + (',\n        "mongodb/laravel-mongodb": "^5.2"' if mongo else '') + '''
    },
    "autoload": {
        "psr-4": {
            "App\\\\": "app/"
        }
    },
    "config": {
        "optimize-autoloader": true,
        "sort-packages": true
    },
    "minimum-stability": "stable",
    "prefer-stable": true
}
''',
            '.env': env_content,
            'artisan': '''#!/usr/bin/env php
<?php

use Symfony\\Component\\Console\\Input\\ArgvInput;

define('LARAVEL_START', microtime(true));

require __DIR__.'/vendor/autoload.php';

$app = require_once __DIR__.'/bootstrap/app.php';

$status = $app->handleCommand(new ArgvInput);

exit($status);
''',
            'bootstrap/app.php': '''<?php

use Illuminate\\Foundation\\Application;
use Illuminate\\Foundation\\Configuration\\Exceptions;
use Illuminate\\Foundation\\Configuration\\Middleware;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        //
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        //
    })->create();
''',
            'bootstrap/providers.php': '''<?php

return [
    App\\Providers\\AppServiceProvider::class,
];
''',
            'app/Providers/AppServiceProvider.php': '''<?php

namespace App\\Providers;

use Illuminate\\Support\\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        //
    }

    public function boot(): void
    {
''' + (MONGO_CONNECTION if mongo else '        //\n') + '''    }
}
''',
            'public/index.php': '''<?php

use Illuminate\\Http\\Request;

define('LARAVEL_START', microtime(true));

if (file_exists($maintenance = __DIR__.'/../storage/framework/maintenance.php')) {
    require $maintenance;
}

require __DIR__.'/../vendor/autoload.php';

(require_once __DIR__.'/../bootstrap/app.php')
    ->handleRequest(Request::capture());
''',
            'routes/web.php': '''<?php

use Illuminate\\Support\\Facades\\Route;

Route::get('/', function () {
    return response()->json(['status' => 'ok', 'framework' => 'laravel']);
});
''',
            'routes/api.php': '''<?php

use Illuminate\\Support\\Facades\\Route;

// routes in this file are served under /api
Route::get('/health', function () {
    return response()->json(['status' => 'ok']);
});
''',
            'routes/console.php': '''<?php

use Illuminate\\Foundation\\Inspiring;
use Illuminate\\Support\\Facades\\Artisan;

Artisan::command('inspire', function () {
    $this->comment(Inspiring::quote());
})->purpose('Display an inspiring quote');
''',
            # CORS for the generated frontend: CORS_ORIGINS is a comma-separated list injected by
            # docker-compose (the real frontend origin); empty = any origin (development only).
            'config/cors.php': '''<?php

$origins = array_values(array_filter(array_map('trim', explode(',', (string) env('CORS_ORIGINS', '')))));

return [
    'paths' => ['api/*'],
    'allowed_methods' => ['*'],
    'allowed_origins' => $origins ?: ['*'],
    'allowed_origins_patterns' => [],
    'allowed_headers' => ['*'],
    'exposed_headers' => [],
    'max_age' => 0,
    'supports_credentials' => false,
];
''',
            'bootstrap/cache/.gitignore': KEEP,
            'storage/logs/.gitignore': KEEP,
            'storage/framework/cache/data/.gitignore': KEEP,
            'storage/framework/sessions/.gitignore': KEEP,
            'storage/framework/views/.gitignore': KEEP,
            'storage/app/.gitignore': KEEP,
        }
