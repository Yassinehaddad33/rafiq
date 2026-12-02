"""Runs the Node checks of the patient page's call and Back-button code."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_call_flow_in_node():
    r = subprocess.run(["node", str(ROOT / "tests" / "js" / "call-flow.test.mjs")], cwd=ROOT, capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
