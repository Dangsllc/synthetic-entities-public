#!/usr/bin/env python3
"""Build one entity for one state: python3 tools/build.py <entity> --state <XX|none>.

See CONTRACT.md. Output: build/<entity>-<state>/{profile.json, documents/, expected_findings.json, MAPPING.md}.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import jinja2
import jsonschema

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ToolError, add_root_arg, load_schema, load_yaml, run_main  # noqa: E402
from engagement import build_engagement  # noqa: E402

PLACEHOLDER = "[state]"


class NoState:
    """Stand-in for the state mapping in a `--state none` build.

    Any attribute or item chain returns another NoState; it renders as "[state]",
    is falsy, compares false, and iterates empty, so conditions on it evaluate false.
    """

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return self

    def __getitem__(self, key):
        return self

    def __str__(self):
        return PLACEHOLDER

    __repr__ = __str__

    def __html__(self):
        return PLACEHOLDER

    def __bool__(self):
        return False

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0

    def __contains__(self, item):
        return False

    def __call__(self, *a, **k):
        return self

    def __eq__(self, other):
        return False

    def __ne__(self, other):
        return True

    __hash__ = object.__hash__
    __lt__ = __le__ = __gt__ = __ge__ = lambda self, other: False


def validate(instance, schema: dict, what: str, relax_required: bool = False) -> None:
    if relax_required:
        schema = {k: v for k, v in schema.items() if k != "required"}
    validator = jsonschema.Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    if errors:
        lines = []
        for e in errors[:15]:
            loc = ".".join(str(p) for p in e.absolute_path) or "(top level)"
            lines.append(f"  - {loc}: {e.message}")
        raise ToolError(f"{what} fails schema validation:\n" + "\n".join(lines))


def make_env() -> jinja2.Environment:
    return jinja2.Environment(
        undefined=jinja2.StrictUndefined,
        keep_trailing_newline=True,
        autoescape=False,
    )


def eval_condition(env, cond, ctx: dict, flaw_id: str) -> bool:
    if cond is None:
        return True
    if isinstance(cond, bool):
        return cond
    try:
        result = env.compile_expression(str(cond), undefined_to_none=False)(**ctx)
        return bool(result)
    except jinja2.TemplateSyntaxError as exc:
        raise ToolError(f"planted flaw {flaw_id}: bad condition {cond!r}: {exc}") from exc
    except jinja2.UndefinedError as exc:
        raise ToolError(f"planted flaw {flaw_id}: condition {cond!r} references something undefined: {exc}") from exc


def render_text(env, text: str, ctx: dict, label: str) -> str:
    try:
        return env.from_string(text).render(**ctx)
    except jinja2.UndefinedError as exc:
        raise ToolError(f"{label}: undefined variable: {exc}") from exc
    except jinja2.TemplateSyntaxError as exc:
        raise ToolError(f"{label} line {exc.lineno}: template syntax error: {exc}") from exc


def out_name(file: str) -> str:
    name = Path(file).name
    return name[:-3] if name.endswith(".j2") else name


def build(root: Path, slug: str, state_code: str) -> Path:
    ent_dir = root / "entities" / slug
    entity = load_yaml(ent_dir / "entity.yaml")
    validate(entity, load_schema(root, "entity"), f"{ent_dir / 'entity.yaml'}")
    if entity["slug"] != slug:
        raise ToolError(f"entity.yaml slug {entity['slug']!r} does not match folder {slug!r}")
    if state_code not in entity["supported_states"]:
        raise ToolError(
            f"{slug} does not support state {state_code!r}; supported_states = {entity['supported_states']}"
        )

    arch_path = root / "archetypes" / f"{entity['archetype']}.yaml"
    archetype = load_yaml(arch_path)
    validate(archetype, load_schema(root, "archetype"), str(arch_path))

    state_schema = load_schema(root, "state")
    fed_path = root / "states" / "_federal.yaml"
    federal = load_yaml(fed_path)
    validate(federal, state_schema, str(fed_path), relax_required=True)

    if state_code == "none":
        state = NoState()
        state_json = {"code": "none", "placeholder": PLACEHOLDER}
    elif state_code == "US":
        state = {"code": "US", "name": "United States (50 states + DC)", "multistate": True}
        state_json = state
    else:
        st_path = root / "states" / f"{state_code}.yaml"
        state = load_yaml(st_path)
        validate(state, state_schema, str(st_path))
        if state.get("code") != state_code:
            raise ToolError(f"{st_path}: code is {state.get('code')!r}, expected {state_code!r}")
        state_json = state

    data_ctx = {}
    data_outputs = []
    ent_resolved = ent_dir.resolve()
    for df in entity.get("data_files", []):
        df_id = df["id"]
        if df_id in data_ctx:
            raise ToolError(f"{slug}: duplicate data_file id {df_id!r}")
        src = (ent_dir / df["file"]).resolve()
        if not src.is_relative_to(ent_resolved):
            raise ToolError(f"{slug}: data_file {df_id!r} escapes entity directory: {df['file']}")
        if not src.is_file():
            raise ToolError(f"{slug}: data_file {df_id!r} not found: {src}")
        if src.suffix in (".yaml", ".yml"):
            loaded = load_yaml(src)
        elif src.suffix == ".json":
            try:
                loaded = json.loads(src.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ToolError(f"{src}: invalid JSON: {exc}") from exc
        else:
            raise ToolError(f"{slug}: unsupported data_file extension {src.suffix!r} for {df['file']}")
        out_rel = Path(df["output"])
        if out_rel.is_absolute() or ".." in out_rel.parts:
            raise ToolError(f"{slug}: unsafe data_file output path {df['output']!r}")
        data_ctx[df_id] = loaded
        # The JSON must carry the notice itself: a YAML comment doesn't survive json.dumps. A list becomes
        # {fictional_notice, records}; a mapping without the key gets it first. Templates still see `loaded`.
        notice = entity["fictional_notice"].strip()
        if isinstance(loaded, list):
            out_obj = {"fictional_notice": notice, "records": loaded}
        elif isinstance(loaded, dict) and "fictional_notice" not in loaded:
            out_obj = {"fictional_notice": notice, **loaded}
        else:
            out_obj = loaded
        data_outputs.append((out_rel, out_obj))

    env = make_env()
    ctx = {"state": state, "federal": federal, "entity": entity, "archetype": archetype, "data": data_ctx}

    docs_by_id = {}
    for d in entity["documents"]:
        if d["id"] in docs_by_id:
            raise ToolError(f"{slug}: duplicate document id {d['id']}")
        docs_by_id[d["id"]] = d
    for flaw in entity["planted_flaws"]:
        if flaw["document"] not in docs_by_id:
            raise ToolError(f"{slug}: planted flaw {flaw['id']} names unknown document {flaw['document']!r}")
    for c in entity.get("controls", []):
        if c["document"] not in docs_by_id:
            raise ToolError(f"{slug}: control names unknown document {c['document']!r}")

    out = root / "build" / f"{slug}-{state_code}"
    if out.exists():
        shutil.rmtree(out)
    (out / "documents").mkdir(parents=True)

    for d in entity["documents"]:
        src = ent_dir / d["file"]
        if not src.is_file():
            raise ToolError(f"{slug}: document {d['id']} file not found: {src}")
        text = src.read_text(encoding="utf-8")
        if src.suffix == ".j2":
            text = render_text(env, text, ctx, f"document {d['id']} ({src.name})")
        (out / "documents" / out_name(d["file"])).write_text(text, encoding="utf-8")

    findings = []
    for flaw in entity["planted_flaws"]:
        if eval_condition(env, flaw.get("condition"), ctx, flaw["id"]):
            f = dict(flaw)
            f["document_file"] = out_name(docs_by_id[flaw["document"]]["file"])
            findings.append(f)
    (out / "expected_findings.json").write_text(
        json.dumps({"entity": slug, "state": state_code, "findings": findings}, indent=2) + "\n",
        encoding="utf-8",
    )

    build_revisions(env, ctx, entity, docs_by_id, findings, ent_dir, out)

    profile = dict(entity)
    profile["archetype_definition"] = archetype
    profile["state"] = state_json
    profile["federal"] = federal
    profile["_build"] = {"entity": slug, "state": state_code}
    (out / "profile.json").write_text(json.dumps(profile, indent=2, default=str) + "\n", encoding="utf-8")

    mapping = ent_dir / "MAPPING.md"
    if mapping.is_file():
        text = render_text(env, mapping.read_text(encoding="utf-8"), ctx, "MAPPING.md")
    else:
        text = f"# {entity['name']}: MAPPING\n\n(no MAPPING.md in the entity folder)\n"
    (out / "MAPPING.md").write_text(text, encoding="utf-8")
    for out_rel, loaded in data_outputs:
        dest = out / out_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(loaded, indent=2, default=str) + "\n", encoding="utf-8")
    for rs in entity.get("record_sets", []):
        if rs.get("state") not in (None, state_code):
            continue  # a record set built under one state goes only into that state's build
        src = (ent_dir / rs["dir"]).resolve()
        if not src.is_relative_to(ent_resolved) or not src.is_dir():
            raise ToolError(f"{slug}: record set {rs['kind']!r}: {rs['dir']} missing (run tools/gen_records.py)")
        shutil.copytree(src, out / rs["dir"])
    build_engagement(ent_dir, entity, out)
    if entity.get("baa_documents"):
        src = (ent_dir / entity["baa_documents"]).resolve()
        if not src.is_relative_to(ent_resolved) or not src.is_dir():
            raise ToolError(f"{slug}: baa_documents {entity['baa_documents']} missing (run tools/gen_baa_docs.py)")
        shutil.copytree(src, out / entity["baa_documents"])
    return out


def build_revisions(env, ctx, entity, docs_by_id, findings, ent_dir: Path, out: Path) -> None:
    """Render document revisions (v2, v3...) and write expected_revisions.json (CONTRACT.md "revisions")."""
    revs = entity.get("revisions") or []
    if not revs:
        return
    slug = entity["slug"]
    planted_ids = {f["id"] for f in entity["planted_flaws"]}
    by_doc: dict[str, list[str]] = {}
    for f in findings:
        by_doc.setdefault(f["document"], []).append(f["id"])
    (out / "revisions").mkdir()
    listing = []
    for r in revs:
        doc = r["document"]
        if doc not in docs_by_id:
            raise ToolError(f"{slug}: revision names unknown document {doc!r}")
        src = (ent_dir / r["file"]).resolve()
        if not src.is_relative_to(ent_dir.resolve()) or not src.is_file():
            raise ToolError(f"{slug}: revision file not found: {r['file']}")
        text = src.read_text(encoding="utf-8")
        if src.suffix == ".j2":
            text = render_text(env, text, ctx, f"revision {doc} v{r['version']} ({src.name})")
        name = out_name(r["file"])
        (out / "revisions" / name).write_text(text, encoding="utf-8")
        here = by_doc.get(doc, [])
        bad = [c for c in r.get("closes", []) if c not in here]
        if bad:
            raise ToolError(f"{slug}: revision of {doc} closes {bad}, which aren't expected for this state")
        stray = [k for k in (r.get("persists_as") or {}) if k not in here or k in r.get("closes", [])]
        if stray:
            raise ToolError(f"{slug}: revision of {doc}: persists_as names {stray}, which don't persist in this state")
        for o in r.get("opens", []):
            if o["id"] in planted_ids:
                raise ToolError(f"{slug}: revision of {doc} opens {o['id']}, already a planted flaw id")
        listing.append({
            "document": doc, "version": r["version"],
            "base_file": out_name(docs_by_id[doc]["file"]), "file": name,
            "closes": list(r.get("closes", [])),
            "opens": list(r.get("opens", [])),
            "persists": [f for f in here if f not in r.get("closes", [])],
            "persists_as": {k: " ".join(render_text(env, v, ctx, f"revision {doc} persists_as {k}").split())
                            for k, v in (r.get("persists_as") or {}).items()},
            "control": not r.get("closes") and not r.get("opens"),
            "note": r.get("note", ""),
        })
    (out / "expected_revisions.json").write_text(json.dumps(
        {"entity": slug, "state": ctx["state"]["code"] if isinstance(ctx["state"], dict) else "none",
         "revisions": listing}, indent=2) + "\n", encoding="utf-8")


def list_entities(root: Path) -> list[str]:
    base = root / "entities"
    if not base.is_dir():
        raise ToolError(f"no entities/ folder under {root}")
    return sorted(p.name for p in base.iterdir() if (p / "entity.yaml").is_file())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("entity", nargs="?", help="entity slug")
    ap.add_argument("--state", help="two-letter state code, or 'none'")
    ap.add_argument("--all", action="store_true", help="build every entity in every supported state")
    add_root_arg(ap)
    args = ap.parse_args()
    root = args.root.resolve()

    jobs: list[tuple[str, str]] = []
    if args.all:
        for slug in list_entities(root):
            ent = load_yaml(root / "entities" / slug / "entity.yaml")
            for st in (ent or {}).get("supported_states", []) or []:
                jobs.append((slug, st))
    else:
        if not args.entity or not args.state:
            ap.error("give <entity> --state <XX|none>, or --all")
        jobs.append((args.entity, args.state))

    failures = 0
    for slug, st in jobs:
        try:
            out = build(root, slug, st)
            print(f"built {slug} [{st}] -> {out}")
        except ToolError as exc:
            failures += 1
            print(f"error: {slug} [{st}]: {exc}", file=sys.stderr)
    if args.all:
        print(f"{len(jobs) - failures}/{len(jobs)} builds ok")
    return 2 if failures else 0


if __name__ == "__main__":
    sys.exit(run_main(main))
