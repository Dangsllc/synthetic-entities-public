"""Quillmere engagement imports: recompute every label in imports.yaml from the built workbooks.

The rules here are written from the reference platform's documented behaviour (register_import.py and monthly_report.py on, independently of that code. A disagreement means the storyline, the labels or the
reading of the reference platform's rules is wrong: fix the cause, not the number.
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from openpyxl import load_workbook

REPO = Path(__file__).resolve().parent.parent
BDIR = REPO / "build" / "quillmere-WA"


@pytest.fixture(scope="module")
def expected():
    r = subprocess.run([sys.executable, str(REPO / "tools" / "build.py"), "quillmere", "--state", "WA"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads((BDIR / "engagement" / "expected.json").read_text())


def D(v):
    if v is None or v == "":
        return None
    return v.date() if hasattr(v, "date") else date.fromisoformat(str(v)[:10])


def sev(li, im):
    s = li * im
    return "High" if s >= 6 else "Moderate" if s >= 3 else "Low"


def read(file):
    wb = load_workbook(BDIR / "engagement" / file)
    def rows(name):
        ws = wb[name]
        head = [c.value for c in ws[2]]
        return [dict(zip(head, [c.value for c in r])) for r in ws.iter_rows(min_row=3) if r[0].value]
    risks = {r["ID"]: {"status": r["Status"].lower(), "sc": D(r["Status changed"]),
                       "sev": sev(r["Likelihood (1-3)"], r["Impact (1-3)"])} for r in rows("Risks")}
    projects = {}
    for i, p in enumerate(rows("Projects")):
        projects[p["ID"]] = {"state": p["State"].lower(), "started": D(p["Started"]), "closed": D(p["Closed"]),
                             "blocked_since": D(p["Blocked since"]), "planned": p["Planned months"] or 1}
    queued = [k for k, v in projects.items() if v["state"] == "queued"]
    for k in projects:
        projects[k]["qpos"] = queued.index(k) if k in queued else None
    cal = [{"title": c["Standing item (Schedule 2, Part A)"], "next_due": D(c["Next due"]) if str(c["Next due"])[:1].isdigit() else None}
           for c in rows("Calendar")]
    return risks, projects, cal


def diff(prev, cur, as_of):
    """Events one import records, per register_import's docstring rules."""
    pr, pp = prev
    cr, cp = cur
    rev, pev = [], []
    removed_before = diff.removed
    for code, r in cr.items():
        old = pr.get(code)
        if old is None:
            if code in removed_before:
                rev.append({"code": code, "kind": "restored", "occurred_on": as_of, "old": None, "new": r["sev"]})
            elif r["status"] == "closed":
                rev.append({"code": code, "kind": "closed", "occurred_on": r["sc"] or as_of, "old": None, "new": r["sev"]})
            else:
                rev.append({"code": code, "kind": "opened", "occurred_on": r["sc"] or as_of, "old": None, "new": r["sev"]})
            continue
        when = r["sc"] if (r["sc"] and r["sc"] != old["sc"]) else as_of
        if old["status"] != r["status"]:
            kind = "closed" if r["status"] == "closed" else "reopened"
            rev.append({"code": code, "kind": kind, "occurred_on": when, "old": old["sev"], "new": r["sev"]})
        elif old["sev"] != r["sev"]:
            rev.append({"code": code, "kind": "rescored", "occurred_on": when, "old": old["sev"], "new": r["sev"]})
    for code in sorted(set(pr) - set(cr)):
        rev.append({"code": code, "kind": "removed", "occurred_on": as_of, "old": pr[code]["sev"], "new": None})
        diff.removed.add(code)
    key = {"done": "closed", "blocked": "blocked_since", "active": "started"}
    for code, p in cp.items():
        old = pp.get(code)
        if old is None or old["state"] != p["state"]:
            own = p.get(key.get(p["state"], ""), None)
            prevd = old.get(key.get(p["state"], "")) if old else None
            moved = own is not None and (old is None or own != prevd) and not (
                old and old["state"] == "blocked" and p["state"] == "active")
            pev.append({"code": code, "from": old["state"] if old else None, "to": p["state"],
                        "occurred_on": own if moved else as_of})
    for code in sorted(set(pp) - set(cp)):
        pev.append({"code": code, "from": pp[code]["state"], "to": "removed", "occurred_on": as_of})
    return sorted(rev, key=lambda e: e["code"]), sorted(pev, key=lambda e: e["code"])


def norm(events):
    return [{k: (D(v) if k == "occurred_on" else v) for k, v in e.items()} for e in sorted(events, key=lambda e: e["code"])]


# business days: Mon-Fri, US federal holidays (OPM observed dates)
def federal_holidays(y):
    def nth(m, wd, n):
        d = date(y, m, 1) + timedelta(days=(wd - date(y, m, 1).weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    def last_mon(m):
        d = date(y, m + 1, 1) - timedelta(days=1)
        return d - timedelta(days=d.weekday())
    def obs(d):
        return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d
    return {obs(date(y, 1, 1)), nth(1, 0, 3), nth(2, 0, 3), last_mon(5), obs(date(y, 6, 19)), obs(date(y, 7, 4)),
            nth(9, 0, 1), nth(10, 0, 2), obs(date(y, 11, 11)), nth(11, 3, 4), obs(date(y, 12, 25))}


def bdays_between(a, b):
    n, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in federal_holidays(d.year):
            n += 1
    return n


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month)


def finish(projects, tracks, after, paused=False):
    work = []
    for code, p in sorted([(k, v) for k, v in projects.items() if v["state"] in ("active", "blocked")],
                          key=lambda kv: (kv[1]["state"] != "active", kv[1]["started"] or date.max, kv[0])):
        elapsed = months_between(p["started"], after) + 1 if p["started"] else 0
        work.append(max(1, p["planned"] - elapsed))
    for code, p in sorted([(k, v) for k, v in projects.items() if v["state"] == "queued"], key=lambda kv: kv[1]["qpos"]):
        work.append(p["planned"])
    free = [add_months(after.replace(day=1), 2 if paused else 1)] * tracks
    last = None
    for months in work:
        i = min(range(tracks), key=lambda k: free[k])
        f = add_months(free[i], months - 1)
        free[i] = add_months(f, 1)
        last = f if last is None or f > last else last
    return last


def test_events_match_labels(expected):
    diff.removed = set()
    prev = None
    for imp in expected["imports"]:
        risks, projects, _ = read(imp["file"])
        ex = imp["expected"]
        assert ex["counts"]["risks"] == len(risks) and ex["counts"]["projects"] == len(projects)
        if prev is not None:
            rev, pev = diff(prev, (risks, projects), D(imp["as_of"]))
            assert rev == norm(ex["risk_events"]), imp["as_of"]
            assert pev == norm(ex["project_events"]), imp["as_of"]
        prev = (risks, projects)


def test_reports_match_labels(expected):
    terms = expected["terms"]
    by_date = {i["as_of"]: i for i in expected["imports"]}
    for rep in expected["reports"]:
        y, m = map(int, rep["month"].split("-"))
        first = date(y, m, 1)
        last = add_months(first, 1) - timedelta(days=1)
        today = D(rep["today"])
        latest = rep["imports"][-1]
        as_of = D(latest)
        risks, projects, cal = read(by_date[latest]["file"])
        ex = rep["expected"]
        stale = as_of > last + timedelta(days=14) or (as_of < last - timedelta(days=7)
                                                       and min(today, last) > as_of + timedelta(days=7))
        assert stale == ex["stale_warning"], rep
        seed = rep["incidents_seed"]
        for i in seed:
            assert D(i["opened_on"]) <= today and (i["closed_on"] is None or D(i["closed_on"]) <= today), i
        in_month = [i for i in seed if D(i["opened_on"]) <= last and (i["closed_on"] is None or D(i["closed_on"]) >= first)]
        paused = set()
        for i in in_month:
            if i["paused_queue"]:
                d, end = max(D(i["opened_on"]), first), min(D(i["closed_on"]) if i["closed_on"] else last, last)
                while d <= end:
                    if d.weekday() < 5 and d not in federal_holidays(d.year):
                        paused.add(d)
                    d += timedelta(days=1)
        assert {"count": len(in_month), "open": sum(i["closed_on"] is None for i in in_month),
                "queue_paused_business_days": len(paused),
                "items": [{k: i[k] for k in ("code", "opened_on", "closed_on", "paused_queue")} for i in in_month]
                } == ex["incidents"], rep
        open_at_end = any(D(i["opened_on"]) <= last and (i["closed_on"] is None or D(i["closed_on"]) > last)
                          and i["paused_queue"] for i in seed)
        if "work_plan" not in ex:
            continue
        done_now = [k for k, p in projects.items() if p["state"] == "done" and first <= p["closed"] <= last]
        done_before = [k for k, p in projects.items() if p["state"] == "done" and p["closed"] < first]
        counts = {"done_this_month": len(done_now), "done_before": len(done_before),
                  "active": sum(p["state"] == "active" for p in projects.values()),
                  "blocked": sum(p["state"] == "blocked" for p in projects.values()),
                  "remaining": sum(p["state"] == "queued" for p in projects.values())}
        assert counts == ex["work_plan"], rep
        for b in ex.get("blocked", []):
            w = bdays_between(projects[b["code"]]["blocked_since"], min(last, today))
            assert (w, w > terms["client_delay_business_days"]) == (b["waited_business_days"], b["over"]), b
        if "pace" in ex:
            f = finish(projects, {"build": 2}[terms["level"]], last, paused=open_at_end)
            assert open_at_end == ex["pace"]["paused_by_incident"]
            over = months_between(D(terms["work_plan_planned_finish"]), f)
            assert f.strftime("%Y-%m") == ex["pace"]["projected_finish"]
            assert (over <= 0, max(0, over), over > 1) == (
                ex["pace"]["on_plan"], ex["pace"]["months_over_plan"], ex["pace"]["section_2_2_notice"])
        if "register" in ex:
            diff.removed = set()
            evs, prev = [], None
            for d in rep["imports"]:
                rk, pj, _ = read(by_date[d]["file"])
                if prev is not None:
                    evs += diff(prev, (rk, pj), D(d))[0]
                prev = (rk, pj)
            evs = [e for e in evs if first <= e["occurred_on"] <= last]
            reg = ex["register"]
            closed = sorted({e["code"] for e in evs if e["kind"] == "closed"})
            assert (len(closed), ", ".join(closed)) == (reg["closed"]["count"], reg["closed"]["codes"])
            opened = sorted(e["code"] for e in evs if e["kind"] in ("opened", "reopened"))
            assert (len(opened), opened) == (reg["opened"]["count"], reg["opened"]["codes"])
            assert sum(e["kind"] == "rescored" for e in evs) == reg["rescored"]["count"]
            open_now = [r for r in risks.values() if r["status"] == "open"]
            by = {s: sum(r["sev"] == s for r in open_now) for s in ("High", "Moderate", "Low")}
            assert (len(open_now), by) == (reg["open_now"]["count"], reg["open_now"]["by_severity"])
            assert (sum(r["status"] == "closed" for r in risks.values()), len(risks)) == (
                reg["closed_to_date"]["count"], reg["closed_to_date"]["of"])
        if "calendar_due" in ex:
            due = [c["title"] for c in cal if c["next_due"] and first <= c["next_due"] <= last]
            assert due == ex["calendar_due"]


def test_workbooks_carry_notice_and_headers(expected):
    sys.path.insert(0, str(REPO / "tools"))
    from engagement import check_engagement
    prof = json.loads((BDIR / "profile.json").read_text())
    assert check_engagement(BDIR, prof, [], ()) == []


def test_incident_seed_follows_today():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import engagement
    import yaml
    ent = yaml.safe_load((Path(__file__).resolve().parent.parent / "entities/quillmere/entity.yaml").read_text())
    at = lambda t: {i["code"]: i["closed_on"] for i in engagement.incidents_seed(ent, t)}
    assert "INC-03" not in at("2026-12-06")
    assert at("2026-12-10")["INC-03"] is None          # discovered, not yet closed
    assert at("2026-12-22")["INC-03"] == "2026-12-22"
