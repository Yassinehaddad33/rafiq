"""Interface languages: every Derja string has French, and only a picked language is remembered."""
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
def test_i18n_node_checks():
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run(["node", str(root / "tests" / "js" / "i18n.test.mjs")], cwd=root, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
