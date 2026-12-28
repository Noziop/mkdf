"""Healthchecks for stateful services, so dependants can wait for 'service_healthy'
instead of merely 'started' (a database container is up long before it accepts connections)."""
from typing import Any, Dict, Optional

_COMMON = {'interval': '5s', 'timeout': '5s', 'retries': 20, 'start_period': '10s'}

HEALTHCHECKS: Dict[str, Dict[str, Any]] = {
    'postgresql': {'test': ['CMD-SHELL', 'pg_isready -U ${POSTGRES_USER:-user} -d ${POSTGRES_DB:-dbname}'], **_COMMON},
    'mysql': {'test': ['CMD-SHELL', 'mysqladmin ping -h 127.0.0.1 -uroot -p"$$MYSQL_ROOT_PASSWORD" --silent'], **_COMMON},
    'mariadb': {'test': ['CMD', 'healthcheck.sh', '--connect', '--innodb_initialized'], **_COMMON},
    'mongodb': {'test': ['CMD', 'mongosh', '--quiet', '--eval', "db.adminCommand('ping')"], **_COMMON},
    'redis': {'test': ['CMD', 'redis-cli', 'ping'], **_COMMON},
}


def get_healthcheck(component: str) -> Optional[Dict[str, Any]]:
    check = HEALTHCHECKS.get(component)
    return dict(check) if check else None
