import sys
import os
from .cli.parsers.main_parser import app
from .cli.commands.web import web
from .cli.ui.panels import print_success_confirmation

app.add_typer(web, name="web", help="Launch the web interface for MKDF (no command = start)")

def is_brace_pattern(arg):
    return "{" in arg or "}" in arg

def is_path(arg):
    # On considère tout ce qui ressemble à un chemin comme un path (pas une commande)
    from .fs.path_analyzer import is_known_filename
    return "/" in arg or "." in arg or is_known_filename(arg)

def _common_location(paths):
    """Deepest folder that contains everything that was created (what the user should `cd` into)."""
    absolute = [os.path.abspath(os.path.expanduser(p)) for p in paths]
    try:
        common = os.path.commonpath(absolute)
    except ValueError:  # different drives
        return os.getcwd()
    return os.path.dirname(common) if os.path.isfile(common) else common


def _apply_configured_log_level():
    """MKDF_LOG_LEVEL wins; otherwise the level chosen in the settings menu; otherwise warnings only."""
    import logging
    if os.environ.get("MKDF_LOG_LEVEL"):
        return
    from .config.config_manager import ConfigManager
    level = str(ConfigManager().get("console_log_level", "WARNING")).upper()
    if level in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
        logging.getLogger().setLevel(level)


def _make_streams_encoding_safe():
    """Never crash on a character the console encoding cannot show (emoji and box drawing on a
    Windows cp1252 stream, e.g. when output is redirected): print a '?' instead."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass


def main():
    """Main entry point for the mkdf CLI application."""
    _make_streams_encoding_safe()
    _apply_configured_log_level()
    args = [a for a in sys.argv[1:] if not a.startswith("-")]

    if not args:
        app()
        return

    force = any(a in ("--force", "-f") for a in sys.argv[1:])

    def try_create(arg):
        """Returns True when it worked (created or already there), False on a real error."""
        from .core import create_simple_path
        try:
            if not create_simple_path(arg, overwrite=force):
                print(f"[SKIP] '{arg}' already exists, left unchanged (use --force to replace it)")
                skipped.append(arg)
            else:
                created.append(arg)
            return True
        except Exception as e:
            print(f"[ERROR] Failed to create '{arg}': {e}")
            return False

    created, skipped = [], []

    def finish(success):
        if success and created:
            project_name = "file structure"
            project_path = _common_location(created)
            print_success_confirmation(project_name, project_path, template_type="custom")
        elif success:
            print("Nothing to do: everything already exists.")
        sys.exit(0 if success else 1)

    # Pattern mode
    if any(is_brace_pattern(a) for a in args):
        from .core import create_from_pattern
        success = True
        for arg in args:
            if is_brace_pattern(arg):
                result = create_from_pattern(arg, overwrite=force)
                if result is None:
                    success = False
                else:
                    created.extend(result[0])
                    skipped.extend(result[1])
            else:
                if not try_create(arg):
                    success = False
        finish(success)

    # Simple path mode
    known_commands = {"create", "web"}
    if all(is_path(a) for a in args) and args[0] not in known_commands:
        success = True
        for arg in args:
            if not try_create(arg):
                success = False
        finish(success)

    app()

if __name__ == '__main__':
    main()
