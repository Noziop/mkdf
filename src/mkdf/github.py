"""Publish a freshly generated project to a new GitHub repository, using git and the GitHub CLI (`gh`)."""
import platform
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

from rich.console import Console

console = Console()

GITIGNORE = """# dependencies and build output
node_modules/
vendor/
__pycache__/
*.py[cod]
.venv/
venv/
dist/
build/
.next/
.nuxt/
.angular/

# local configuration (copy .env.example to .env)
.env

# editors and OS
.idea/
.vscode/
.DS_Store
"""

INITIAL_COMMIT_MESSAGE = "chore: initial commit from mkdf"


class GithubError(Exception):
    """Raised when the repository could not be created; the message explains why and what to do."""


def repo_name(project_name: str) -> str:
    """A GitHub-valid repository name: letters, digits, '-', '_' and '.' only."""
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", project_name or "").strip("-.")
    if not name:
        raise GithubError(f"Cannot derive a GitHub repository name from '{project_name}'.")
    return name


def gh_available() -> bool:
    return shutil.which("gh") is not None


def gh_authenticated(cwd: Optional[Path] = None) -> bool:
    """True when `gh auth status` succeeds (always False when gh is missing)."""
    try:
        return subprocess.run(["gh", "auth", "status"], cwd=cwd, capture_output=True, text=True).returncode == 0
    except FileNotFoundError:
        return False


def gh_login() -> bool:
    """Run `gh auth login` attached to the terminal (it is interactive); True once authenticated."""
    try:
        subprocess.run(["gh", "auth", "login"])
    except (FileNotFoundError, KeyboardInterrupt):
        return False
    return gh_authenticated()


def install_hint() -> str:
    """How to install gh on this system. MKDF only suggests the command, it never runs it."""
    system = platform.system()
    if system == "Darwin" and shutil.which("brew"):
        cmd = "brew install gh"
    elif system == "Windows" and shutil.which("winget"):
        cmd = "winget install --id GitHub.cli"
    elif system == "Linux":
        cmd = next((c for tool, c in (("apt", "sudo apt install gh"), ("dnf", "sudo dnf install gh"),
                                      ("pacman", "sudo pacman -S github-cli"), ("zypper", "sudo zypper install gh"))
                    if shutil.which(tool)), None)
    else:
        cmd = None
    link = "https://cli.github.com/"
    return f"{cmd}   (or see {link})" if cmd else f"see {link}"


def _run(args: List[str], cwd: Path, what: str) -> str:
    try:
        result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError:
        raise GithubError(f"'{args[0]}' was not found on your PATH.")
    if result.returncode != 0:
        details = (result.stderr or result.stdout or "").strip()
        raise GithubError(f"{what} failed: {details}" if details else f"{what} failed.")
    return result.stdout


def check_owner(owner: Optional[str]) -> Optional[str]:
    """Validate a GitHub organisation (or user) login; None/empty means your own account."""
    owner = (owner or "").strip()
    if not owner:
        return None
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner) or "--" in owner:
        raise GithubError(f"'{owner}' is not a valid GitHub organisation name (letters, digits and single '-', up to 39 characters).")
    return owner


def check_prerequisites(cwd: Path) -> None:
    if shutil.which("git") is None:
        raise GithubError("git is not installed.")
    if not gh_available():
        raise GithubError(f"The GitHub CLI (gh) is not installed. Install it: {install_hint()}")
    if not gh_authenticated(cwd):
        raise GithubError("You are not logged in to GitHub. Run: gh auth login")


def _init_and_commit(path: Path) -> None:
    """Add a .gitignore (and .env.example), then git init + initial commit on branch main."""
    if not (path / ".gitignore").exists():
        (path / ".gitignore").write_text(GITIGNORE)
    # the generated .env only holds placeholders, but it is local configuration: share a template instead
    env, example = path / ".env", path / ".env.example"
    if env.exists() and not example.exists():
        shutil.copyfile(env, example)

    _run(["git", "init", "-b", "main"], path, "git init")
    _run(["git", "add", "-A"], path, "git add")
    _run(["git", "commit", "-m", INITIAL_COMMIT_MESSAGE], path,
         "git commit (is user.name / user.email configured? try: git config --global user.name 'Your Name')")


def init_repository(project_dir: str) -> None:
    """Local git repository with an initial commit (no GitHub, no `gh` needed): a point to go back to."""
    path = Path(project_dir)
    if shutil.which("git") is None:
        raise GithubError("git is not installed.")
    if (path / ".git").exists():
        raise GithubError(f"{path} is already a git repository; nothing was changed.")
    _init_and_commit(path)


def init_and_report(project_dir: str) -> bool:
    """Run init_repository and print the outcome; returns True on success."""
    console.print("\n🌿 Initialising a local git repository...", style="cyan")
    try:
        init_repository(project_dir)
    except GithubError as e:
        console.print(f"❌ Git step failed: {e}", style="red")
        console.print("The project itself was created; you can run `git init` yourself later.", style="yellow")
        return False
    console.print("✅ Git repository created with an initial commit. Commit as you go; to undo work: "
                  f"cd {project_dir} && git restore . (or git log / git revert).", style="green")
    return True


def publish_to_github(project_dir: str, project_name: str, public: bool = False, owner: Optional[str] = None) -> None:
    """git init + initial commit, then `gh repo create` (private by default) and push.

    The project directory is left untouched on failure, except for the local git
    repository that may have been created before the failing step.
    """
    path = Path(project_dir)
    name = repo_name(project_name)
    owner = check_owner(owner)
    check_prerequisites(path)

    if (path / ".git").exists():
        raise GithubError(f"{path} is already a git repository; nothing was created on GitHub.")

    _init_and_commit(path)

    visibility = "--public" if public else "--private"
    target = f"{owner}/{name}" if owner else name
    _run(["gh", "repo", "create", target, visibility, "--source", ".", "--remote", "origin", "--push",
          "--description", "Generated with MKDF"], path, "gh repo create")


def publish_and_report(project_dir: str, project_name: str, public: bool = False, owner: Optional[str] = None) -> bool:
    """Run publish_to_github and print the outcome; returns True on success."""
    kind = "public" if public else "private"
    where = f" in the {owner.strip()} organisation" if (owner or "").strip() else ""
    console.print(f"\n🐙 Creating a {kind} GitHub repository{where}...", style="cyan")
    try:
        publish_to_github(project_dir, project_name, public, owner)
    except GithubError as e:
        console.print(f"❌ GitHub step failed: {e}", style="red")
        console.print("The project itself was created; you can publish it later with `gh repo create`.", style="yellow")
        return False
    console.print(f"✅ Repository created and pushed ({kind}). See it with: cd {project_dir} && gh repo view --web", style="green")
    return True
