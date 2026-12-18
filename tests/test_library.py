"""Every entity builds for every supported state and passes check.py; nothing points at a private machine."""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TEXT = {".md", ".j2", ".yaml", ".yml", ".json", ".py", ".txt", ".csv"}


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=REPO, capture_output=True, text=True)


def test_every_entity_builds_and_checks(monkeypatch):
    monkeypatch.delenv("SYNTH_DENYLIST", raising=False)
    b = run("tools/build.py", "--all")
    assert b.returncode == 0, b.stdout + b.stderr
    c = run("tools/check.py", "--all")
    assert c.returncode == 0, c.stdout + c.stderr


def test_manifests_are_current():
    r = run("tools/manifest.py", "--check")
    assert r.returncode == 0, r.stdout + r.stderr


def test_no_private_paths():
    bad = re.compile(r"/Users/|/home/[a-z]|~/Dev\b")
    hits = []
    for p in REPO.rglob("*"):
        if p.is_file() and p.suffix in TEXT and not {".git", "build", ".venv"} & set(p.relative_to(REPO).parts):
            for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if bad.search(line) and p.name != "test_library.py":
                    hits.append(f"{p.relative_to(REPO)}:{n}")
    assert not hits, hits


STAMP = re.compile(r"\*\*Test fixture\.\*\* .*Answer key: `(entities/[^`]+)` \([a-z, ]+ `([^`]+)`\)")


def test_every_source_document_is_stamped_and_its_key_resolves():
    seen = 0
    for p in (REPO / "entities").glob("*/**/*.md*"):
        rel = p.relative_to(REPO).parts
        if p.name == "MAPPING.md" or not ({"documents", "revisions"} & set(rel)):
            continue
        stamps = STAMP.findall(p.read_text(encoding="utf-8"))
        assert len(stamps) == 2 and stamps[0] == stamps[1], p
        key, ident = stamps[0]
        assert ident in (REPO / key).read_text(encoding="utf-8"), f"{p}: {ident} not in {key}"
        seen += 1
    assert seen > 0
