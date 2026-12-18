"""Register workbooks for the reference platform's engagement imports (CONTRACT.md "engagement imports"). Used by build.py.

Each import in entities/<slug>/engagement/imports.yaml is a full workbook: the previous import's
state plus the changes it lists. The columns are the ones the practice's build_register.py writes and
the reference platform's register_import.SCHEMA reads (headers matched by prefix). The FICTIONAL notice is the first
row of every sheet, above the header row, where the importer doesn't read it.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from common import ToolError, load_yaml

RISK_COLS = [("ID", "id"), ("Risk, in plain words", "risk"), ("Finding", "finding"), ("Source", "source"),
             ("Layer", "layer"), ("Origin", "origin"), ("Where", "where"), ("Likelihood (1-3)", "likelihood"),
             ("Impact (1-3)", "impact"), ("Score", None), ("Severity", None), ("Scoring rationale", "rationale"),
             ("Owner (Quillmere)", "owner"), ("Treatment", "treatment"), ("Project", "project"), ("Target", "target"),
             ("Status", "status"), ("Status changed", "status_changed"), ("Evidence", "evidence")]
PROJECT_COLS = [("ID", "id"), ("Project", "project"), ("Risks it closes", "risks"),
                ("Done-state (agreed when it becomes Active)", "done_state"), ("Owner (Quillmere)", "owner"),
                ("Planned months", "planned_months"), ("State", "state"), ("Started", "started"),
                ("Blocked on", "blocked_on"), ("Blocked item owner", "blocked_item_owner"),
                ("Blocked since", "blocked_since"), ("Closed", "closed"), ("Evidence", "evidence")]
CAL_COLS = [("Standing item (Schedule 2, Part A)", "item"), ("Cadence", "cadence"), ("Next due", "next_due"),
            ("Owner", "owner"), ("Record", "record")]
DATE_KEYS = {"target", "status_changed", "started", "blocked_since", "closed", "next_due"}


def plain_notice(entity: dict) -> str:
    return entity["fictional_notice"].replace("**", "").strip()


def resolve_imports(entity: dict, spec: dict) -> list[dict]:
    """[{as_of, version, confirm_removals, risks, projects, calendar, expected}] in order."""
    prof = entity.get("profile") or {}
    risks = {r["id"]: dict(r) for r in entity.get("register_rows", [])}
    projects = [dict(p) for p in prof.get("projects", [])]
    calendar = [dict(c) for c in prof.get("calendar", [])]
    seen_risks = copy.deepcopy(risks)  # the last state of every row ever present, for restores
    out = []
    for i, imp in enumerate(spec.get("imports", [])):
        if i == 0 and imp.get("base") != "entity":
            raise ToolError("engagement imports: the first import must be `base: entity`")
        for rid in imp.get("remove_risks", []):
            if rid not in risks:
                raise ToolError(f"engagement {imp['as_of']}: remove_risks {rid} is not present")
            del risks[rid]
        for rid in imp.get("restore_risks", []):
            if rid in risks or rid not in seen_risks:
                raise ToolError(f"engagement {imp['as_of']}: restore_risks {rid} was not removed")
            risks[rid] = copy.deepcopy(seen_risks[rid])
        for rid, ch in (imp.get("risks") or {}).items():
            if rid not in risks:
                raise ToolError(f"engagement {imp['as_of']}: risk {rid} is not present")
            risks[rid].update(ch)
        for row in imp.get("add_risks", []):
            if row["id"] in risks:
                raise ToolError(f"engagement {imp['as_of']}: risk {row['id']} already present")
            missing = [k for _, k in RISK_COLS if k and k not in row]
            if missing:
                raise ToolError(f"engagement {imp['as_of']}: new risk {row['id']} lacks {missing}")
            risks[row["id"]] = dict(row)
        by_id = {p["id"]: p for p in projects}
        for pid in imp.get("remove_projects", []):
            if pid not in by_id:
                raise ToolError(f"engagement {imp['as_of']}: remove_projects {pid} is not present")
            projects = [p for p in projects if p["id"] != pid]
        by_id = {p["id"]: p for p in projects}
        for pid, ch in (imp.get("projects") or {}).items():
            if pid not in by_id:
                raise ToolError(f"engagement {imp['as_of']}: project {pid} is not present")
            by_id[pid].update(ch)
        for row in imp.get("add_projects", []):
            if row["id"] in by_id:
                raise ToolError(f"engagement {imp['as_of']}: project {row['id']} already present")
            projects.append(dict(row))
        cal_by = {c["item"]: c for c in calendar}
        for title, ch in (imp.get("calendar") or {}).items():
            if title not in cal_by:
                raise ToolError(f"engagement {imp['as_of']}: calendar item {title!r} is not present")
            cal_by[title].update(ch)
        for row in imp.get("add_calendar", []):
            calendar.append(dict(row))
        for rid, row in risks.items():
            seen_risks[rid] = copy.deepcopy(row)
        out.append({
            "as_of": imp["as_of"], "version": imp["version"], "confirm_removals": bool(imp.get("confirm_removals")),
            "risks": [copy.deepcopy(risks[k]) for k in sorted(risks, key=lambda c: int(c.split("-")[1]))],
            "projects": copy.deepcopy(projects), "calendar": copy.deepcopy(calendar),
            "expected": imp.get("expected") or {},
        })
    return out


def _val(key, v):
    from datetime import date
    if v in (None, ""):
        return None
    if key in DATE_KEYS and isinstance(v, str) and v[:1].isdigit():
        return date.fromisoformat(v)
    return v


def write_workbook(path: Path, notice: str, title: str, imp: dict) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font

    def sheet(ws, cols, rows, formulas=False):
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(cols))
        ws.cell(1, 1, notice).alignment = Alignment(wrap_text=True)
        for j, (h, _) in enumerate(cols, 1):
            ws.cell(2, j, h).font = Font(bold=True)
        for i, row in enumerate(rows, 3):
            for j, (_, key) in enumerate(cols, 1):
                if key is None:
                    if formulas and cols[j - 1][0] == "Score":
                        ws.cell(i, j, f"=H{i}*I{i}")
                    elif formulas:
                        ws.cell(i, j, f'=IF(J{i}>=6,"High",IF(J{i}>=3,"Moderate","Low"))')
                    continue
                c = ws.cell(i, j, _val(key, row.get(key)))
                if key in DATE_KEYS and c.value is not None and not isinstance(c.value, str):
                    c.number_format = "yyyy-mm-dd"

    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    ws.cell(1, 1, notice)
    ws.cell(3, 1, title)
    ws.cell(4, 1, "Version")
    ws.cell(4, 2, imp["version"])
    sheet(wb.create_sheet("Risks"), RISK_COLS, imp["risks"], formulas=True)
    sheet(wb.create_sheet("Projects"), PROJECT_COLS, imp["projects"])
    sheet(wb.create_sheet("Calendar"), CAL_COLS, imp["calendar"])
    wb.properties.creator = "synthetic-entities tools/build.py (FICTIONAL)"
    wb.save(path)


def incidents_seed(entity: dict, today: str) -> list[dict]:
    """What to POST to /engagement/incidents before computing a report with `today`: incidents opened by
    then, with closed_on only if it is on or before `today` (status only: no incident text goes to the reference platform)."""
    seed = []
    for i in (entity.get("profile") or {}).get("incidents") or []:
        opened, closed = str(i["opened_on"]), str(i["closed_on"]) if i.get("closed_on") else None
        if opened <= today:
            seed.append({"code": i["code"], "opened_on": opened,
                         "closed_on": closed if closed and closed <= today else None,
                         "paused_queue": bool(i.get("paused_queue", True))})
    return seed


def build_engagement(ent_dir: Path, entity: dict, out: Path) -> None:
    rel = entity.get("engagement_imports")
    if not rel:
        return
    src = (ent_dir / rel).resolve()
    if not src.is_relative_to(ent_dir.resolve()):
        raise ToolError(f"{entity['slug']}: engagement_imports escapes the entity directory")
    spec = load_yaml(src)
    imports = resolve_imports(entity, spec)
    notice = plain_notice(entity)
    edir = out / "engagement"
    edir.mkdir(parents=True, exist_ok=True)
    listing = []
    for imp in imports:
        fname = f"register-{imp['as_of']}.xlsx"
        write_workbook(edir / fname, notice, f"{entity['name']}: risk and project register", imp)
        listing.append({"as_of": imp["as_of"], "file": fname, "version": imp["version"],
                        "confirm_removals": imp["confirm_removals"], "expected": imp["expected"]})
    reports = [dict(r, incidents_seed=incidents_seed(entity, str(r["today"]))) for r in spec.get("reports", [])]
    expected = {"fictional_notice": notice, "entity": entity["slug"], "terms": spec.get("terms"),
                "imports": listing, "reports": reports}
    (edir / "expected.json").write_text(json.dumps(expected, indent=2, default=str) + "\n", encoding="utf-8")


# Required headers, as prefixes (lower case), from the reference platform's register_import.SCHEMA,
# fixed as of PR #113; the fleet session gives notice before it changes). "status"/"state" match exactly.
REQUIRED_HEADERS = {
    "Risks": ["id", "risk", "likelihood", "impact", "=status", "status changed"],
    "Projects": ["id", "project", "done-state", "=state", "started", "blocked on", "blocked since", "closed"],
    "Calendar": ["standing item", "cadence", "next due"],
}
IDENTIFIER_HINTS = [r"\b(?:PATIENT|CLIENT|MEMBER)-\d{2,}\b", r"\bMRN\b", r"\b\d{3}-\d{2}-\d{4}\b", r"\bDOB\b"]


def check_engagement(bdir: Path, profile: dict, denylist, name_res) -> list[str]:
    import re
    from openpyxl import load_workbook
    errors: list[str] = []
    if not profile.get("engagement_imports"):
        return errors
    notice = profile["fictional_notice"].replace("**", "").strip()
    exp_path = bdir / "engagement" / "expected.json"
    if not exp_path.is_file():
        return ["engagement/expected.json missing"]
    exp = json.loads(exp_path.read_text(encoding="utf-8"))
    if exp.get("fictional_notice") != notice:
        errors.append("engagement/expected.json: fictional_notice missing or not the entity's notice")
    hints = [re.compile(h, re.I) for h in IDENTIFIER_HINTS]
    for imp in exp.get("imports", []):
        rel = f"engagement/{imp['file']}"
        p = bdir / "engagement" / imp["file"]
        if not p.is_file():
            errors.append(f"{rel} missing")
            continue
        wb = load_workbook(p)
        for ws in wb.worksheets:
            if (ws.cell(1, 1).value or "").strip() != notice:
                errors.append(f"{rel} {ws.title}: first row is not the FICTIONAL notice")
            if ws.title in REQUIRED_HEADERS:
                heads = [str(c.value).strip().lower() for c in ws[2] if c.value is not None]
                for req in REQUIRED_HEADERS[ws.title]:
                    ok = (req[1:] in heads) if req.startswith("=") else any(h.startswith(req) for h in heads)
                    if not ok:
                        errors.append(f"{rel} {ws.title}: no column for {req.lstrip('=')!r} (the reference platform's import refuses it)")
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    if not isinstance(c.value, str):
                        continue
                    where = f"{rel} {ws.title}!{c.coordinate}"
                    for rx in hints:
                        if rx.search(c.value):
                            errors.append(f"{where}: identifier-like text (engagement records hold roles only)")
                    for rx in name_res:
                        m = rx.search(c.value)
                        if m:
                            errors.append(f"{where}: personal-name pattern {m.group(0)!r}")
                    for _, rx in denylist:
                        m = rx.search(c.value)
                        if m:
                            errors.append(f"{where}: denylist term matched: {m.group(0)!r}")
    return errors
