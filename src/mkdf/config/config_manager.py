import json
import sys
from pathlib import Path
import logging
import os
from typing import Dict, Any, Optional, Union

# Configure logging
logging.basicConfig(level=os.environ.get('MKDF_LOG_LEVEL', 'WARNING').upper(), format='%(asctime)s - %(levelname)s - %(message)s')

CONFIG_DIR = Path.home() / '.config' / 'mkdf'
CONFIG_FILE = CONFIG_DIR / 'config.json'
TEMPLATES_FILE = CONFIG_DIR / 'templates.json'
DEFAULTS_FILE = CONFIG_DIR / 'defaults.json'
WEB_FILE = CONFIG_DIR / 'web.json'

class ConfigManager:
    def __init__(self) -> None:
        self.config: Dict[str, Any] = self._load_default_config()
        self.config.update(self._load_user_config())

    def _load_default_config(self) -> Dict[str, Any]:
        # Define default configuration values
        return {
            "default_project_path": str(Path.home() / "projects"),
            "templates_dir": str(CONFIG_DIR / "templates"),
            "web_port_start": 9500,
            "console_log_level": "WARNING",
            "author_name": "Your Name",
            "author_email": "your.email@example.com",
            "preferred_templates": {
                "backend": "fastapi",
                "frontend": "vue",
                "fullstack": "nextjs"
            }
        }

    def _load_user_config(self) -> Dict[str, Any]:
        if not CONFIG_FILE.exists():
            return {}
        try:
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("the top level must be a JSON object")
            return data
        except (json.JSONDecodeError, ValueError) as e:
            # keep the user's file instead of silently overwriting it at the next save
            bad = CONFIG_FILE.with_name(CONFIG_FILE.name + ".bad")
            try:
                CONFIG_FILE.replace(bad)
                where = f"moved to {bad}"
            except OSError:
                where = "left in place"
            print(f"mkdf: {CONFIG_FILE} is not a valid configuration ({e}); {where}, defaults are used.",
                  file=sys.stderr)
            return {}

    def get(self, key: str, default: Optional[Any] = None) -> Any:
        return self.config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.config[key] = value
        self._save_user_config()

    def _save_user_config(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        # only what differs from the defaults: a default changed in a later version must still apply
        defaults = self._load_default_config()
        overrides = {k: v for k, v in self.config.items() if defaults.get(k, object()) != v}
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(overrides, f, indent=4)
        except IOError as e:
            logging.error(f"Error saving config.json: {e}")

def load_config(file_path: Path) -> Dict[str, Any]:
    """Loads a JSON configuration file."""
    if not file_path.exists():
        return {}
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logging.error(f"Error decoding {file_path.name}: {e}")
        return {}
    except IOError as e:
        logging.error(f"Error reading {file_path.name}: {e}")
        return {}

def save_config(data: Dict[str, Any], file_path: Path) -> None:
    """Saves data to a JSON configuration file."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=4)
    except IOError as e:
        logging.error(f"Error saving {file_path.name}: {e}")