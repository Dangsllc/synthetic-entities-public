# Build contract (for everyone writing into this repo)

> Everything in this repo is FICTIONAL. Read RULES.md before writing anything.

This file fixes the formats, so parts of the repo can be built in parallel. If you need to change a format, report it to the lead. Don't change it on your own.

**Approved formats (the maintainer, 2026-12-16).** Six sections below are approved as written on that date: records (D8), disclosure log and accounting (T2 + T7), privacy incidents (T9), placeholder identifiers (R3-1), what the tool under test pins (MANIFEST) and fleet scenarios (W2). Each is marked under its heading. From now on a change to one of them is a versioned edit: add a line `Format vN (date, who approved): what changed` under the section's marker, bump the generator version or growth label that writes it, and tell the tool's fleet sessions before the change merges.

## Layout
```
archetypes/<slug>.yaml
entities/<slug>/entity.yaml
entities/<slug>/documents/<ID>-<name>.md.j2     Jinja2 templates; plain Markdown when nothing varies
entities/<slug>/MAPPING.md                      human table (kept from the originals, updated)
entities/<slug>/records/<kind>/<id>.yaml         patient-level records (generated; see "records" below)
states/_federal.yaml
states/<XX>.yaml                                two-letter code; "none" means no state file
tools/build.py  tools/check.py  tools/gen_records.py  tools/gen_disclosures.py  tools/gen_incidents.py  tools/manifest.py  tools/records.py
schema/*.schema.json                            JSON Schema (draft 2020-12) for the three YAML kinds
build/<entity>-<state>/                         output, gitignored
```

## archetypes/<slug>.yaml
```yaml
slug: lgbtq-community-health
title: ...
constant_practices: [ ... ]          # strings; what is stable across states
size_range: {staff: [20, 200], sites: [2, 6]}
toggles:                             # each toggle: id, description, default, turns_on (regimes/vendors/docs)
  - id: housing_dv
    default: true
    turns_on: {regimes: [vawa, hmis], documents: [vawa-procedure, hmis-consent], vendors: []}
documents: [ {id: npp-current, title: ...}, ... ]
vendors: [ {role: ehr, generic_name: "cloud EHR"}, ... ]   # generic only, never a brand
typical_gaps: [ {id: no-risk-analysis, description: ...}, ... ]
```

## entities/<slug>/entity.yaml
```yaml
slug: quillmere
name: Quillmere Community Health
archetype: bh-agency-integrated
fictional_notice: "<one-paragraph notice, the wording from RULES.md with the name filled in>"
supported_states: [WA]               # Larkfield: [none]
profile:                             # free-form but structured: staff, sites, services, compliance_owner, payers, systems, triggers
  staff: 85
  sites: [{id: S1, town: Cobbet Falls, kind: ...}]
toggles: {housing_dv: false, ...}    # booleans, only for archetypes that define toggles
toggle_values: {peer_recovery: referral_only}   # multi-valued toggles (archetype gives `values` + `default_value`)
facts:                               # canonical numbers that rendered examples must match (check.py compares)
  findings_total: 27
  findings_by_severity: {high: 4, moderate: 11, low: 12}
register_rows: [ ... ]               # Quillmere: the canonical rows from build_register.py, verbatim fields
documents:
  - id: N01
    file: documents/N01-vendor-inventory.md.j2
    title: ...
planted_flaws:
  - id: R-02                          # the finding ID in the deliverable
    document: N02
    where: "short locator"
    expected_finding: "what the tool under test should report"
    severity: moderate
    condition: null                   # federal, always expected
  - id: R-11
    document: N06
    condition: "state.breach.ag_notice.required"    # Jinja expression; expected only when it evaluates true for the build's state
controls: [ {document: N04, what: "should come back clean"} ]
links: [ {to: larkfield, relation: "receives Part 2 records under consent (N05b)"} ]
```

## states/<XX>.yaml and _federal.yaml
Every leaf that states a rule carries `cite` and `verified` (bool). Keys, all required (use null when the state has nothing):
```yaml
code: WA
name: Washington
confidentiality_statute: {name: ..., cite: "RCW 70.02", verified: false}
minor_consent: {age: 13, scope: "outpatient mental health", cite: ..., verified: false}
parent_access_rule: {summary: ..., cite: ..., verified: false}
shield_law: {exists: true, summary: ..., cite: ..., verified: false}
sensitive_ehr_rule: {summary: ..., cite: ..., verified: false}   # or null
breach: {window_days: 30, ag_notice: {required: true, threshold: 500}, phi_follows_hipaa: true, cite: ..., verified: false}
consumer_health_data_law: {name: ..., cite: ..., verified: false}   # or null
web_privacy_law: {...} | null
telehealth_rule: {summary: ..., cite: ..., verified: false}
licensing_agency: {name: ..., bh_rules_cite: ..., verified: false}
access_deadline_days: {days: 15, cite: ..., verified: false}
medicaid_chw_benefit: {exists: true, summary: ..., verified: false}
peer_supervision: {cite: ..., verified: false} | null
sources: [ "path or URL each cite came from" ]
```
Templates get `state` (this mapping) and `federal` (_federal.yaml) and `entity` (and `data` if `data_files` is declared). With `--state none`, `state` is a mapping whose values all render as "[state]" placeholders. That's how Larkfield builds. With `--state US` (multistate entities operating across jurisdictions without a single-state overlay), `build.py` does not read `states/US.yaml` and instead passes `state = {code: "US", name: "United States (50 states + DC)", multistate: true}`.

## build.py
`python3 tools/build.py <entity> --state <XX|US|none>` writes `build/<entity>-<state>/`:
- `profile.json`: entity.yaml merged with the archetype and with the resolved state and federal layers.
- `documents/*.md`: rendered templates, with StrictUndefined (an undefined variable is an error).
- `expected_findings.json`: planted_flaws whose condition is null or true for this state, each with its document filename.
- `MAPPING.md`: a resolved copy.
- Optional `data_files` outputs (e.g., `data/roster.json`, `data/supervisors.json`), exposed to templates under `data.<id>` as loaded. The JSON carries the notice itself: a list is written as `{fictional_notice, records: [...]}`, and a mapping gets a `fictional_notice` key if it has none (the maintainer, 2026-12-14). `check.py` fails a data file without it.

It refuses a state that isn't in `supported_states`. `--all` builds every entity in every supported state.

## records (patient-level, D8): entities/<slug>/records/<kind>/

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._
Generated by `tools/gen_records.py --entity <slug> [--split dev|heldout|both]`, never hand-edited. Labels come by construction: each record starts as a complete, valid form, then known elements are removed or dates shifted, and `expected` says exactly what was done. To change a label, change the generator and regenerate. `tests/test_records.py` fails when the committed dev split differs from the generator's output.
```
entity.yaml:
  records_prefix: LRK                  # 2-5 capitals; record ids and MRNs use it
  records_part2: true                  # access requests are for Part 2 records
  record_sets: [{kind: consent_part2, dir: records/consent_part2}, ...]
                                       # optional `state: CA` builds the set under that state and copies it only
                                       # into that state's build (needed when supported_states has more than one)
                                       # kinds: consent_part2 (42 CFR 2.31), authorization_508 (45 CFR 164.508),
                                       #        access_request (45 CFR 164.524 + state law: WA RCW 70.02.080, CA HSC 123110),
                                       #        disclosure_log, disclosure_suspension, accounting_request, privacy_incident (see below)
records/<kind>/<record_id>.yaml        one record per file; the dev split only
records/<kind>/FLAWS.yaml              index of every flawed record; check.py compares it with each record, both ways
```
One record, top-level keys in this order:
```yaml
fictional_notice: "<the entity's notice>"   # in every file, so a copied record still carries it
record_id: LRK-CP2-D001                     # <prefix>-<CP2|A508|AR>-<D|H><nnn>
record_kind: consent_part2
split: dev                                  # dev here; heldout only in a private repository
part2: true
patient: PATIENT-0001                       # tokens only (RULES.md rule 3)
mrn: MRN LRK-007919                         # realistic-looking, invented; trips the tool's fleet/identifiers.py
dob: '1971-03-02'                           # invented
requester: {token: REQUESTER-0001 | PATIENT-0001, role: ...}
recipient: {designation: <generic role>, org: ORG-0001 | null} | null   # null when the form names none
purpose: <text> | null
form_fields: {<element key>: <text>}        # a missing element is absent or ""; access_request adds request_type: copy | inspect
dates: {signed, received, released, expires, revoked}
                                            # signed/expires are null when that form field is missing (expires is also null
                                            # for an event-based expiration); released = the date the disclosure is made.
                                            # access_request: {received, extension_notices: [{sent, new_due, reason_stated}], responded, as_of}
expected:                                   # labels; the tool's request_form projection never returns this block
  verdict: valid | defective | late
  missing_elements: [<the tool under test KB control code>]       # e.g. 2.31(a)(3), 164.508(c)(1)(v)
  defects: [{code: <control code>, kind: expired | expiration_before_signature | revoked | counseling_notes_combined
                                         | compound_psychotherapy_notes | insufficient_element | extension_notice_after_deadline
                                         | second_extension | extension_beyond_maximum}]
  deadline: null | {due, due_control, due_controls, extended_max, extended_control, effective_due,
                    status: on_time | late | open_within_deadline | open_overdue, rule_version: current | 2027-07-19,
                    state_rule: WA | CA | unresolved}
                                            # due_control and extended_control are always one code (a string);
                                            # due_controls is always a sorted list: one code, or both codes when two
                                            # rules fall on the same date (the maintainer, 2026-12-14: cite both). due_control
                                            # is due_controls[0]
  assumptions: [<text>]                     # rule readings the maintainer still has to check; empty once he confirms them
  case: <generator case id>
  control: true | false                     # true exactly when verdict is valid
```
Element keys to control codes are fixed in `tools/gen_records.py` (`PART2_ELEMENTS`, `PART2_TPO_ELEMENTS`, `AUTH_ELEMENTS`). Codes match `control_code` in the tool's `42cfr_part2.json` and `hipaa_part_164.json`, including the `@2027-07-19` versions; state codes are written as `RCW 70.02.080(1)` and `HSC 123110(b)(1)`.

**Rule readings the maintainer confirmed** (2026-12-13/14), so no longer in `assumptions`: the rule version goes by the received date; calendar-day deadlines don't move off weekends or holidays; the earliest applicable deadline governs, and where state law has no extension (CA) none is available; WA working days skip RCW 1.16.050 holidays (observed dates); 2.31(a)(4)(iii) and (a)(10) apply only to TPO consents. CA (the maintainer, upstream issue 193, 2026-12-16, "adopt (b)(1), pin (a)"): 123110(b)(1)'s 15 days are calendar days, with the last day rolled forward past a weekend or CCP 135 judicial holiday (`ca_judicial_holidays`, mirroring the tool's `records_rules`); that reading is adopted and has left `assumptions`. CA labels still carry one: 123110(a)'s working days are weekdays with the holiday list open (CA records avoid every date that could be a CA holiday, so the holiday list can't change a label).

**Judged at release.** Expiry (164.508(b)(2)(i), 2.31(c)(1)) and revocation (164.508(b)(2)(iii), 2.31(c)(3)) apply when the disclosure is made, so labels judge them at `dates.released`; the tool's release gate passes `as_of = dates.released` (falling back to `received`). Cases `defect:expired_before_release` and `defect:revoked_before_release` are valid at receipt and defective at release.

**Insufficient elements (T6, the tool's RR3 gate).** Purpose (2.31(a)(5), 164.508(c)(1)(iv)) and expiration (2.31(a)(7), 164.508(c)(1)(v)), each with two sub-types (`no_purpose`, `wider_purpose`, `no_event_expiration`, `discretion_expiration`), case `defect:insufficient_<element>:<sub-type>`, one defect and nothing else per record. **Sufficiency controls (T8, generator v3):** the sufficient twin of each sub-type, case `control:sufficient_<purpose|expiration>:<specific_purpose|narrow_purpose|event_expiration|purpose_event_expiration>`, 28 per stratum in dev (14 per sub-type). Each is a complete valid form (`defects: []`) whose judged element no rule settles: no date, no "N days/years after signing", no harbor wording ("at the request of", "none" on a TPO consent), no treatment-end wording. Purpose controls keep a dated expiration; expiration controls keep an ordinary specific purpose, and in Part 2 a non-TPO one. the tool under test bounds the false-flag rate on them (95% Wilson upper bound <= 0.10). They replace v2's `control:specific_purpose` and `control:event_expiration`. The dev wording is in `gen_records.py`; the held-out wording is in `heldout_phrases.yaml` beside `SEED`, never in this repo. **Growth (`growth: "1"` in FLAWS.yaml's generator block):** the second half of each sub-type's records (7 of 14 in dev; 56 recall cases and 56 controls per kind in dev) is appended after the original plan from its own random stream (seed material plus `:growth-v4`), numbered on from the last planned id and with tokens from 1001 up, so every earlier record, its id and the seed (generator v3) are byte-identical and `access_request` ids do not move.

`build.py` copies each record set into `build/<entity>-<state>/records/<kind>/` unchanged.

## disclosure log and accounting requests (D8 T2 + T7): entities/<slug>/records/{disclosure_log,disclosure_suspension,accounting_request}/

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._
Generated by `tools/gen_disclosures.py` (called from `gen_records.py`; its own version and random stream, so the request records above don't move). Larkfield (Part 2) and Quillmere (HIPAA) declare the three sets together. Fleet step 17 (`disclosure_accounting`, plan 06, DA1-DA5 defaults) reads them; its 17.3 gate is labels only, every label must match.

Each **accounting request is one scenario**: one patient, that patient's disclosures, any suspension that covers them and any earlier accounting.
```
disclosure_log/<PFX>-DL-<D|H>nnn.yaml
  fictional_notice, record_id, record_kind, split, patient (token), mrn, scenario (its accounting request id),
  payload:   exactly the tool's store_disclosure fields: disclosed_on, basis (a code), part2, via_ehr, patient_identifier,
             recipient_name, recipient_address, description, purpose_statement, written_request_ref ("" = absent)
  part2_notice: null | {notice: {kind: statement_1|statement_2|none, text}, consent_scope: {kind: copy|explanation|none, text}}
             on Larkfield Part 2 consented (part2_consent, 164.506) disclosures only (T2, 42 CFR 2.32)
  expected:  {defects: [{code, kind}], case, control}. 2.32 notice defects only, one per record:
             part2_notice_missing 2.32(a), part2_notice_incomplete 2.32(a)(1)(i|ii|iii) (that item cut),
             part2_consent_scope_missing 2.32(b). No notice check for now (the maintainer, 2026-12-14): a small, unscored set; no accounting label depends on these.
disclosure_suspension/<PFX>-DS-<D|H>nnn.yaml
  fictional_notice, record_id, record_kind, split, patient, mrn,
  payload:   the tool's store_suspension fields: agency (written as the disclosures name it), kind written|oral, made_on,
             until, followup_made_on, followup_until, statement, patient_identifier. Always one patient.
accounting_request/<PFX>-ACR-<D|H>nnn.yaml
  fictional_notice, record_id, record_kind, split, patient, mrn,
  payload:   {patient_identifier, dates: {received, period_start?, extension_noticed?}}
  as_of:     the gate passes it as today (suspension holds and deadline status depend on it). Every event date in
             the scenario is on or before it; a suspension's until is a stated end and may come after.
  prior_accountings: [{received, sent}]   the seed makes each a released accounting request, decided at `sent`
  suspensions: [DS ids]
  expected:  entries {DL id: {status included|incomplete|excluded|held|out_of_period, control?, missing (codes),
             confirmed?}}, groups [{entries, control}], deadline {due, due_control, extended_max, extended_control,
             status}, fee {free, control}, period {from, to, part2_from}, counts, flagged (entry ids the draft
             should raise for a person), general_problems (count, no id), unmatched_nearby (any disclosure in the log
             one edit from the request's identifier, in the six years before receipt; Part 2 included),
             missed (this patient's disclosures logged under an identifier neither matched nor one edit away), case
```
Identifiers match after normalizing: NFKC and upper case; one leading "MRN" label dropped when a separator (space, `:`, `#`, `.`, `-`) or a digit follows it; then letters and digits only, falling back to the unstripped form if nothing is left (the maintainer, 2026-12-14; the tool's `normalize_identifier` as reviewed in PR #163). So "MRN QLM-123456", "mrn: qlm 123456" and "QLM-123456" are one patient, but "MRNQLM123456" is not (label glued to a letter); "QLM-123465" is one edit away (nearby); "MNR QLM-123456" is three edits away (missed).
```
```
Rules (unverified until the maintainer checks them): 164.528(a)(1) six years and (a)(1)(i)-(viii) exclusions by basis code ((ix) left out: it can't be dated realistically); 2.25(a) three years for consented Part 2 disclosures and 2.25(b) TPO ones only through an EHR, `confirmed: false` (DA5); (a)(2) written suspension for its stated period, oral for 30 days unless a written one follows; (b)(2)(ii)-(iv) elements, a written request standing in for the purpose only under 164.512 or 164.502(a)(2)(ii), a missing address not a gap ("if known"); (b)(3) groups; (c)(1) 60 days plus 30 by a timely notice; (c)(2) first in 12 months free. No date sits on an exact boundary. `tests/test_disclosures.py` recomputes every label from the records alone. The 20% clean-control rule doesn't apply to these kinds (scenarios, not pass/fail forms).

## privacy incidents (D8 T9): entities/<slug>/records/privacy_incident/

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._
Generated by `tools/gen_incidents.py` (called from `gen_records.py`; its own version and random stream). Quillmere (WA covered entity) and Larkfield (Part 2) declare it. Fleet step 16 (`breach_risk_assessment`, the tool under test plan 07 at reads it; its gate (B3 default) is labels only. Readings agreed with the fleet session on 2026-12-14.
```
privacy_incident/<PFX>-PI-<D|H>nnn.yaml
  fictional_notice, record_id, record_kind, split,
  payload:   exactly plan 07's privacy_incidents fields: discovered_on, occurred_on | occurred_from + occurred_to,
             medium (electronic|paper|verbal), incident_type, data_categories (codes, `name` and `dob` separate; never values),
             individuals_affected, estimated, residents_by_state {XX: n} (adds up), recipient_class,
             acquired_or_viewed, encryption (not_applicable for paper and verbal), mitigation (codes), role
             (covered_entity|business_associate), part2, narrative (fictional, roles only; the agent never sees it),
             law_enforcement_statement null | {kind: written, made_on, until} | {kind: oral, made_on, followup?: {made_on, until}}
  as_of:     the gate's today. Every event date is on or before it; a statement's `until` may come after.
  expected:  safe_harbor secured|unsecured|undetermined, possible_exception (164.402-breach(1)(i|ii|iii) or null:
             never granted, B1), notices [{to, control, due, states?, status, assumptions}], hhs {route
             immediate|annual_log|none, due}, media {required, states}, state_notices [{state, to?, control?, due?,
             due_rule?, deemed_by?, status, reason?, assumptions?}] (one or more per state with residents, never
             empty), facts_missing (encryption, acquired_or_viewed, individuals_affected), gate, case
             status: open_within_deadline | open_overdue | open_no_fixed_deadline | deemed | not_required | not_modelled
```
Rules (unverified until counsel checks them, plan 07 D4); each label names the plan 07 decision it rests on in `assumptions`:
- Secured only when electronic and `nist_encrypted_key_safe`; encryption `unknown` is `undetermined` and notices are computed anyway. Possible exceptions: (i) workforce + unauthorized_access; (ii) covered_entity_or_ba + misdirected_disclosure; (iii) known_individual + misdirected_disclosure + not_viewed_attested + returned_destroyed_attested.
- 164.404(b) and 164.406(b) 60 calendar days from discovery; media when more than 500 residents of one state; 164.408(b) with the individual notice at 500 or more in total, else 164.408(c) 60 days after the year's end (2028-02-29 for 2027).
- 164.412 (B7): written, to its `until`; oral, `made_on` + 30 unless a written follow-up runs longer; due = max(due, delay end), also for CA's clock.
- B4: WA consumers deemed by RCW 19.255.030(1) (any medium); WA AG over 500 WA residents on HIPAA's 60th day; CA consumers 30 days (Civ 1798.82(a)(2)(A)), AG copy over 500 CA residents 15 days after consumer notice (`due: null` until the store records when notice went out); MO consumers deemed by RSMo 407.1500(3)(2), AG and CRAs over 1,000 with no fixed date; CA and MO computerized data only; a state notice needs `name` plus ssn, financial, clinical_summary, diagnosis_codes, medications, mental_health, sud_treatment, lab_results or claims, or in WA alone `dob` (a full date of birth; `demographic` never includes one). Other states `not_modelled`.
- B6: a business associate gets only 164.410(b) to its covered entity; its state duties are `not_modelled`. B5: Part 2 follows HIPAA (every Larkfield incident).
- No labels on the four factor paragraphs until B1/B3 are decided. No CA clinic or facility incident yet (HSC 1280.15 turns on CA licensure, which neither entity has): `gate` is true throughout.
`tests/test_incidents.py` recomputes every label from the records alone.

## placeholder identifiers (code review R3-1; the maintainer, 2026-12-15, D-B)

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._
After normalizing, "", MRN, NA, NONE, UNKNOWN, TBD and all zeros are placeholders, compared whole. Where the patient key is used, the tool under test refuses them at entry and import (422 `identifier_placeholder`) and at storage. A record that should be refused carries `expected: {refused: identifier_placeholder, case}` and nothing else is labelled; on a disclosure_log row, `expected.refused` sits beside its other keys. the tool's seed counts a matching refusal as a match; a refused record without the label is an error.
- **access_request** (Quillmere, Larkfield): narrowed by the maintainer after review of upstream issue 179: only the patient key's users (accounting requests, disclosure rows, suspensions) refuse a placeholder. Any other request is stored with no digest, like a blank field. So placeholder access requests are controls: `form_fields.patient_identifier` set, the usual rule-decided labels, case `control:placeholder_identifier_stored`, listed under `placeholder_identifier_stored` in FLAWS.yaml. They're appended after the planned records (ids continue; the random state is restored). Dev: N/A, Unknown, MRN 000000.
- **T7** (Quillmere): accounting requests made with a placeholder; disclosure rows logged under one for two patients (in no accounting, no `unmatched_nearby`); and a control, an MRN that merely contains NA ("MRN NA-######"), labelled as normal. Appended after every other scenario.

## what the tool under test pins: entities/<slug>/records/MANIFEST.yaml (code review R10-5)

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._
Written by `tools/manifest.py` (and by `gen_records.py` after every dev generation); dev split only, held-out files are never listed or hashed. Per record set: `files`, `sha256` (each dev file in name order, fed as `<entity>/<kind>/<file name>` then its bytes: the scheme of the tool's `t7_fixtures_sha`), `cases` (records per `expected.case`), and where present `defects` and `missing_elements` (records per code). A gate card pins a kind's digest and a minimum n per stratum from it; `tools/manifest.py --check` and `tests/test_fleet_fixtures.py` fail when it's stale.

## fleet scenarios (W2, upstream issue 187): entities/<slug>/fleet/<agent_id>/<PFX>-<DH|GC|RW>-Dnnn.yaml

_Format v1, approved by the maintainer 2026-12-16. Changes are versioned edits (see the top of this file)._

Labelled scenarios for the fleet agents with rule-decided output, built from plan 09's label contracts (upstream issue 187). `tools/gen_fleet.py` writes them. All three are built: **document_health**, **gap_closure** and **regulatory_watch**, for Quillmere, Larkfield and Lanternway. Labels follow the code as fixed in upstream issue 191 (B1-B4,.

- **Scenario:** `{fictional_notice, scenario_id, agent_id, split, generator, as_of, workspace, seed, expected}`. One file is one workspace snapshot at `as_of`. The seed is in domain terms; the tool's suite maps it onto its models.
- **Time:** a seed date means 12:00 UTC that day. `at: "HH:MM"` (UTC) on a document, analysis or match overrides the time; it's used only for same-day ties whose order decides a label.
- **Cases are per item.** Every expected item (a returned document, an excluded one) carries `case`, and `control: true` marks a near miss that must not trigger. `entities/<slug>/fleet/MANIFEST.yaml` counts items per case (`cases`) and controls per case (`controls`), with a sha256 per agent in the records scheme (`<entity>/<agent_id>/<file>` then bytes).
- **document_health seed:** `documents: [{doc, title, category, document_type, sensitivity, part2, uploaded_on, versions, archived, at?}]`; `analyses: [{analysis, type: manual_analysis|gap_analysis|risk_assessment, doc | docs (risk), completed_on, status, at?}]`; `sentinel_matches: [{doc, matched_on, at?}]`; `workspace.document_health_cadence_days`. A `category` of null counts as `other`.
- **document_health expected:** `documents` rows `{doc, case, control?, health, basis, last_reviewed_on, days_since_review, regulatory_change, attention, names_withheld, cadence_days}`, `excluded: [{doc, case: excluded, kind}]` (kind: archived, category_baa, questionnaire, evidence, incident_report, document_type_baa; the control is a general-type vendor contract that is returned) and `counts {documents, attention, health, regulatory_change}`. Labels follow the tool's `tools_docs.health` as of fleet/w2-label-contracts (2026-12-15); `tests/test_fleet_document_health.py` recomputes every row from the rule, independently of the generator.
- **Manual analyses** carry `overall_assessment` (GOOD, EXCELLENT, NEEDS_IMPROVEMENT, INADEQUATE, or for `status: failed` a text starting "Analysis failed"). B1, fixed in upstream issue 191: a failed one is no review; the controls are poor but complete ones (INADEQUATE).

- **gap_closure seed** (`tools/fleet_gap.py`): `documents: [{doc, sensitivity, part2, row}]` (`row: false` = a source with no document row); `analyses: [{analysis, type: gap|manual|baa|risk, completed_on, ...}]`: gap `{target_doc, framework, mode: framework|legacy, status}`, manual `{target_doc, framework, scope: [control codes] | null}`, baa `{target_doc, analysis_type}`, risk `{sources: [doc | null (deleted)], notes, status}`; `findings: [{finding, type: gap|manual|baa|risk|proposed_edit, analysis, control_ref, control_name, control_code + control_category (manual), severity | clause_status (baa)}]`; `dispositions: [{finding, status, reason_code?, on}]`; `outcomes: [{finding, kind, on}]`; `nudges: [{findings, on}]`; `workspace.gap_closure_staleness_days` (absent, 7-90, or ignored values). A legacy gap finding's `control_name` is its commitment text, which the tool under test never uses.
- **gap_closure expected:** `findings` rows `{finding, case, control?, result: stale|still_open|not_stale|not_current|dropped, control_area?, days_idle?}`; `stale_ids`, `still_open`, `dropped`, `grouping {area: ids}`, `counts {stale_findings, groups, attention}`, `staleness_days`. The scenario's own `case` is `window:setting` when it sets the window (`control: true` when the value is ignored).
- **regulatory_watch seed** (`tools/fleet_watch.py`): `manuals: [doc]`; `events: [{event, source: federal_register|fr_public_inspection|ecfr, document_number: FICT-2027-nnnnn, source_url: https://federalregister.example/d/..., title: "... (FICTIONAL)", topics, citations: [{title, part}], published_on, published_at?, ingested_on}]` (every published time distinct; only an event planted as ingested after as_of has a later date); `section_matches: [{event, workspace: this|other, manual, section}]`; `workspace {sentinel_enabled, profile {org_type, target_frameworks, extra_protected_phi, states_of_operation, maturity_stage}}`.
- **regulatory_watch expected:** `events` in order `{event, case?, control?, relevance, matched_sections}`; `excluded [{event, case?, control?, kind: sentinel_off|internal_source|window|backfill|not_relevant|cap}]`; `counts {events, affecting}`, `quiet_week`, `llm_call`. Whole-run cases (`cap:20`, `quiet_week`, `eval_empty:sentinel_off`) are the scenario's own `case`; their events carry no case.

## revisions (document_health): entities/<slug>/revisions/<ID>-<name>.v<N>.md[.j2]
A later version of a source document, uploaded to the tool under test as a new version of the same document (`POST /documents/{id}/versions`), so "changed since analysis" fires. Rendered like documents, with the same notice rules.
```yaml
revisions:
- document: D7                      # an id from entity.documents
  version: 2
  file: revisions/D7-breach-response-policy.v2.md
  closes: [G-07]                    # planted flaws of that document the revision fixes
  opens: [{id: G-31, where: ..., expected_finding: ..., severity: high, layer: Federal}]   # new flaws it adds
  note: ...
```
`build.py` writes `build/<entity>-<state>/revisions/<name>.md` and `expected_revisions.json`: for each revision, `closes`, `opens`, `persists` (the document's other findings expected in this state), `persists_as` (optional, per finding: what it still covers in the revision, rendered for the state), and `control` (closes and opens both empty: the findings shouldn't change). A partial fix that leaves a finding open belongs in `persists`, never in `closes`.

## engagement imports (E7 monthly report): entities/<slug>/engagement/imports.yaml
Register workbooks for the tool's `services/engagement/register_import.py`. The first import is `base: entity` (`register_rows`, `profile.projects`, `profile.calendar` unchanged); each later import lists changes: `risks: {R-xx: {field: value}}`, `add_risks`, `remove_risks`, `restore_risks`, `projects`, `add_projects`, `remove_projects`, `calendar: {title: {field: value}}`, `add_calendar`. `terms` holds what to `PUT /engagement/terms`; `reports` holds `monthly_report.compute` expectations for a month after a list of imports. Event dates are `occurred_on` (never `on`, which YAML reads as `true`). **Import each workbook with `today=<its as_of>`** (and compute each report with its `today`): without it the tool under test stamps `utcnow`, and the event dates and stale-warning labels no longer apply. Before each report, POST that report's `incidents_seed` to `/engagement/incidents` on a workspace with no other incidents. `build.py` derives it from `profile.incidents` (`code`, `opened_on`, `closed_on`, `paused_queue`): an incident appears only if `opened_on ≤ today`, and keeps `closed_on` only if `closed_on ≤ today`. The report labels include the incident section and `pace.paused_by_incident`.

`build.py` writes `build/<entity>-<state>/engagement/register-<as_of>.xlsx` (sheets Read me, Risks, Projects, Calendar; notice in row 1, headers in row 2, in the columns `build_register.py` writes) and `engagement/expected.json`. The required headers follow `register_import.SCHEMA`; the fleet session gives notice before it changes. `tests/test_engagement.py` recomputes every label from the workbooks.

## BAA contract dates (vendor_baa_tracker): a data file
`entities/lanternway/baas/contract_dates.yaml`, declared in `data_files` (output `baas/contract_dates.json`). Its own `fictional_notice` key keeps the notice in the JSON. Each BAA carries the body of `PATCH /baas/{id}/dates`, a subcontractor list, and `expected`: `transition` (the tool's `core/baa_transition.transition_status` at each `as_of_dates` entry) and `expiry` (`no_term_end | auto_renews | ok | expiring_within_window | expired` on `review_date`). `tests/test_baa_dates.py` recomputes both from 45 CFR 164.532(e) as amended.

Each entry's `document` is its BAA as a client would hold it, at `baas/documents/<id>-<vendor>.md`. `tools/gen_baa_docs.py --entity <slug>` renders it from the same record, so the stated dates (executed, effective, term end, renewal, amendments) match the PATCH body. The entity key `baa_documents: baas/documents` makes `build.py` copy them to `build/<entity>-<state>/baas/documents/`. the tool's side uploads each one through the BAA endpoint, then PATCHes its dates. The body states the 164.504(e)(2) elements as in effect before 2026-11-19. No BAA-review finding is labelled, except that LW-BAA-06 is unsigned and undated on purpose. `check.py` fails a document that lacks the notice, a date its record states but the document doesn't, or a document with no record. `tests/test_baa_docs.py` fails when the documents are stale.

## check.py
`python3 tools/check.py [build dirs | --all]`. It exits non-zero on any failure.
- Every rendered document starts and ends with the entity's FICTIONAL notice line, which matches `> **FICTIONAL.**` at top and foot.
- No denylist term, case-insensitive with word boundaries. The denylist is a file of regexes named by `$SYNTH_DENYLIST`; when that is unset, the screen is skipped with a note.
- No `{{`, `{%` or `[state]` in a build, except a `--state none` build, where `[state]` is allowed.
- Every planted flaw's document exists, and every document in `entity.documents` exists.
- Facts consistency: for an entity with `examples_dir` set, the counts in `facts` must appear in the rendered example HTML. The check is a simple regex per fact; each fact in entity.yaml carries its own `pattern`.
- Records (`tools/records.py`). **Every rule here fails the build**:
  - each record and FLAWS.yaml carries the entity's notice, and the top-level keys are exactly the list above;
  - `patient`, `requester.token` and `recipient.org` are tokens; `mrn` and `dob` have the fixed shapes;
  - free text holds no honorific or first-name match, no denylist term, and no other patient's token;
  - every `missing_elements` code is an element of that kind and is really absent from `form_fields`;
  - every code has the control-code shape, and every access request has a full deadline;
  - consents and authorizations carry `dates.released`, not before `received`; deadline controls have the code shape;
  - `control` agrees with `verdict`, FLAWS.yaml and the records agree both ways, and at least 20% of a set is clean.
- Revisions: each starts and ends with the notice, differs from its base document, has no template markers; `closes` are expected findings of that document in this build, `closes + persists` are all of them, and no `opens` id reuses a planted flaw id.
- Engagement workbooks: every sheet's first row is the notice; the Risks, Projects and Calendar headers include every column the tool's importer requires; no cell holds identifier-like text (patient tokens, MRN, SSN, DOB), a name pattern or a denylist term.
- Personal-name heuristic: honorifics followed by a capitalized word (Dr./Mr./Ms./Mx.), and "Firstname Lastname" from a small first-name list. These are warnings, not failures.

## Dependencies
Python 3.11+, PyYAML, Jinja2, jsonschema, openpyxl (engagement workbooks). `requirements.txt` at the root. Use a `.venv` in the repo, which is gitignored.
