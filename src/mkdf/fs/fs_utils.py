from pathlib import Path
import os

def _to_pathlib_path(path_str: str) -> Path:
    """Converts a string path to a pathlib.Path object, expanding user tilde."""
    return Path(os.path.expanduser(path_str))

def expand_tilde(path): # Keeping this for backward compatibility for now
    """Expands the tilde (~) in a path to the user's home directory."""
    return Path(path).expanduser()

class UnsafeOverwriteError(ValueError):
    """Raised when a replacement (--force) would delete a folder the user is standing in or depends on."""


def protected_reason(path) -> "str | None":
    """Why `path` must never be deleted and recreated (None when it may be replaced).

    Symlinks are resolved first. Protected: the filesystem root, your home folder and its
    parents, the current folder and its parents (`mkdf create . x --force` would empty the
    folder you are in).
    """
    target = Path(os.path.realpath(os.path.expanduser(str(path))))

    def inside(anchor: Path) -> bool:
        return target == anchor or target in anchor.parents

    if target == Path(target.anchor):
        return "the filesystem root"
    if inside(Path(os.path.realpath(Path.home()))):
        return "your home folder (or one of its parents)"
    if inside(Path(os.path.realpath(os.getcwd()))):
        return "the current folder (or one of its parents)"
    return None


def check_replaceable(path) -> None:
    """Raise UnsafeOverwriteError if `path` is a protected location (see protected_reason)."""
    reason = protected_reason(path)
    if reason:
        raise UnsafeOverwriteError(
            f"Refusing to replace '{path}': it is {reason}. Create the project in a new sub-folder instead."
        )


FORBIDDEN_DIRS = ("/etc", "/bin", "/usr", "/var", "/root", "/sys", "/proc", "/dev", "/boot",
                  "/lib", "/lib32", "/lib64", "/libx32", "/sbin", "/System", "/private/etc")


def is_path_safe(path: str) -> bool:
    """Checks if a given path is safe to use, avoiding system directories.

    Whole path components are compared (so '/library' or '/etcetera' are fine while '/etc/x' is not),
    after resolving symlinks and '..' (a link to /etc is as forbidden as /etc). The filesystem root
    itself is never a valid target.
    """
    expanded = os.path.expanduser(str(path))
    real = Path(os.path.realpath(expanded))
    if real == Path(real.anchor):
        return False
    # Compare the path as typed (normalised) as well as the resolved one: on macOS /etc and /var are
    # symlinks into /private, so the resolved form alone would not match.
    typed = Path(os.path.normpath(os.path.abspath(expanded)))
    for forbidden in FORBIDDEN_DIRS:
        f = Path(forbidden)
        if real == f or f in real.parents or typed == f or f in typed.parents:
            return False
    windir = os.environ.get("SystemRoot") if os.name == "nt" else None
    if windir:
        w = Path(windir)
        if real == w or w in real.parents:
            return False
    return True
