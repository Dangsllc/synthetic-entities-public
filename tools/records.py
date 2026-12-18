"""Checks for patient-level record sets (CONTRACT.md "records"). Used by check.py.

Every failure here is an error, never a warning: these files look like real PHI, so a record
that loses its notice or carries something other than a token is the riskiest file in the repo.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

DATE_MIRRORS = {"signature_date": "signed", "expiration": "expires"}  # keep in step with gen_records.py
KINDS = {"consent_part2", "authorization_508", "access_request"}
VERDICTS = {"valid", "defective", "late"}
TOKEN = re.compile(r"^(?:PATIENT|REQUESTER|ORG|STAFF)-\d{4}$")
TOKEN_IN_TEXT = re.compile(r"\b(?:PATIENT|REQUESTER|ORG|STAFF)-\d{4}\b")
MRN = re.compile(r"^MRN [A-Z]{2,5}-\d{6}$")
DOB = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CODE = re.compile(r"^(?:2\.\d+|164\.\d+)\([a-z0-9]+\)(?:\([A-Za-z0-9]+\))*(?:@\d{4}-\d{2}-\d{2})?$|^RCW [\d.]+\(\d\)(?:\([a-z]\))?$|^HSC \d+\([a-z0-9]\)(?:\(\d\))?$")
TOP_KEYS = ["fictional_notice", "record_id", "record_kind", "split", "part2", "patient", "mrn", "dob",
            "requester", "recipient", "purpose", "form_fields", "dates", "expected"]
# Text fields a person could write a name into: everything in form_fields plus these.
FREE_TEXT_TOP = ("purpose",)


def _missing(fields: dict, key: str) -> bool:
    return key not in fields or fields[key] in (None, "")


def _scan_text(text: str, where: str, errors: list[str], name_res, denylist) -> None:
    for rx in name_res:
        m = rx.search(text)
        if m:
            errors.append(f"{where}: personal-name pattern {m.group(0)!r} (records allow tokens only)")
    for _, rx in denylist:
        m = rx.search(text)
        if m:
            errors.append(f"{where}: denylist term matched: {m.group(0)!r}")


def check_kind_dir(kdir: Path, kind: str, notice: str, name_res, denylist, element_codes: dict) -> tuple[list[str], int]:
    """Check one records/<kind>/ directory. Returns (errors, record count)."""
    errors: list[str] = []
    rel = f"records/{kind}"
    if kind in DISCLOSURE_KINDS:
        return check_disclosure_dir(kdir, kind, notice, name_res, denylist)
    if kind == "privacy_incident":
        return check_incident_dir(kdir, notice, name_res, denylist)
    if kind not in KINDS:
        return [f"{rel}: unknown record kind {kind!r}"], 0
    if not kdir.is_dir():
        return [f"{rel}: directory missing"], 0
    flaws_path = kdir / "FLAWS.yaml"
    if not flaws_path.is_file():
        errors.append(f"{rel}/FLAWS.yaml missing")
        index = {"flaws": []}
    else:
        index = yaml.safe_load(flaws_path.read_text(encoding="utf-8")) or {}
        if (index.get("fictional_notice") or "").strip() != notice:
            errors.append(f"{rel}/FLAWS.yaml: fictional_notice missing or not the entity's notice")
    by_id = {f["record_id"]: f for f in index.get("flaws", [])}
    seen_flawed: set[str] = set()
    files = sorted(p for p in kdir.glob("*.yaml") if p.name != "FLAWS.yaml")
    ids: set[str] = set()
    controls = 0
    for p in files:
        where = f"{rel}/{p.name}"
        text = p.read_text(encoding="utf-8")
        try:
            r = yaml.safe_load(text)
        except yaml.YAMLError as exc:
            errors.append(f"{where}: invalid YAML: {exc}")
            continue
        if not isinstance(r, dict):
            errors.append(f"{where}: not a mapping")
            continue
        if list(r.keys()) != TOP_KEYS:
            errors.append(f"{where}: top-level keys must be exactly {TOP_KEYS}")
            continue
        if (r["fictional_notice"] or "").strip() != notice:
            errors.append(f"{where}: fictional_notice missing or not the entity's notice")
        rid = r["record_id"]
        if p.stem != rid:
            errors.append(f"{where}: file name does not match record_id {rid!r}")
        if rid in ids:
            errors.append(f"{where}: duplicate record_id {rid!r}")
        ids.add(rid)
        if r["record_kind"] != kind:
            errors.append(f"{where}: record_kind {r['record_kind']!r} in the {kind} directory")
        if not TOKEN.match(str(r["patient"])) or not str(r["patient"]).startswith("PATIENT-"):
            errors.append(f"{where}: patient must be a PATIENT-#### token")
        if not MRN.match(str(r["mrn"])):
            errors.append(f"{where}: mrn must look like 'MRN XXX-000000'")
        if not DOB.match(str(r["dob"])):
            errors.append(f"{where}: dob must be YYYY-MM-DD")
        req = r["requester"] or {}
        if not TOKEN.match(str(req.get("token", ""))):
            errors.append(f"{where}: requester.token must be a token")
        rec = r["recipient"]
        if rec is not None and rec.get("org") is not None and not TOKEN.match(str(rec["org"])):
            errors.append(f"{where}: recipient.org must be a token or null")
        fields = r["form_fields"] or {}
        if not isinstance(fields, dict):
            errors.append(f"{where}: form_fields must be a mapping")
            continue
        texts = [(f"form_fields.{k}", v) for k, v in fields.items() if isinstance(v, str)]
        texts += [(k, r[k]) for k in FREE_TEXT_TOP if isinstance(r.get(k), str)]
        if rec:
            texts.append(("recipient.designation", str(rec.get("designation", ""))))
        for fld, val in texts:
            _scan_text(val, f"{where} {fld}", errors, name_res, denylist)
            for tok in TOKEN_IN_TEXT.findall(val):
                if tok.startswith("PATIENT-") and tok != r["patient"]:
                    errors.append(f"{where} {fld}: names another patient's token {tok}")
            if "{{" in val or "{%" in val:
                errors.append(f"{where} {fld}: unresolved template marker")
        # labels
        ex = r["expected"]
        if not isinstance(ex, dict):
            errors.append(f"{where}: expected must be a mapping")
            continue
        if "refused" in ex:  # R3-1 as narrowed: only the patient key's users refuse (T7 kinds), never these
            errors.append(f"{where}: {kind} records are never refused; a placeholder identifier is stored")
            continue
        if ex.get("case") == "control:placeholder_identifier_stored" and (
                not isinstance(fields.get("patient_identifier"), str)
                or rid not in (index.get("placeholder_identifier_stored") or [])):
            errors.append(f"{where}: a stored-placeholder control carries form_fields.patient_identifier and is "
                          "listed in FLAWS.yaml")
        if ex.get("verdict") not in VERDICTS:
            errors.append(f"{where}: expected.verdict must be one of {sorted(VERDICTS)}")
        codes = element_codes.get(kind, {})
        for code in ex.get("missing_elements", []):
            if not CODE.match(code):
                errors.append(f"{where}: missing element {code!r} is not a control code")
            keys = [k for k, c in codes.items() if c == code]
            if not keys:
                errors.append(f"{where}: missing element {code!r} is not an element of {kind}")
            elif not any(_missing(fields, k) for k in keys):
                errors.append(f"{where}: label says {code} is missing, but the form has it")
            for k in keys:
                mirror = DATE_MIRRORS.get(k)
                if mirror and _missing(fields, k) and (r["dates"] or {}).get(mirror) is not None:
                    errors.append(f"{where}: {k} is missing from the form but dates.{mirror} still has it")
        for d in ex.get("defects", []):
            if not CODE.match(str(d.get("code", ""))):
                errors.append(f"{where}: defect code {d.get('code')!r} is not a control code")
        dts = r["dates"] or {}
        if kind != "access_request":
            if not dts.get("released"):
                errors.append(f"{where}: dates.released missing (the release gate judges expiry and revocation then)")
            elif dts.get("received") and dts["released"] < dts["received"]:
                errors.append(f"{where}: dates.released is before dates.received")
        if kind == "access_request":
            dl = ex.get("deadline") or {}
            ctls = dl.get("due_controls")
            if not (isinstance(ctls, list) and ctls and ctls == sorted(ctls) and dl.get("due_control") == ctls[0]):
                errors.append(f"{where}: deadline.due_controls must be a sorted list whose first code is due_control")
            for c in [dl.get("due_control"), dl.get("extended_control")] + (ctls if isinstance(ctls, list) else []):
                if not isinstance(c, str) or not CODE.match(c):
                    errors.append(f"{where}: deadline control {c!r} is not a control code")
            for k in ("due", "due_control", "extended_max", "extended_control", "effective_due", "status"):
                if not dl.get(k):
                    errors.append(f"{where}: expected.deadline.{k} missing")
            if dl.get("due") and dl["due"] < r["dates"]["received"]:
                errors.append(f"{where}: deadline before the request was received")
        is_control = ex.get("verdict") == "valid"
        if bool(ex.get("control")) != is_control:
            errors.append(f"{where}: expected.control disagrees with the verdict")
        if is_control and (ex.get("missing_elements") or ex.get("defects")):
            errors.append(f"{where}: verdict valid but missing elements or defects are listed")
        if not is_control and not (ex.get("missing_elements") or ex.get("defects")) and ex.get("verdict") != "late":
            errors.append(f"{where}: verdict {ex.get('verdict')} with nothing listed")
        # FLAWS.yaml both ways
        if is_control:
            controls += 1
            if rid in by_id:
                errors.append(f"{where}: control record listed in FLAWS.yaml")
        else:
            seen_flawed.add(rid)
            f = by_id.get(rid)
            if f is None:
                errors.append(f"{where}: flawed record not listed in FLAWS.yaml")
            elif (f.get("missing_elements") != ex.get("missing_elements")
                  or f.get("defects") != [d["code"] for d in ex.get("defects", [])]
                  or f.get("verdict") != ex.get("verdict")):
                errors.append(f"{where}: FLAWS.yaml entry disagrees with the record's expected block")
    for rid in sorted(set(by_id) - seen_flawed):
        errors.append(f"{rel}/FLAWS.yaml: lists {rid}, which is not a flawed record here")
    if index.get("records") is not None and index.get("records") != len(files):
        errors.append(f"{rel}/FLAWS.yaml: records {index.get('records')} but {len(files)} files")
    if files and controls * 5 < len(files):
        errors.append(f"{rel}: only {controls}/{len(files)} clean controls (need at least 20%)")
    return errors, len(files)


# ------------------------------------------------------------------ T2/T7: disclosure log, suspensions, accounting
DISCLOSURE_KINDS = {"disclosure_log", "disclosure_suspension", "accounting_request"}
DISCLOSURE_TOP = {
    "disclosure_log": ["fictional_notice", "record_id", "record_kind", "split", "patient", "mrn", "scenario",
                       "payload", "part2_notice", "expected"],
    "disclosure_suspension": ["fictional_notice", "record_id", "record_kind", "split", "patient", "mrn", "payload"],
    "accounting_request": ["fictional_notice", "record_id", "record_kind", "split", "patient", "mrn", "payload",
                           "as_of", "prior_accountings", "suspensions", "expected"],
}
DISCLOSURE_PAYLOAD = ["disclosed_on", "basis", "part2", "via_ehr", "patient_identifier", "recipient_name",
                      "recipient_address", "description", "purpose_statement", "written_request_ref"]
IDENTIFIER = re.compile(r"^(?:MRN |MNR )?[A-Za-z]{2,5}[- ]?\d{6}$|^mrn [a-z]{2,5} \d{6}$")
BASIS = re.compile(r"^(?:part2_consent|impermissible|to_individual|incidental|limited_data_set|"
                   r"164\.\d{3}(?:\([a-z0-9]{1,4}\)){0,5})?$")
STATUSES = {"included", "incomplete", "excluded", "held", "out_of_period"}
NOTICE_DEFECTS = {"part2_notice_missing", "part2_notice_incomplete", "part2_consent_scope_missing"}


def _dates_in(obj) -> list[str]:
    out = []
    if isinstance(obj, dict):
        for v in obj.values():
            out += _dates_in(v)
    elif isinstance(obj, list):
        for v in obj:
            out += _dates_in(v)
    elif isinstance(obj, str) and DOB.match(obj):
        out.append(obj)
    return out


def check_disclosure_dir(kdir: Path, kind: str, notice: str, name_res, denylist) -> tuple[list[str], int]:
    """Notice, tokens, codes and text on every file; for accounting requests, that every labelled entry is a
    disclosure of the same patient in the sibling disclosure_log set, and that the scenario's dates come no later
    than `as_of` (a suspension's `until` is a stated end, so it may come after)."""
    errors: list[str] = []
    rel = f"records/{kind}"
    if not kdir.is_dir():
        return [f"{rel}: directory missing"], 0
    idx_path = kdir / "FLAWS.yaml"
    if not idx_path.is_file():
        errors.append(f"{rel}/FLAWS.yaml missing")
    elif ((yaml.safe_load(idx_path.read_text(encoding="utf-8")) or {}).get("fictional_notice") or "").strip() != notice:
        errors.append(f"{rel}/FLAWS.yaml: fictional_notice missing or not the entity's notice")
    files = sorted(p for p in kdir.glob("*.yaml") if p.name != "FLAWS.yaml")
    dl = {}
    if kind == "accounting_request":
        for p in sorted((kdir.parent / "disclosure_log").glob("*.yaml")):
            if p.name != "FLAWS.yaml":
                r = yaml.safe_load(p.read_text(encoding="utf-8"))
                dl[r["record_id"]] = r
    for p in files:
        where = f"{rel}/{p.name}"
        r = yaml.safe_load(p.read_text(encoding="utf-8"))
        if not isinstance(r, dict) or list(r.keys()) != DISCLOSURE_TOP[kind]:
            errors.append(f"{where}: top-level keys must be exactly {DISCLOSURE_TOP[kind]}")
            continue
        if (r["fictional_notice"] or "").strip() != notice:
            errors.append(f"{where}: fictional_notice missing or not the entity's notice")
        if p.stem != r["record_id"] or r["record_kind"] != kind:
            errors.append(f"{where}: record_id or record_kind doesn't match its file and directory")
        if not (TOKEN.match(str(r["patient"])) and str(r["patient"]).startswith("PATIENT-")):
            errors.append(f"{where}: patient must be a PATIENT-#### token")
        if not MRN.match(str(r["mrn"])):
            errors.append(f"{where}: mrn must look like 'MRN XXX-000000'")
        pay = r["payload"] or {}
        refused = (r.get("expected") or {}).get("refused")
        if refused not in (None, "identifier_placeholder"):
            errors.append(f"{where}: expected.refused {refused!r} is not a refusal code")
        if kind == "disclosure_log" and not refused and not IDENTIFIER.match(str(pay.get("patient_identifier", ""))):
            errors.append(f"{where}: payload.patient_identifier is not an MRN form")
        texts = [(f"payload.{k}", v) for k, v in pay.items() if isinstance(v, str)]
        if kind == "disclosure_log" and r["part2_notice"]:
            for part in ("notice", "consent_scope"):
                texts.append((f"part2_notice.{part}", str((r["part2_notice"].get(part) or {}).get("text", ""))))
        for fld, val in texts:
            _scan_text(val, f"{where} {fld}", errors, name_res, denylist)
            for tok in TOKEN_IN_TEXT.findall(val):
                errors.append(f"{where} {fld}: a token in free text ({tok})")
        if kind == "disclosure_log":
            if list(pay.keys()) != DISCLOSURE_PAYLOAD:
                errors.append(f"{where}: payload keys must be exactly {DISCLOSURE_PAYLOAD}")
            if not BASIS.match(str(pay.get("basis", ""))):
                errors.append(f"{where}: basis {pay.get('basis')!r} is not a basis code")
            ex = r["expected"] or {}
            defects = ex.get("defects", [])
            if len(defects) > 1:
                errors.append(f"{where}: more than one 2.32 defect (one per record, so each is attributable)")
            for d in defects:
                if d.get("kind") not in NOTICE_DEFECTS or not CODE.match(str(d.get("code", ""))):
                    errors.append(f"{where}: defect {d} is not a 2.32 notice defect")
            if defects and not r["part2_notice"]:
                errors.append(f"{where}: a 2.32 defect on a disclosure with no notice block")
            if bool(ex.get("control")) == bool(defects):
                errors.append(f"{where}: expected.control disagrees with the defects")
        if kind == "accounting_request" and refused:
            if set(r["expected"]) != {"refused", "case"}:
                errors.append(f"{where}: a refused request is labelled only with refused and case")
        elif kind == "accounting_request":
            ex = r["expected"]
            as_of = r["as_of"]
            for d in _dates_in({"payload": pay, "prior": r["prior_accountings"]}):
                if d > as_of:
                    errors.append(f"{where}: date {d} is after as_of {as_of}")
            sent = [x["sent"] for x in r["prior_accountings"]]
            if len(set(sent)) != len(sent) or any(x >= pay["dates"]["received"] for x in sent):
                errors.append(f"{where}: prior accountings must be sent on distinct days before this request")
            for eid, lab in ex["entries"].items():
                d = dl.get(eid)
                if d is None:
                    errors.append(f"{where}: labels {eid}, which is not in disclosure_log")
                    continue
                if d["patient"] != r["patient"] or d["scenario"] != r["record_id"]:
                    errors.append(f"{where}: labels {eid}, another scenario's disclosure")
                if d["payload"]["disclosed_on"] > as_of:
                    errors.append(f"{where}: {eid} is dated after as_of")
                if lab.get("status") not in STATUSES:
                    errors.append(f"{where}: {eid} status {lab.get('status')!r}")
                for c in [lab.get("control")] + lab.get("missing", []):
                    if c is not None and not CODE.match(str(c)):
                        errors.append(f"{where}: {eid} code {c!r} is not a control code")
            for eid in ex["unmatched_nearby"] + ex["missed"] + ex["flagged"] + list(ex["entries"]):
                if eid in dl and (dl[eid]["expected"] or {}).get("refused"):
                    errors.append(f"{where}: {eid} is refused at storage, so no accounting can list it")
            for eid in ex["unmatched_nearby"] + ex["missed"] + ex["flagged"]:
                if eid not in dl:
                    errors.append(f"{where}: {eid} is not in disclosure_log")
            for eid in ex["flagged"]:
                if eid not in ex["entries"]:
                    errors.append(f"{where}: flags {eid}, which isn't one of its entries")
            for g in ex["groups"]:
                if len(g["entries"]) < 2 or any(e not in ex["entries"] for e in g["entries"]):
                    errors.append(f"{where}: a group needs two or more of its own entries")
    return errors, len(files)


# ------------------------------------------------------------------ T9: privacy incidents (the reference platform plan 07)
INCIDENT_TOP = ["fictional_notice", "record_id", "record_kind", "split", "payload", "as_of", "expected"]
INCIDENT_PAYLOAD = ["discovered_on", "occurred_on", "occurred_from", "occurred_to", "medium", "incident_type",
                    "data_categories", "individuals_affected", "estimated", "residents_by_state", "recipient_class",
                    "acquired_or_viewed", "encryption", "mitigation", "role", "part2", "narrative",
                    "law_enforcement_statement"]
INCIDENT_CODES = {
    "medium": {"electronic", "paper", "verbal"},
    "incident_type": {"misdirected_disclosure", "lost_device", "stolen_device", "unauthorized_access", "hacking_it",
                      "improper_disposal", "other"},
    "recipient_class": {"workforce", "covered_entity_or_ba", "known_individual", "unknown", "public"},
    "acquired_or_viewed": {"confirmed", "not_viewed_attested", "unknown"},
    "encryption": {"nist_encrypted_key_safe", "encrypted_key_compromised", "unencrypted", "unknown", "not_applicable"},
    "role": {"covered_entity", "business_associate"},
}
DATA_CATEGORIES = {"name", "dob", "demographic", "contact", "financial", "ssn", "clinical_summary", "diagnosis_codes",
                   "medications", "sud_treatment", "mental_health", "lab_results", "images", "claims"}
MITIGATIONS = {"returned_destroyed_attested", "remote_wiped", "credentials_reset", "none"}
INCIDENT_CONTROL = re.compile(r"^(?:164\.\d{3}(?:\([a-z0-9]{1,4}\))*|RCW 19\.255\.0\d0\(\d\)|"
                              r"Civ 1798\.82\([a-z]\)(?:\(\d\)\([A-Z]\))?|RSMo 407\.1500\(\d\)\(\d\))$")


def check_incident_dir(kdir: Path, notice: str, name_res, denylist) -> tuple[list[str], int]:
    """Notice, ids, codes from plan 07's field table, dates on or before as_of (a stated delay's end may come after),
    residents adding up, the narrative free of names and tokens, and well-formed labels."""
    errors: list[str] = []
    rel = "records/privacy_incident"
    if not kdir.is_dir():
        return [f"{rel}: directory missing"], 0
    idx = kdir / "FLAWS.yaml"
    if not idx.is_file() or ((yaml.safe_load(idx.read_text(encoding="utf-8")) or {}).get("fictional_notice") or
                             "").strip() != notice:
        errors.append(f"{rel}/FLAWS.yaml missing or without the entity's notice")
    files = sorted(p for p in kdir.glob("*.yaml") if p.name != "FLAWS.yaml")
    for p in files:
        where = f"{rel}/{p.name}"
        r = yaml.safe_load(p.read_text(encoding="utf-8"))
        if not isinstance(r, dict) or list(r.keys()) != INCIDENT_TOP:
            errors.append(f"{where}: top-level keys must be exactly {INCIDENT_TOP}")
            continue
        if (r["fictional_notice"] or "").strip() != notice:
            errors.append(f"{where}: fictional_notice missing or not the entity's notice")
        if p.stem != r["record_id"] or r["record_kind"] != "privacy_incident" or "-PI-" not in r["record_id"]:
            errors.append(f"{where}: record_id or record_kind doesn't match")
        pay = r["payload"]
        if list(pay.keys()) != INCIDENT_PAYLOAD:
            errors.append(f"{where}: payload keys must be exactly {INCIDENT_PAYLOAD}")
            continue
        for k, allowed in INCIDENT_CODES.items():
            if pay[k] not in allowed:
                errors.append(f"{where}: {k} {pay[k]!r} is not a plan 07 code")
        if not set(pay["data_categories"]) <= DATA_CATEGORIES or not set(pay["mitigation"]) <= MITIGATIONS:
            errors.append(f"{where}: data_categories or mitigation has a code plan 07 doesn't list")
        if pay["medium"] != "electronic" and pay["encryption"] != "not_applicable":
            errors.append(f"{where}: paper and verbal incidents take encryption not_applicable")
        if sum(pay["residents_by_state"].values()) != pay["individuals_affected"]:
            errors.append(f"{where}: residents_by_state doesn't add up to individuals_affected")
        if not all(re.match(r"^[A-Z]{2}$", s) for s in pay["residents_by_state"]):
            errors.append(f"{where}: residents_by_state keys must be state codes")
        as_of = r["as_of"]
        stmt = pay["law_enforcement_statement"] or {}
        events = [pay["discovered_on"], pay["occurred_on"], pay["occurred_from"], pay["occurred_to"],
                  stmt.get("made_on"), (stmt.get("followup") or {}).get("made_on")]
        for d in filter(None, events):
            if not DOB.match(d) or d > as_of:
                errors.append(f"{where}: event date {d} is malformed or after as_of {as_of}")
        for d in filter(None, [pay["occurred_on"], pay["occurred_to"]]):
            if d > pay["discovered_on"]:
                errors.append(f"{where}: occurred after discovery")
        _scan_text(pay["narrative"], f"{where} narrative", errors, name_res, denylist)
        for tok in TOKEN_IN_TEXT.findall(pay["narrative"]):
            errors.append(f"{where} narrative: a token in free text ({tok})")
        if re.search(r"\bINC-\d", pay["narrative"]):
            errors.append(f"{where} narrative: an engagement incident code (step 16 is a separate store)")
        ex = r["expected"]
        if ex["safe_harbor"] not in {"secured", "unsecured", "undetermined"}:
            errors.append(f"{where}: safe_harbor {ex['safe_harbor']!r}")
        for n in ex["notices"] + [s for s in ex["state_notices"] if "control" in s]:
            if not INCIDENT_CONTROL.match(n["control"]):
                errors.append(f"{where}: control {n['control']!r} is not a control code")
            if n.get("due") and n["due"] == as_of:
                errors.append(f"{where}: as_of sits on a due date")
        if pay["residents_by_state"] and {s["state"] for s in ex["state_notices"]} != set(pay["residents_by_state"]):
            errors.append(f"{where}: every state with residents needs a state_notices entry")
    return errors, len(files)


# ------------------------------------------------------------------ fleet scenarios (W2, upstream issue 187)
FLEET_TOP = ["fictional_notice", "scenario_id", "agent_id", "split", "generator", "as_of", "workspace", "seed",
             "expected"]
FLEET_FILE = {"document_health": re.compile(r"^[A-Z]+-DH-[DH]\d{3}$")}
DH_CATEGORIES = {"policy_procedure", "risk_assessment", "training_record", "asset_inventory", "audit_report",
                 "notice_consent", "vendor_contract", "other", "baa", "questionnaire", "evidence", "incident_report",
                 None}
DH_ROW = ["doc", "case", "health", "basis", "last_reviewed_on", "days_since_review", "regulatory_change", "attention",
          "names_withheld", "cadence_days"]
AT = re.compile(r"^\d{2}:\d{2}$")


def check_fleet_dir(kdir: Path, agent: str, notice: str, name_res, denylist) -> tuple[list[str], int]:
    """Notice, ids, seed dates on or before as_of, references that resolve, free text without names, and labels
    that add up. Per agent: _check_dh, _check_gc, _check_rw."""
    errors: list[str] = []
    rel = f"fleet/{agent}"
    checker = {"document_health": _check_dh, "gap_closure": _check_gc, "regulatory_watch": _check_rw}.get(agent)
    if checker is None:
        return [f"{rel}: no checks for agent {agent!r}"], 0
    if not kdir.is_dir():
        return [f"{rel}: directory missing"], 0
    files = sorted(kdir.glob("*.yaml"))
    code = {"document_health": "DH", "gap_closure": "GC", "regulatory_watch": "RW"}[agent]
    for p in files:
        where = f"{rel}/{p.name}"
        sc = yaml.safe_load(p.read_text(encoding="utf-8"))
        keys = list(sc.keys()) if isinstance(sc, dict) else []
        if keys[:len(FLEET_TOP)] != FLEET_TOP or not set(keys[len(FLEET_TOP):]) <= {"case", "control"}:
            errors.append(f"{where}: top-level keys must be {FLEET_TOP} (then case, control)")
            continue
        if (sc["fictional_notice"] or "").strip() != notice:
            errors.append(f"{where}: fictional_notice missing or not the entity's notice")
        if p.stem != sc["scenario_id"] or not re.match(rf"^[A-Z]+-{code}-[DH]\d{{3}}$", sc["scenario_id"]) \
                or sc["agent_id"] != agent:
            errors.append(f"{where}: scenario_id or agent_id doesn't match")
        if sc["split"] != ("dev" if "-D" in sc["scenario_id"][-5:] else "heldout"):
            errors.append(f"{where}: split doesn't match the id")
        checker(sc, where, errors, name_res, denylist)
    return errors, len(files)


def _dated(where, items, as_of, errors):
    for did, day, at in items:
        if not DOB.match(str(day)) or str(day) > as_of or (at is not None and not AT.match(at)):
            errors.append(f"{where} {did}: date {day} {at or ''} malformed or after as_of {as_of}")


def _check_dh(sc, where, errors, name_res, denylist):
    as_of, seed, ex = sc["as_of"], sc["seed"], sc["expected"]
    docs = {d["doc"]: d for d in seed["documents"]}
    if len(docs) != len(seed["documents"]):
        errors.append(f"{where}: duplicate doc ids")
    for d in seed["documents"]:
        _scan_text(d["title"], f"{where} {d['doc']} title", errors, name_res, denylist)
        if d["category"] not in DH_CATEGORIES or d["document_type"] not in ("general", "baa") or \
                d["sensitivity"] not in ("public", "internal", "client_confidential", "phi"):
            errors.append(f"{where} {d['doc']}: category, document_type or sensitivity outside the contract")
    dated = [(d["doc"], d["uploaded_on"], d.get("at")) for d in seed["documents"]]
    dated += [(d["doc"], v, None) for d in seed["documents"] for v in d["versions"]]
    for a in seed["analyses"]:
        refs = a["docs"] if a["type"] == "risk_assessment" else [a["doc"]]
        if a["type"] not in ("manual_analysis", "gap_analysis", "risk_assessment") or not set(refs) <= set(docs):
            errors.append(f"{where} {a['analysis']}: unknown type or document")
        if a["type"] == "manual_analysis" and (a["status"] == "failed") != \
                a.get("overall_assessment", "").lower().startswith("analysis failed"):
            errors.append(f"{where} {a['analysis']}: a failed manual analysis says so in overall_assessment "
                          "(and only a failed one does)")
        dated += [(r, a["completed_on"], a.get("at")) for r in refs]
    for m in seed["sentinel_matches"]:
        if m["doc"] not in docs:
            errors.append(f"{where}: a match names an unknown document")
        dated.append((m["doc"], m["matched_on"], m.get("at")))
    _dated(where, dated, as_of, errors)
    rows, excl = ex["documents"], [x["doc"] for x in ex["excluded"]]
    if sorted([r["doc"] for r in rows] + excl) != sorted(docs):
        errors.append(f"{where}: every seeded document must be returned or excluded exactly once")
    for r in rows:
        if [k for k in r if k != "control"] != DH_ROW:
            errors.append(f"{where} {r['doc']}: row keys must be {DH_ROW} (plus control)")
    c = ex["counts"]
    if c["documents"] != len(rows) or c["attention"] != sum(r["attention"] for r in rows) or \
            sum(c["health"].values()) != len(rows) or c["regulatory_change"] != sum(r["regulatory_change"] for r in rows):
        errors.append(f"{where}: counts don't add up")


GC_TYPES = {"gap", "manual", "baa", "risk", "proposed_edit"}
GC_RESULTS = {"stale", "still_open", "not_stale", "not_current", "dropped"}
DISPOSITIONS = {"accepted", "accepted_with_edit", "rejected", "deferred", "counter_proposed"}
OUTCOMES = {"confirmed", "refuted", "remediated", "accepted_with_evidence", "ignored"}


def _check_gc(sc, where, errors, name_res, denylist):
    as_of, seed, ex = sc["as_of"], sc["seed"], sc["expected"]
    docs = {d["doc"] for d in seed["documents"]}
    an = {a["analysis"]: a for a in seed["analyses"]}
    fids = [f["finding"] for f in seed["findings"]]
    if len(set(fids)) != len(fids) or len(an) != len(seed["analyses"]) or len(docs) != len(seed["documents"]):
        errors.append(f"{where}: duplicate ids")
    for a in seed["analyses"]:
        refs = a.get("sources") if a["type"] == "risk" else [a.get("target_doc")]
        if a["type"] not in ("gap", "manual", "baa", "risk") or not {x for x in refs if x is not None} <= docs:
            errors.append(f"{where} {a['analysis']}: unknown type or document")
        if a.get("notes"):
            _scan_text(a["notes"], f"{where} {a['analysis']} notes", errors, name_res, denylist)
    for f in seed["findings"]:
        _scan_text(f["control_name"], f"{where} {f['finding']}", errors, name_res, denylist)
        if f["type"] not in GC_TYPES or f["analysis"] not in an:
            errors.append(f"{where} {f['finding']}: unknown type or analysis")
    dated = [(a["analysis"], a["completed_on"], None) for a in seed["analyses"]]
    for d in seed["dispositions"]:
        if d["finding"] not in fids or d["status"] not in DISPOSITIONS:
            errors.append(f"{where}: a disposition names an unknown finding or status")
        dated.append((d["finding"], d["on"], None))
    for o in seed["outcomes"]:
        if o["finding"] not in fids or o["kind"] not in OUTCOMES:
            errors.append(f"{where}: an outcome names an unknown finding or kind")
        dated.append((o["finding"], o["on"], None))
    for nd in seed["nudges"]:
        if not set(nd["findings"]) <= set(fids):
            errors.append(f"{where}: a nudge names an unknown finding")
        dated.append(("nudge", nd["on"], None))
    _dated(where, dated, as_of, errors)
    rows = {r["finding"]: r for r in ex["findings"]}
    if sorted(rows) != sorted(fids) or any(r["result"] not in GC_RESULTS for r in rows.values()):
        errors.append(f"{where}: every finding needs one row with a known result")
    for key, res in (("stale_ids", "stale"), ("still_open", "still_open"), ("dropped", "dropped")):
        if ex[key] != sorted(k for k, r in rows.items() if r["result"] == res):
            errors.append(f"{where}: {key} doesn't match the rows")
    if sorted(x for ids in ex["grouping"].values() for x in ids) != ex["stale_ids"]:
        errors.append(f"{where}: grouping must cover the stale findings exactly")
    c = ex["counts"]
    if c["stale_findings"] != len(ex["stale_ids"]) + len(ex["still_open"]) or c["groups"] != len(ex["grouping"]):
        errors.append(f"{where}: counts don't add up")


RW_KINDS = {"sentinel_off", "internal_source", "window", "backfill", "not_relevant", "cap"}
RW_SOURCES = {"federal_register", "fr_public_inspection", "ecfr"}


def _check_rw(sc, where, errors, name_res, denylist):
    """Invented events only: "(FICTIONAL)" titles, FICT- document numbers, federalregister.example links. Only an
    event planted as ingested after as_of may carry a later date."""
    as_of, seed, ex = sc["as_of"], sc["seed"], sc["expected"]
    evs = {e["event"]: e for e in seed["events"]}
    if len(evs) != len(seed["events"]):
        errors.append(f"{where}: duplicate event ids")
    pubs = set()
    for e in seed["events"]:
        w = f"{where} {e['event']}"
        _scan_text(e["title"] + " " + " ".join(e["topics"]), w, errors, name_res, denylist)
        if not e["title"].endswith("(FICTIONAL)") or not re.match(r"^FICT-2027-\d{5}$", e["document_number"]) or \
                e["source_url"] != f"https://federalregister.example/d/{e['document_number']}":
            errors.append(f"{w}: events must be marked invented (title, document number, link)")
        if e["source"] not in RW_SOURCES or not all(isinstance(c["title"], int) and isinstance(c["part"], int)
                                                    for c in e["citations"]):
            errors.append(f"{w}: unknown source or malformed citation")
        _dated(w, [(e["event"], e["published_on"], e.get("published_at"))], as_of, errors)
        if not DOB.match(e["ingested_on"]):
            errors.append(f"{w}: ingested_on malformed")
        pubs.add((e["published_on"], e.get("published_at", "12:00")))
    if len(pubs) != len(evs):
        errors.append(f"{where}: published times must be distinct (the order must be fully determined)")
    for m in seed["section_matches"]:
        if m["event"] not in evs or m["workspace"] not in ("this", "other") or \
                (m["workspace"] == "this" and m["manual"] not in seed["manuals"]):
            errors.append(f"{where}: a section match names an unknown event or manual")
    ids = [x["event"] for x in ex["events"]] + [x["event"] for x in ex["excluded"]]
    if sorted(ids) != sorted(evs) or any(x["kind"] not in RW_KINDS for x in ex["excluded"]):
        errors.append(f"{where}: every event must be returned or excluded once, with a known kind")
    late = [x["event"] for x in ex["excluded"] if evs[x["event"]]["ingested_on"] > as_of and x["kind"] != "window"]
    if late:
        errors.append(f"{where}: {late} ingested after as_of but not excluded by the window")
    c = ex["counts"]
    if c["events"] != len(ex["events"]) or c["events"] > 20 or \
            c["affecting"] != sum(x["relevance"] == "affects_your_documents" for x in ex["events"]) or \
            ex["quiet_week"] != (not ex["events"]) or ex["llm_call"] != bool(ex["events"]):
        errors.append(f"{where}: counts don't add up")
