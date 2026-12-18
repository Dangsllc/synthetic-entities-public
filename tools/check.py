#!/usr/bin/env python3
"""Check built output: python3 tools/check.py [build dirs ... | --all]. Non-zero exit on any failure.

See CONTRACT.md. The denylist is read from $SYNTH_DENYLIST or the default path below; it is never
copied into this repo and its patterns are never printed (only the text matched in the scanned file).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ToolError, add_root_arg, load_yaml, run_main  # noqa: E402
from elements import AUTH_ELEMENTS, AUTH_REP_ELEMENT, PART2_ELEMENTS, PART2_TPO_ELEMENTS  # noqa: E402
from records import check_fleet_dir, check_kind_dir  # noqa: E402
from engagement import check_engagement  # noqa: E402

ELEMENT_CODES = {
    "consent_part2": {**PART2_ELEMENTS, **PART2_TPO_ELEMENTS},
    "authorization_508": {**AUTH_ELEMENTS, AUTH_REP_ELEMENT[0]: AUTH_REP_ELEMENT[1]},
    "access_request": {},
}

DEFAULT_DENYLIST = ""  # set SYNTH_DENYLIST to a file of regexes (one per line) to screen for names you must avoid
NOTICE_START = "> **FICTIONAL.**"

FIRST_NAMES = """James John Robert Michael William David Richard Joseph Thomas Charles Mary Patricia Jennifer
Linda Elizabeth Barbara Susan Jessica Sarah Karen Nancy Lisa Margaret Betty Sandra Ashley Emily Donna
Carol Michelle Daniel Matthew Anthony Mark Steven Paul Andrew Joshua Kevin Brian George Maria Laura
Amanda Rebecca Sharon Cynthia Kathleen Anna Stephanie Nicole Christopher Jason Eric Jeffrey Ryan""".split()
HONORIFIC = re.compile(r"\b(?:Dr|Mr|Ms|Mrs|Mx)\.\s+[A-Z][a-z]+")
FULLNAME = re.compile(r"\b(?:%s)\s+[A-Z][a-z]{2,}\b" % "|".join(FIRST_NAMES))
MARKERS = ["{{", "{%", "[state]"]


def load_denylist() -> list[tuple[int, re.Pattern]]:
    raw = os.environ.get("SYNTH_DENYLIST") or DEFAULT_DENYLIST
    if not raw:
        print("note: SYNTH_DENYLIST not set; skipping the denylist screen", file=sys.stderr)
        return []
    path = Path(raw).expanduser()
    if not path.is_file():
        raise ToolError(f"denylist not found at {path} (from SYNTH_DENYLIST)")
    pats = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            pats.append((n, re.compile(r"\b(?:%s)\b" % line, re.IGNORECASE)))
        except re.error as exc:
            raise ToolError(f"denylist line {n} is not a valid regex: {exc}") from exc
    if not pats:
        raise ToolError(f"denylist at {path} has no terms; refusing to treat it as a pass.")
    return pats


def last_block(text: str) -> str:
    blocks = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    return blocks[-1] if blocks else ""


def check_notice(text: str, rel: str, errors: list[str]) -> None:
    stripped = text.strip()
    if not stripped:
        errors.append(f"{rel}: document is empty")
        return
    if not stripped.startswith(NOTICE_START):
        errors.append(f"{rel}: does not start with the FICTIONAL notice ({NOTICE_START})")
    if not last_block(text).lstrip().startswith(NOTICE_START):
        errors.append(f"{rel}: does not end with the FICTIONAL notice ({NOTICE_START})")


def resolve_examples_dir(root: Path, entity: dict) -> Path:
    raw = Path(str(entity["examples_dir"])).expanduser()
    if raw.is_absolute():
        return raw
    for base in (root, root / "entities" / entity["slug"]):
        if (base / raw).is_dir():
            return base / raw
    return root / raw


def iter_facts(node, path=""):
    """Yield (name, value, pattern) for fact leaves. A leaf is {value, pattern?} or a scalar with a
    sibling '<key>_pattern'. Scalars without a pattern are yielded with pattern None."""
    if isinstance(node, dict):
        if "value" in node and not isinstance(node["value"], dict):
            yield path, node["value"], node.get("pattern")
            return
        for k, v in node.items():
            if k.endswith("_pattern") and k[: -len("_pattern")] in node:
                continue
            sub = f"{path}.{k}" if path else str(k)
            if isinstance(v, dict):
                yield from iter_facts(v, sub)
            else:
                yield sub, v, node.get(f"{k}_pattern")


def check_facts(root: Path, entity: dict, errors: list[str], warnings: list[str]) -> None:
    if not entity.get("examples_dir"):
        return
    ex = resolve_examples_dir(root, entity)
    if not ex.is_dir():
        errors.append(f"facts: examples_dir {ex} does not exist")
        return
    htmls = sorted(ex.rglob("*.html"))
    if not htmls:
        errors.append(f"facts: no .html files in examples_dir {ex}")
        return
    corpus = [(p, p.read_text(encoding="utf-8", errors="replace")) for p in htmls]
    for name, value, pattern in iter_facts(entity.get("facts") or {}):
        if pattern is None:
            warnings.append(f"facts.{name}: no pattern, not checked")
            continue
        try:
            rx = re.compile(str(pattern).replace("{value}", re.escape(str(value))))
        except re.error as exc:
            errors.append(f"facts.{name}: bad pattern: {exc}")
            continue
        if not any(rx.search(t) for _, t in corpus):
            errors.append(f"facts.{name}: value {value!r} not found in any .html under {ex} (pattern {pattern!r})")


def check_build(root: Path, bdir: Path, denylist) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    prof_path = bdir / "profile.json"
    if not prof_path.is_file():
        return [f"{bdir}: no profile.json (not a build dir?)"], warnings
    profile = json.loads(prof_path.read_text(encoding="utf-8"))
    state_code = (profile.get("_build") or {}).get("state", "")
    docs_dir = bdir / "documents"

    # documents exist + notice + markers
    rendered = {}
    for d in profile.get("documents", []):
        fname = Path(d["file"]).name
        fname = fname[:-3] if fname.endswith(".j2") else fname
        p = docs_dir / fname
        if not p.is_file():
            errors.append(f"document {d['id']}: {fname} missing from build")
            continue
        rendered[fname] = p.read_text(encoding="utf-8")
    ef_path = bdir / "expected_findings.json"
    if not ef_path.is_file():
        errors.append("expected_findings.json missing")
    else:
        for f in json.loads(ef_path.read_text(encoding="utf-8")).get("findings", []):
            if not (docs_dir / f.get("document_file", "")).is_file():
                errors.append(f"planted flaw {f.get('id')}: document {f.get('document_file')!r} missing from build")
    if not (bdir / "MAPPING.md").is_file():
        errors.append("MAPPING.md missing")
    for df in profile.get("data_files", []):
        out_rel = df.get("output", "")
        dp = bdir / out_rel
        if not dp.is_file():
            errors.append(f"data_file {df.get('id')}: {out_rel} missing from build")
            continue
        try:
            dtext = dp.read_text(encoding="utf-8")
            dobj = json.loads(dtext)
        except ValueError as exc:
            errors.append(f"data_file {df.get('id')}: {out_rel} invalid JSON: {exc}")
            continue
        if not (isinstance(dobj, dict) and "FICTIONAL" in str(dobj.get("fictional_notice", ""))):
            errors.append(f"data_file {df.get('id')}: {out_rel} has no fictional_notice key")
        for n, line in enumerate(dtext.splitlines(), 1):
            for m in HONORIFIC.finditer(line):
                warnings.append(f"{out_rel}:{n}: possible personal name: {m.group(0)!r}")
            for m in FULLNAME.finditer(line):
                warnings.append(f"{out_rel}:{n}: possible personal name: {m.group(0)!r}")

    notice = (profile.get("fictional_notice") or "").strip()
    build_state = (profile.get("state") or {}).get("code")
    for rs in profile.get("record_sets", []):
        if rs.get("state") not in (None, build_state):
            continue
        rerrs, _ = check_kind_dir(bdir / rs["dir"], rs["kind"], notice, (HONORIFIC, FULLNAME), denylist,
                                  ELEMENT_CODES)
        errors += rerrs
    errors += check_engagement(bdir, profile, denylist, (HONORIFIC, FULLNAME))
    if profile.get("baa_documents"):
        cd_path = bdir / "baas" / "contract_dates.json"
        spec = json.loads(cd_path.read_text(encoding="utf-8")) if cd_path.is_file() else {"baas": []}
        listed = set()
        for b in spec.get("baas", []):
            rel = b.get("document", "")
            listed.add(rel)
            fp = bdir / rel
            if not fp.is_file():
                errors.append(f"{b.get('id')}: document {rel!r} missing from build")
                continue
            text = fp.read_text(encoding="utf-8")
            check_notice(text, rel, errors)
            d = b["dates"]
            for k in ("executed_date", "effective_date", "term_end_date"):
                if d.get(k) and d[k] not in text:
                    errors.append(f"{rel}: {k} {d[k]} from contract_dates is not stated in the document")
            for m in d.get("modification_dates", []):
                if m not in text:
                    errors.append(f"{rel}: modification {m} from contract_dates is not stated in the document")
            if not d.get("executed_date") and "not dated" not in text:
                errors.append(f"{rel}: record has no executed date but the document doesn't say it is undated")
        for fp in sorted((bdir / profile["baa_documents"]).glob("*.md")):
            rel = f"{profile['baa_documents']}/{fp.name}"
            if rel not in listed:
                errors.append(f"{rel}: no contract_dates entry names this document")
    if profile.get("revisions"):
        rp = bdir / "expected_revisions.json"
        if not rp.is_file():
            errors.append("expected_revisions.json missing")
        else:
            planted = {f["id"]: f for f in profile.get("planted_flaws", [])}
            ef = json.loads(ef_path.read_text(encoding="utf-8")).get("findings", []) if ef_path.is_file() else []
            for r in json.loads(rp.read_text(encoding="utf-8")).get("revisions", []):
                rel = f"revisions/{r['file']}"
                fp = bdir / "revisions" / r["file"]
                if not fp.is_file():
                    errors.append(f"{rel} missing")
                    continue
                text = fp.read_text(encoding="utf-8")
                check_notice(text, rel, errors)
                base = (docs_dir / r["base_file"])
                if base.is_file() and base.read_text(encoding="utf-8") == text:
                    errors.append(f"{rel}: identical to {r['base_file']} (a revision must change the text)")
                for m in MARKERS:
                    if m == "[state]" and state_code == "none":
                        continue
                    if m in text:
                        errors.append(f"{rel}: unresolved template marker {m!r}")
                for n, line in enumerate(text.splitlines(), 1):
                    for rx in (HONORIFIC, FULLNAME):
                        for mm in rx.finditer(line):
                            warnings.append(f"{rel}:{n}: possible personal name: {mm.group(0)!r}")
                doc_flaws = {f["id"] for f in ef if f["document"] == r["document"]}
                for c in r["closes"]:
                    if c not in doc_flaws:
                        errors.append(f"{rel}: closes {c}, not an expected finding of {r['document']} in this build")
                if sorted(r["persists"] + r["closes"]) != sorted(doc_flaws):
                    errors.append(f"{rel}: closes + persists don't equal {r['document']}'s expected findings")
                for o in r["opens"]:
                    if o["id"] in planted:
                        errors.append(f"{rel}: opens {o['id']}, which is already a planted flaw")

    for fname, text in rendered.items():
        rel = f"documents/{fname}"
        check_notice(text, rel, errors)
        for m in MARKERS:
            if m == "[state]" and state_code == "none":
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if m in line:
                    errors.append(f"{rel}:{n}: unresolved template marker {m!r}")
        for n, line in enumerate(text.splitlines(), 1):
            for m in HONORIFIC.finditer(line):
                warnings.append(f"{rel}:{n}: possible personal name: {m.group(0)!r}")
            for m in FULLNAME.finditer(line):
                warnings.append(f"{rel}:{n}: possible personal name: {m.group(0)!r}")
    mtext = (bdir / "MAPPING.md").read_text(encoding="utf-8") if (bdir / "MAPPING.md").is_file() else ""
    for m in ("{{", "{%"):
        for n, line in enumerate(mtext.splitlines(), 1):
            if m in line:
                errors.append(f"MAPPING.md:{n}: unresolved template marker {m!r}")

    # denylist over every file in the build
    for p in sorted(bdir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(bdir)
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for _, rx in denylist:
                m = rx.search(line)
                if m:
                    errors.append(f"{rel}:{n}: denylist term matched: {m.group(0)!r}")

    check_facts(root, profile, errors, warnings)
    return errors, warnings


def check_records_tree(root: Path, base: Path, denylist) -> int:
    """Check DIR/<entity>/records/<kind>/ against each entity's record_sets and notice."""
    if not base.is_dir():
        raise ToolError(f"records tree not found: {base}")
    failed = total = 0
    for edir in sorted(p for p in base.iterdir() if p.is_dir()):
        entity = load_yaml(root / "entities" / edir.name / "entity.yaml")
        notice = entity["fictional_notice"].strip()
        for rs in entity.get("record_sets", []):
            errs, n = check_kind_dir(edir / rs["dir"], rs["kind"], notice, (HONORIFIC, FULLNAME), denylist,
                                     ELEMENT_CODES)
            total += 1
            print(f"{'FAIL' if errs else 'ok'}  {edir.name}/{rs['dir']} ({n} records)")
            for e in errs:
                print(f"  ERROR: {e}")
            failed += bool(errs)
        fdir = edir / "fleet"
        for adir in sorted(p for p in fdir.iterdir() if p.is_dir()) if fdir.is_dir() else []:
            errs, n = check_fleet_dir(adir, adir.name, notice, (HONORIFIC, FULLNAME), denylist)
            total += 1
            print(f"{'FAIL' if errs else 'ok'}  {edir.name}/fleet/{adir.name} ({n} scenarios)")
            for e in errs:
                print(f"  ERROR: {e}")
            failed += bool(errs)
    print(f"{total - failed}/{total} record sets passed")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*", help="build dirs (path, or name under <root>/build)")
    ap.add_argument("--all", action="store_true", help="check every dir under <root>/build")
    ap.add_argument("--records", type=Path, metavar="DIR",
                    help="check a records tree outside the library (e.g. the held-out split): "
                         "DIR/<entity>/records/<kind>/")
    add_root_arg(ap)
    args = ap.parse_args()
    root = args.root.resolve()

    if args.records:
        return check_records_tree(root, args.records.expanduser(), load_denylist())

    targets: list[Path] = []
    if args.all:
        base = root / "build"
        if base.is_dir():
            targets += sorted(p for p in base.iterdir() if p.is_dir())
        if not targets:
            raise ToolError(f"no build dirs under {base}; run tools/build.py first")
    for d in args.dirs:
        p = Path(d)
        if not p.is_dir() and (root / "build" / d).is_dir():
            p = root / "build" / d
        targets.append(p)
    if not targets:
        ap.error("give build dirs or --all")

    denylist = load_denylist()
    failed = 0
    for t in targets:
        errors, warnings = check_build(root, t, denylist)
        status = "FAIL" if errors else "ok"
        print(f"{status}  {t.name}")
        for w in warnings:
            print(f"  warn: {w}")
        for e in errors:
            print(f"  ERROR: {e}")
        failed += bool(errors)
    print(f"{len(targets) - failed}/{len(targets)} build dirs passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_main(main))
