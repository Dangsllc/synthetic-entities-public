import shutil
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def root(tmp_path):
    """A throwaway copy of the fixture library, so builds never touch the repo."""
    dst = tmp_path / "lib"
    shutil.copytree(FIXTURES, dst)
    return dst


@pytest.fixture
def denylist(tmp_path, monkeypatch):
    p = tmp_path / "deny.txt"
    p.write_text("# throwaway test denylist\nzzfakeclientzz\n", encoding="utf-8")
    monkeypatch.setenv("SYNTH_DENYLIST", str(p))
    return p
