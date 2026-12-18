#!/usr/bin/env python3
"""Write or check entities/<slug>/records/MANIFEST.yaml: what the reference platform's gates pin (code review R10-5).

    python3 tools/manifest.py [--entity SLUG] [--check]

One manifest per entity, dev split only (held-out files are never listed or hashed). For each record set:
- `files`: how many dev records (ids ending -Dnnn);
- `sha256`: one digest over the dev files in name order, each fed as "<entity>/<kind>/<file name>" then its bytes:
  the same scheme as the reference platform's `t7_fixtures_sha`, so a gate can compare a kind's digest with one it computes;
- `cases`: records per `expected.case`, and `defects` / `missing_elements`: records per code, so a gate can pin a
  minimum n per stratum.
gen_records.py rewrites it after every dev generation; `--check` (and tests/test_manifest.py) fails when it's stale.

Fleet scenarios (W2, upstream issue 187) get their own manifest, entities/<slug>/fleet/MANIFEST.yaml, one kind per agent_id
(entities/<slug>/fleet/<agent_id>/), hashed the same way. There a case is counted per item: every entry with a
`case` in a list under `expected` (documents, findings, events, excluded), plus a scenario-level `case` where the
scenario has one; `controls` counts the items marked `control: true`, and `by_kind` counts items per `kind` within a
case (document_health's `excluded`: one kind per reason). gen_fleet.py rewrites it.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ToolError, add_root_arg, load_yaml, run_main  # noqa: E402

DEV_FILE = re.compile(r"^[A-Z]+-[A-Z0-9]+-D\d{3}\.yaml$")  # the reference platform's records_store.DEV_FILE
NAME = "MANIFEST.yaml"


def build_manifest(root: Path, slug: str) -> dict | None:
    entity = load_yaml(root / "entities" / slug / "entity.yaml")
    sets = entity.get("record_sets") or []
    if not sets:
        return None
    rdir = root / "entities" / slug / "records"
    kinds = {}
    for rs in sets:
        kind = rs["kind"]
        files = sorted(p for p in (rdir / kind).glob("*.yaml") if DEV_FILE.match(p.name))
        h = hashlib.sha256()
        cases, defects, missing = Counter(), Counter(), Counter()
        for p in files:
            data = p.read_bytes()
            h.update(f"{slug}/{kind}/{p.name}".encode())
            h.update(data)
            ex = (yaml.safe_load(data) or {}).get("expected") or {}
            cases[ex.get("case", "")] += 1
            for d in ex.get("defects") or []:
                defects[d["code"]] += 1
            for m in ex.get("missing_elements") or []:
                missing[m] += 1
        entry = {"files": len(files), "sha256": h.hexdigest(), "cases": dict(sorted(cases.items()))}
        if defects:
            entry["defects"] = dict(sorted(defects.items()))
        if missing:
            entry["missing_elements"] = dict(sorted(missing.items()))
        if rs.get("state"):
            entry["state"] = rs["state"]
        kinds[kind] = entry
    return {"fictional_notice": entity["fictional_notice"].strip(), "entity": slug, "split": "dev",
            "hash": "sha256 over each dev file in name order: '<entity>/<kind>/<file name>' then its bytes",
            "kinds": kinds}


def _digest(base: Path, slug: str, kind: str):
    files = sorted(p for p in (base / kind).glob("*.yaml") if DEV_FILE.match(p.name))
    h = hashlib.sha256()
    for p in files:
        h.update(f"{slug}/{kind}/{p.name}".encode())
        h.update(p.read_bytes())
    return files, h.hexdigest()


def build_fleet_manifest(root: Path, slug: str) -> dict | None:
    fdir = root / "entities" / slug / "fleet"
    agents = sorted(p.name for p in fdir.iterdir() if p.is_dir()) if fdir.is_dir() else []
    if not agents:
        return None
    entity = load_yaml(root / "entities" / slug / "entity.yaml")
    kinds = {}
    for agent in agents:
        files, digest = _digest(fdir, slug, agent)
        cases, controls, by_kind = Counter(), Counter(), {}
        for p in files:
            sc = yaml.safe_load(p.read_bytes()) or {}
            if sc.get("case"):
                cases[sc["case"]] += 1
                controls[sc["case"]] += bool(sc.get("control"))
            for items in (sc.get("expected") or {}).values():
                for it in items if isinstance(items, list) else []:
                    if isinstance(it, dict) and it.get("case"):
                        cases[it["case"]] += 1
                        controls[it["case"]] += bool(it.get("control"))
                        if it.get("kind"):
                            by_kind.setdefault(it["case"], Counter())[it["kind"]] += 1
        entry = {"files": len(files), "sha256": digest, "cases": dict(sorted(cases.items()))}
        if +controls:
            entry["controls"] = dict(sorted((+controls).items()))
        if by_kind:
            entry["by_kind"] = {c: dict(sorted(k.items())) for c, k in sorted(by_kind.items())}
        kinds[agent] = entry
    return {"fictional_notice": entity["fictional_notice"].strip(), "entity": slug, "split": "dev",
            "hash": "sha256 over each dev file in name order: '<entity>/<agent_id>/<file name>' then its bytes",
            "count": "items per case (an item is an entry with a case under expected, or the scenario's own case)",
            "kinds": kinds}


def write_fleet_manifest(root: Path, slug: str) -> Path | None:
    m = build_fleet_manifest(root, slug)
    if m is None:
        return None
    path = root / "entities" / slug / "fleet" / NAME
    path.write_text(dump(m), encoding="utf-8")
    return path


def fleet_stale(root: Path, slug: str) -> bool:
    m = build_fleet_manifest(root, slug)
    if m is None:
        return False
    path = root / "entities" / slug / "fleet" / NAME
    return not path.is_file() or path.read_text(encoding="utf-8") != dump(m)


def dump(obj) -> str:
    return yaml.safe_dump(obj, sort_keys=False, allow_unicode=True, width=110)


def write_manifest(root: Path, slug: str) -> Path | None:
    m = build_manifest(root, slug)
    if m is None:
        return None
    path = root / "entities" / slug / "records" / NAME
    path.write_text(dump(m), encoding="utf-8")
    return path


def stale(root: Path, slug: str) -> bool:
    m = build_manifest(root, slug)
    if m is None:
        return False
    path = root / "entities" / slug / "records" / NAME
    return not path.is_file() or path.read_text(encoding="utf-8") != dump(m)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--entity", help="one entity (default: every entity with record_sets)")
    ap.add_argument("--check", action="store_true", help="fail when a manifest is missing or stale")
    add_root_arg(ap)
    args = ap.parse_args()
    root = args.root.resolve()
    slugs = [args.entity] if args.entity else sorted(p.name for p in (root / "entities").iterdir()
                                                     if (p / "entity.yaml").is_file())
    bad = 0
    for slug in slugs:
        if args.check:
            if stale(root, slug):
                print(f"STALE {slug}: run tools/manifest.py --entity {slug}")
                bad += 1
            if fleet_stale(root, slug):
                print(f"STALE {slug}/fleet: run tools/manifest.py --entity {slug}")
                bad += 1
        else:
            for p in (write_manifest(root, slug), write_fleet_manifest(root, slug)):
                if p:
                    print(f"wrote {p.relative_to(root)}")
    if args.check and bad:
        raise ToolError(f"{bad} manifest(s) stale")
    return 0


if __name__ == "__main__":
    sys.exit(run_main(main))
