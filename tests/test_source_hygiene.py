import warnings
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src" / "mkdf"


@pytest.mark.parametrize("path", sorted(SRC.rglob("*.py")), ids=lambda p: str(p.relative_to(SRC)))
def test_no_syntax_warning(path):
    """Invalid escape sequences (e.g. PHP namespaces '\\H') become SyntaxErrors in future Pythons."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_no_undefined_names_or_redefinitions():
    """A cleanup once dropped an import and the settings menu crashed with NameError (ruff F821/F811)."""
    import subprocess
    import sys
    ruff = subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True)
    if ruff.returncode != 0:
        pytest.skip("ruff is not installed")
    result = subprocess.run([sys.executable, "-m", "ruff", "check", str(SRC), "--select", "F821,F811,E9",
                             "--no-cache", "--output-format", "concise"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
