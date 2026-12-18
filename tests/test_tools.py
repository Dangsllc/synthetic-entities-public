import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BUILD = REPO / "tools" / "build.py"
CHECK = REPO / "tools" / "check.py"


def run(script, *args, root=None):
    cmd = [sys.executable, str(script), *args]
    if root is not None:
        cmd += ["--root", str(root)]
    return subprocess.run(cmd, capture_output=True, text=True)


def build(root, state="XX"):
    r = run(BUILD, "testco", "--state", state, root=root)
    assert r.returncode == 0, r.stderr
    return root / "build" / f"testco-{state}"


def findings(bdir):
    data = json.loads((bdir / "expected_findings.json").read_text())
    return [f["id"] for f in data["findings"]]


def test_build_state_includes_conditional_flaw(root):
    b = build(root, "XX")
    assert findings(b) == ["F-1", "F-2"]
    doc = (b / "documents" / "T01-policy.md").read_text()
    assert "Breach window: 30 days (federal 60)" in doc
    assert (b / "documents" / "T02-plain.md").is_file()
    assert (b / "MAPPING.md").is_file()
    prof = json.loads((b / "profile.json").read_text())
    assert prof["state"]["code"] == "XX" and prof["federal"]["hipaa_breach"]["window_days"] == 60


def test_build_none_excludes_conditional_flaw_and_placeholders(root):
    b = build(root, "none")
    assert findings(b) == ["F-1"]
    doc = (b / "documents" / "T01-policy.md").read_text()
    assert "Breach window: [state] days" in doc


def test_unsupported_state_refused(root):
    r = run(BUILD, "testco", "--state", "ZZ", root=root)
    assert r.returncode != 0 and "does not support" in r.stderr


def test_strict_undefined_fails(root):
    t = root / "entities/testco/documents/T01-policy.md.j2"
    t.write_text(t.read_text().replace("window_days }} days", "no_such_key }} days"))
    r = run(BUILD, "testco", "--state", "XX", root=root)
    assert r.returncode != 0 and "undefined" in r.stderr


def test_bad_state_schema_fails(root):
    p = root / "states/XX.yaml"
    p.write_text(p.read_text().replace('{name: Test Act, cite: "TA 1", verified: false}', '{name: Test Act}'))
    r = run(BUILD, "testco", "--state", "XX", root=root)
    assert r.returncode != 0 and "schema" in r.stderr


def test_build_all(root):
    r = run(BUILD, "--all", root=root)
    assert r.returncode == 0, r.stderr
    assert (root / "build/testco-XX").is_dir() and (root / "build/testco-none").is_dir()


def test_check_passes_clean_build(root, denylist):
    b = build(root, "XX")
    r = run(CHECK, str(b), root=root)
    assert r.returncode == 0, r.stdout + r.stderr
    build(root, "none")
    r = run(CHECK, "--all", root=root)
    assert r.returncode == 0, r.stdout + r.stderr  # [state] allowed in the none build


def test_check_fails_on_denylist_term(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text(d.read_text().replace("Plain document.", "Contact ZZFakeClientZz today."))
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0
    assert "T02-plain.md:3" in r.stdout and "ZZFakeClientZz" in r.stdout


def test_check_missing_denylist_is_hard_fail(root, monkeypatch, tmp_path):
    b = build(root, "XX")
    monkeypatch.setenv("SYNTH_DENYLIST", str(tmp_path / "nope.txt"))
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "denylist not found" in r.stderr


def test_check_fails_on_missing_notice(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text("Plain document with no notice.\n")
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "FICTIONAL notice" in r.stdout


def test_check_fails_on_missing_foot_notice(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text("> **FICTIONAL.** Testco Clinic is invented.\n\nBody only.\n")
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "end with" in r.stdout


def test_check_fails_on_leftover_braces(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text(d.read_text().replace("Plain document.", "Left {{ over }}."))
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "unresolved template marker" in r.stdout


def test_check_fails_on_state_placeholder_outside_none(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text(d.read_text().replace("Plain document.", "In [state] law."))
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "[state]" in r.stdout


def test_check_missing_document_fails(root, denylist):
    b = build(root, "XX")
    (b / "documents" / "T02-plain.md").unlink()
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "missing" in r.stdout


def test_facts_consistency(root, denylist):
    ep = root / "entities/testco/entity.yaml"
    ep.write_text(ep.read_text() + """examples_dir: examples
facts:
  findings_total: {value: 27, pattern: '{value} findings'}
""")
    ex = root / "examples"
    ex.mkdir()
    (ex / "a.html").write_text("<p>We report 27 findings.</p>")
    b = build(root, "XX")
    assert run(CHECK, str(b), root=root).returncode == 0
    (ex / "a.html").write_text("<p>We report 26 findings.</p>")
    r = run(CHECK, str(b), root=root)
    assert r.returncode != 0 and "findings_total" in r.stdout


def test_personal_name_is_warning_only(root, denylist):
    b = build(root, "XX")
    d = b / "documents" / "T02-plain.md"
    d.write_text(d.read_text().replace("Plain document.", "Ask Dr. Smith."))
    r = run(CHECK, str(b), root=root)
    assert r.returncode == 0 and "warn" in r.stdout


def test_multistate_us_build_and_data_files(root, denylist):
    ent_dir = root / "entities" / "multico"
    (ent_dir / "documents").mkdir(parents=True)
    (ent_dir / "data").mkdir(parents=True)
    (ent_dir / "data" / "roster.yaml").write_text(
        "- staff_id: PEER-WA-01\n  state: WA\n- staff_id: PEER-DC-01\n  state: DC\n",
        encoding="utf-8",
    )
    (ent_dir / "documents" / "C01-roster.md.j2").write_text(
        "> **FICTIONAL.** Multico is invented.\n\n"
        "Scope: {{ state.name }}\n"
        "{% for r in data.roster %}- {{ r.staff_id }} ({{ r.state }})\n{% endfor %}\n"
        "> **FICTIONAL.** Multico is invented.\n",
        encoding="utf-8",
    )
    (ent_dir / "entity.yaml").write_text(
        """slug: multico
name: Multico Peer Network
archetype: fake-arch
multistate: true
fictional_notice: "**FICTIONAL.** Multico is invented."
supported_states: [US]
data_files:
  - {id: roster, file: data/roster.yaml, output: data/roster.json}
documents:
  - {id: C01, file: documents/C01-roster.md.j2, title: Roster}
planted_flaws:
  - id: F-US-1
    document: C01
    expected_finding: "multistate flaw"
    severity: moderate
    condition: null
    state: [WA, DC]
    control_anchors: [WA_SUPERVISOR_QUALS, DC_REGULATORY_AUTHORITY]
""",
        encoding="utf-8",
    )
    r = run(BUILD, "multico", "--state", "US", root=root)
    assert r.returncode == 0, r.stderr
    b = root / "build" / "multico-US"
    assert (b / "data" / "roster.json").is_file()
    roster = json.loads((b / "data" / "roster.json").read_text())
    assert roster["fictional_notice"].startswith("**FICTIONAL.**")
    assert [row["staff_id"] for row in roster["records"]] == ["PEER-WA-01", "PEER-DC-01"]
    doc = (b / "documents" / "C01-roster.md").read_text()
    assert "PEER-WA-01 (WA)" in doc and "PEER-DC-01 (DC)" in doc
    rc = run(CHECK, str(b), root=root)
    assert rc.returncode == 0, rc.stdout + rc.stderr
