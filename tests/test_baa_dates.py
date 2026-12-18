"""Lanternway BAA contract dates: recompute every label from 45 CFR 164.532(e) as amended (FR 2026-23429).

Written from the rule's dates, independently of the reference platform's core/baa_transition.py. Automatic renewals count
as renewals (the maintainer, 2026-12-01): a renewal is dated the day after each term ends.
"""
from datetime import date, timedelta
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SPEC = yaml.safe_load((REPO / "entities" / "lanternway" / "baas" / "contract_dates.yaml").read_text())
QUALIFY, W0, W1, GRACE_END = date(2026, 11, 19), date(2027, 1, 19), date(2027, 7, 19), date(2028, 1, 18)


def D(v):
    return date.fromisoformat(v) if v else None


def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    for day in (d.day, 30, 29, 28):
        try:
            return date(d.year + y, m + 1, min(d.day, day))
        except ValueError:
            pass


def renewals(dates, until):
    end = D(dates["term_end_date"])
    if not (dates["auto_renews"] and end and dates["renewal_term_months"]):
        return []
    out, k = [], 0
    while (r := add_months(end, k * dates["renewal_term_months"]) + timedelta(days=1)) <= until:
        out.append(r)
        k += 1
    return out


def status(dates, as_of):
    ex = D(dates["executed_date"])
    if ex is None:
        return {"state": "unknown_dates"}
    if ex >= QUALIFY:
        return {"state": "new_rule_applies", "amend_by": W1.isoformat()}
    mods = sorted(m for m in [D(x) for x in dates["modification_dates"]] + renewals(dates, as_of) if m <= as_of)
    win = [m for m in mods if W0 <= m < W1]
    if win:
        return {"state": "grace_lost_by_modification", "deciding_modification": win[0].isoformat()}
    after = [m for m in mods if m >= W1]
    deciding = after[0] if after and after[0] <= GRACE_END else None
    if deciding or as_of > GRACE_END:
        ends = min(after[0], GRACE_END) if after else GRACE_END
        return {"state": "grace_ended", "grace_until": ends.isoformat(),
                "deciding_modification": deciding.isoformat() if deciding else None}
    return {"state": "in_grace", "grace_until": GRACE_END.isoformat()}


def expiry(dates, review, window):
    if dates["auto_renews"]:
        return "auto_renews"
    end = D(dates["term_end_date"])
    if end is None:
        return "no_term_end"
    if end < review:
        return "expired"
    return "expiring_within_window" if (end - review).days <= window else "ok"


def test_labels_match_rule():
    review = D(SPEC["review_date"])
    states = set()
    for b in SPEC["baas"]:
        assert expiry(b["dates"], review, SPEC["expiring_window_days"]) == b["expected"]["expiry"], b["id"]
        for as_of in SPEC["as_of_dates"]:
            got = status(b["dates"], D(as_of))
            assert got == b["expected"]["transition"][as_of], (b["id"], as_of)
            states.add(got["state"])
    assert states == {"in_grace", "grace_lost_by_modification", "grace_ended", "new_rule_applies", "unknown_dates"}


def test_dates_valid_for_reference_patch():
    """ContractDatesUpdate refuses: executed after today, a modification or term end before executed."""
    for b in SPEC["baas"]:
        d, ex = b["dates"], D(b["dates"]["executed_date"])
        if ex:
            assert ex <= D(SPEC["review_date"])
            assert all(D(m) >= ex for m in d["modification_dates"])
            assert D(d["term_end_date"]) is None or D(d["term_end_date"]) >= ex
