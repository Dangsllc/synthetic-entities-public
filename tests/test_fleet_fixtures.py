"""Fixtures the reference platform's gates and tests read: the dev MANIFEST.yaml per entity (code review R10-5) and the plan 08
client seed."""
import json
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))

import manifest  # noqa: E402

RANK = {"viewer": 0, "analyst": 1, "org_admin": 2}


def test_manifests_are_current_and_dev_only():
    slugs = [p.name for p in (REPO / "entities").iterdir() if (p / "entity.yaml").is_file()]
    with_sets = [s for s in slugs if manifest.build_manifest(REPO, s)]
    assert {"larkfield", "quillmere", "lanternway"} <= set(with_sets)
    for s in with_sets:
        assert not manifest.stale(REPO, s), f"{s}: run tools/manifest.py --entity {s}"
        m = yaml.safe_load((REPO / "entities" / s / "records" / manifest.NAME).read_text())
        assert "FICTIONAL" in m["fictional_notice"] and m["split"] == "dev"
        for kind, k in m["kinds"].items():
            assert sum(k["cases"].values()) == k["files"], (s, kind)  # a set may be empty (Larkfield suspensions)
        assert sum(k["files"] for k in m["kinds"].values()) > 0


def test_manifest_digest_matches_reference_scheme():
    """The same bytes the reference platform's t7_fixtures_sha feeds, per kind."""
    import hashlib
    m = yaml.safe_load((REPO / "entities" / "quillmere" / "records" / manifest.NAME).read_text())
    h = hashlib.sha256()
    d = REPO / "entities" / "quillmere" / "records" / "accounting_request"
    for p in sorted(d.glob("QLM-ACR-D*.yaml")):
        h.update(f"quillmere/accounting_request/{p.name}".encode())
        h.update(p.read_bytes())
    assert m["kinds"]["accounting_request"]["sha256"] == h.hexdigest()


def test_placeholder_access_requests_are_stored_controls():
    """R3-1 as narrowed (the maintainer, 2026-12-15): an access request with a placeholder identifier is stored and checked as
    usual, so it's a control with the rule-decided labels; appended after every planned record."""
    for slug, prefix in (("quillmere", "QLM"), ("larkfield", "LRK")):
        d = REPO / "entities" / slug / "records" / "access_request"
        recs = {p.stem: yaml.safe_load(p.read_text()) for p in sorted(d.glob(f"{prefix}-AR-D*.yaml"))}
        stored = [k for k, r in recs.items() if r["expected"]["case"] == "control:placeholder_identifier_stored"]
        assert stored == sorted(recs)[-3:]
        for k in stored:
            ex = recs[k]["expected"]
            assert "refused" not in ex and ex["control"] is True and ex["verdict"] == "valid"
            assert ex["deadline"]["status"] and recs[k]["form_fields"]["patient_identifier"]
        assert yaml.safe_load((d / "FLAWS.yaml").read_text())["placeholder_identifier_stored"] == stored
