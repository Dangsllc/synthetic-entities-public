"""Document revisions (CONTRACT.md "revisions"): labels resolve per state, and check.py catches drift."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def build(slug, state):
    r = subprocess.run([sys.executable, str(REPO / "tools" / "build.py"), slug, "--state", state],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return REPO / "build" / f"{slug}-{state}"


def revs(bdir):
    return {r["document"]: r for r in json.loads((bdir / "expected_revisions.json").read_text())["revisions"]}


def test_larkfield_labels():
    r = revs(build("larkfield", "none"))
    assert r["D3"]["closes"] == ["G-06"] and r["D3"]["persists"] == [] and not r["D3"]["control"]
    assert r["D7"]["closes"] == ["G-07"] and [o["id"] for o in r["D7"]["opens"]] == ["G-31"]


def test_lanternway_partial_fix_and_control_in_both_states():
    for st in ("WA", "CA"):
        r = revs(build("lanternway", st))
        assert r["T18"]["closes"] == [] and r["T18"]["persists"] == ["R-09"]
        assert r["T04"]["control"] and r["T04"]["persists"] == []


def test_identical_revision_fails_check(tmp_path):
    b = build("larkfield", "none")
    t = tmp_path / "larkfield-none"
    shutil.copytree(b, t)
    shutil.copy(t / "documents" / "D3-redisclosure-statement.md", t / "revisions" / "D3-redisclosure-statement.v2.md")
    r = subprocess.run([sys.executable, str(REPO / "tools" / "check.py"), str(t)], capture_output=True, text=True)
    assert r.returncode == 1 and "identical to" in r.stdout
