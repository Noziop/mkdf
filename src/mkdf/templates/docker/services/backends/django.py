from mkdf.templates.docker.base.service_template import DockerService
from typing import List, Dict, Any, Optional
from mkdf.templates.docker.base.db_utils import detect_database_service

class DjangoService(DockerService):
    def get_service_config(self, components: Optional[List[str]] = None) -> Dict[str, Any]:
        if components is None:
            components = []
        
        db_config = detect_database_service(components)
        depends_on = []
        if db_config:
            depends_on.append(db_config['service_name'])

        config = {
            'build': {
                'context': './backend',
                'dockerfile': 'Dockerfile'
            },
            'container_name': '${PROJECT_NAME:-fullstack}-backend',
            'ports': ['8000'],
            'env_file': ['.env'],
            'volumes': ['./backend:/app'],
            'networks': ['app-network']
        }

        if depends_on:
            config['depends_on'] = depends_on

        return config

    def get_dockerfile_content(self):
        return '''FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
'''

    @staticmethod
    def _database_settings(db_config: Dict[str, Any]):
        """Return (DATABASES snippet, requirements) matching the detected database."""
        name = db_config['service_name']
        if name == 'mongodb':
            settings = '''
DATABASES = {
    "default": {
        "ENGINE": "django_mongodb_backend",
        "HOST": "mongodb://%s:%s@mongodb:27017/" % (
            os.environ.get("MONGO_INITDB_ROOT_USERNAME", "user"),
            os.environ.get("MONGO_INITDB_ROOT_PASSWORD", "password"),
        ),
        "NAME": os.environ.get("MONGO_INITDB_DATABASE", "dbname"),
    }
}
DEFAULT_AUTO_FIELD = "django_mongodb_backend.fields.ObjectIdAutoField"
'''
            return settings, ['Django>=5.2,<5.3', 'django-cors-headers>=4.3', db_config['req']['django']]
        engines = {'postgresql': ('postgresql', 'POSTGRES', 'POSTGRES_DB', 5432),
                   'mysql': ('mysql', 'MYSQL', 'MYSQL_DATABASE', 3306),
                   'mariadb': ('mysql', 'MARIADB', 'MARIADB_DATABASE', 3306)}  # Django uses its mysql backend for MariaDB
        engine, prefix, db_var, port = engines[name]
        settings = f'''
DATABASES = {{
    "default": {{
        "ENGINE": "django.db.backends.{engine}",
        "NAME": os.environ.get("{db_var}", "dbname"),
        "USER": os.environ.get("{prefix}_USER", "user"),
        "HOST": "{name}",
        "PORT": {port},
        "PASSWORD": os.environ.get("{prefix}_PASSWORD", "password"),
    }}
}}
'''
        return settings, ['Django>=4.0,<5.0', 'django-cors-headers>=4.3', db_config['req']['django']]

    def get_files(self, components: Optional[List[str]] = None) -> Dict[str, str]:
        if components is None:
            components = []

        db_config = detect_database_service(components)
        requirements = ['Django>=4.0,<5.0', 'django-cors-headers>=4.3']
        if db_config:
            db_settings, requirements = self._database_settings(db_config)
        else:
            db_settings = f'''
DATABASES = {{
    "default": {{
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.path.join(BASE_DIR, "db.sqlite3"),
    }}
}}
'''

        return {
            'manage.py': '''#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "myproject.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)
''',
            'myproject/settings.py': f'''
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-your-secret-key')

DEBUG = os.environ.get('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = ['*']

# comma-separated list injected by docker-compose; empty = allow any origin (dev)
CORS_ALLOWED_ORIGINS = [o for o in os.environ.get('CORS_ORIGINS', '').split(',') if o]
CORS_ALLOW_ALL_ORIGINS = not CORS_ALLOWED_ORIGINS

INSTALLED_APPS = [
    'corsheaders',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'myproject.urls'

TEMPLATES = [
    {{
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {{
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        }},
    }},
]

WSGI_APPLICATION = 'myproject.wsgi.application'
{db_settings}
LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_L10N = True

USE_TZ = True

STATIC_URL = '/static/'
''',
            'myproject/urls.py': '''from django.contrib import admin
from django.http import JsonResponse
from django.urls import path


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path('api/health', health),
    path('admin/', admin.site.urls),
]
''',
            'myproject/wsgi.py': '''
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')

application = get_wsgi_application()
''',
            'requirements.txt': '\n'.join(requirements)
        }