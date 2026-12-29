import os
from pathlib import Path

# Well-known files that have no extension: `mkdf proj/Makefile` must create a file, not a folder.
KNOWN_FILENAMES = frozenset(n.lower() for n in (
    "Makefile", "GNUmakefile", "Dockerfile", "Containerfile", "Procfile", "Gemfile", "Rakefile", "Vagrantfile",
    "Jenkinsfile", "Justfile", "Brewfile", "Pipfile", "Caddyfile", "LICENSE", "LICENCE", "COPYING", "README",
    "CHANGELOG", "AUTHORS", "CONTRIBUTORS", "CODEOWNERS",
))


def is_known_filename(name: str) -> bool:
    return os.path.basename(name).lower() in KNOWN_FILENAMES


def is_file_path(path: str) -> bool:
    """
    Correctly detect if path is a file:
    - 'README.md' -> True (file)
    - 'src/' -> False (directory)
    - 'src' -> False (directory, no extension)
    - 'Makefile', 'LICENSE', 'Dockerfile'... -> True (well-known files without extension)
    """
    # A path is a directory if it ends with a slash.
    if path.endswith(os.path.sep):
        return False
    # A path is a file if the last part of the path contains a dot, or is a well-known extensionless file.
    basename = os.path.basename(path)
    if is_known_filename(basename):
        return True
    if '.' in basename and basename.rfind('.') < len(basename) - 1:
        return True
    return False

def is_dir_path(path: str) -> bool:
    """
    Correctly detect directories:
    - Ends with '/' -> True
    - No extension and no '/' -> True
    - Has extension -> False
    """
    return not is_file_path(path)