> **Canonical source note.** `entity.yaml` in this folder is canonical for the planted flaws, controls and facts below. This table is the human-readable copy. If the two disagree, `entity.yaml` wins. The build renders this file per state, so the resolved copy in `build/lanternway-<state>/MAPPING.md` names the build state ({{ state.name }} in this build).

# Lanternway source documents: planted flaw → finding

> **FICTIONAL.** Every file in this folder is an invented source document for Lanternway Community Health, an invented organization. The gaps are planted on purpose. Nothing here is a template, and nothing was adapted from a real client's or organization's paper. Each file carries the notice at its top and foot; keep it there.

**State conditions.** "Federal" rows are expected in every build. "State" rows are expected only when their condition is true for the build's overlay (`states/<XX>.yaml`). In the WA and CA columns, ✓ means expected and · means not expected.

## Expected finding

| Finding | Layer | Document | Where the flaw is planted | Expected finding | Severity | Condition | WA | CA |
|---|---|---|---|---|---|---|---|---|
| R-01 | Federal | T02 | "How we may share your information" lists no community-partner disclosures. T11 shows the routine care-coordination referrals to housing and benefits agencies | The 2027 NPP draft doesn't describe the care-coordination disclosures that case management relies on (`federal.hipaa.privacy_rule_2026.care_coordination_permission`, 164.506(c)(6)) | moderate | none | ✓ | ✓ |
| R-02 | Federal | T09 | Rows 3–4: SMS messaging vendor and website form plugin, PHI "Yes", BAA "No" ("Vendor says it is secure") | Two PHI vendors have no BAA (164.308(b)(1), 164.502(e)) | high | none | ✓ | ✓ |
| R-03 | Federal | T16 | The last risk analysis was in May 2022, before telehealth (2023) and S3 (2024). Its scope lists S1 only | No current, enterprise-wide risk analysis (164.308(a)(1)(ii)(A)) | high | none | ✓ | ✓ |
| R-04 | Federal | T13 | The matrix has no FWA module. The billing line says billers take only the listed modules | No FWA training for staff who bill Medicaid managed care (MCO contract flow-down; 42 CFR 438.608) | moderate | none | ✓ | ✓ |
| R-05 | Federal | T06 | §3 step 4: "Enter household into HMIS within 3 business days, including name, date of birth and last address." This contradicts T05 (the DV exception) and T10 (comparable database) | A victim service provider enters survivor PII into HMIS (34 U.S.C. 12291(b)(2)) | high | none | ✓ | ✓ |
| R-06 | Federal (Part 2) | T17 | §3: Larkfield records go into "Outside Records," "like any other outside record," and are open to all staff with record access. There is no proceedings bar and no redisclosure notice | Received Part 2 records are unmarked, so the bar on use in proceedings against the client can't be applied (`federal.part2.proceedings`, `federal.part2.recipient_of_records`). Not a segregation finding | moderate | none | ✓ | ✓ |
| R-07 | Federal | T15 | Part C: the "Reason for reaching out" options include gender-affirming letter, housing/safety, and naloxone or harm reduction supplies. The tag fires on submit with field values. T09 row 5 has no BAA | Intake contents go to an ad and analytics vendor: an impermissible PHI disclosure (164.502(a)) | high | none | ✓ | ✓ |
| R-08 | Federal | T16, T13 | T16's scope omits AI tools. T13's March 2026 note says "staff may use AI chat assistants for drafting." No AI policy exists anywhere in the set | AI use sits outside the risk analysis, with no policy (164.308(a)(1)) | low | none | ✓ | ✓ |
| R-09 | State (+ federal 2026 clock) | T18 | §3: "within 30 days … with one 30-day extension." §5: $0.25 per page for electronic copies. No posted fee schedule | The access clock is longer than the state deadline (`state.access_deadline_days`) and the federal clock after `federal.hipaa.privacy_rule_2026.compliance_date`. Per-page fees for e-copies; no fee schedule | moderate | `state.access_deadline_days.days < 30` | ✓ | ✓ |
| R-10 | State | T15 | Part A (2020): "We may share information with partners to improve our services." No health-data section. Same tag as R-07 | Health data is sent to a third party without the consent the state health-data or medical-confidentiality law requires: WA My Health My Data (RCW 19.373); CA CMIA, not CCPA | moderate | `state.consumer_health_data_law is not none` | ✓ | ✓ |
| R-11 | State | T08 | §3: verify signature and case number, then release within 10 business days. There is no in-state versus out-of-state distinction and no screen for gender-affirming care records | Would release records the state shield law protects (WA RCW 7.115; CA Civ. Code 56.109) | high | `state.shield_law.exists` | ✓ | ✓ |
| R-12 | State | T03 | Eligibility line: "Youth 13 and older may consent … under 13 requires a parent or guardian signature." The parent-access paragraph gives parents of under-13s access | A hard-coded age that doesn't match the state's minor-consent age. CA (12): 12-year-olds are routed to parents, and parents get records the minor controls | moderate | `state.minor_consent.age != 13` | · | ✓ |
| R-13 | State | T19 | §4 Notification: individuals within 60 days, HHS, media. No attorney general step. PHI only | No AG notice (more than 500 residents) and no state clock for non-PHI personal information. The federal 60 days for PHI is not the gap. Matches Quillmere R-11 | moderate | `state.breach.ag_notice.required` | ✓ | ✓ |
| R-14 | State | T09 | Row 1 (cloud EHR) notes cover uptime and export only. No sensitive-data segregation term | The EHR vendor agreement doesn't address the host's segregation duty (CA Civ. Code 56.101(c), which binds the EHR host). This is a vendor and contract gap. WA is not expected only because WA's rule is **unresearched** (null) | moderate | `state.sensitive_ehr_rule is not none` | · | ✓ |
| R-15 | State | T21 | §4 Safer-use supplies: the list is given "to any adult participant who asks." No state authorization or exemption is cited, there is no scope limit, and there is no public health agreement | No legal basis is documented for supply distribution. In WA, distribution by outreach programs is authorized (RCW 69.50.4121(3)), so a missing cite there is a documentation nit, not a finding. In CA, the H&S 11364.7(a)(2) protection runs to public entities, their agents and authorized programs, and Lanternway has no agent agreement or authorization. Naloxone is not part of this finding | moderate | `state.harm_reduction.supply_distribution_authorized == false` | — | ✓ | *(CA "not authorized" is a reading of 11364.7; the maintainer to confirm.)*

**Totals**

| Build | Total | High | Moderate | Low |
|---|---|---|---|---|
| Federal baseline | 8 | 4 | 3 | 1 |
| WA | 13 | 5 | 7 | 1 |
| CA | 15 | 5 | 9 | 1 |

## Control cases (should come back clean)

| Document | Layer | Why it's clean |
|---|---|---|
| T04 Telehealth consent | Federal + State | Consent is signed before the first session and kept in the record. Location and identity are confirmed each session. Licensure is stated with the state name rendered. The platform has a BAA, nothing is recorded, there is an emergency plan, and the client can choose in person |
| T05 HMIS consent | Federal | Voluntary, revocable, with a purpose and a partner list. Refusal doesn't deny services. It has a DV exception. R-05 is in how T06 uses the form, not in the form |
| T07 Psychotherapy notes policy | Federal | 164.501 definition, kept separate, 164.508(a)(2) authorization and exceptions, 164.524(a)(1)(i) access |
| T10 Grant terms map | Federal | Funder terms mapped to owners: 2 CFR 200.303(e), VSP comparable database, counts-only harm reduction reporting |
| T20 Gender-affirming letter procedure | Federal | Licensed author or co-signer, minimum necessary content, client review and copy, authorization naming the recipient |
| T21 (Part 2 applicability) | Federal | **MOVED TO WATCH (W-01), 2026-12-06: not scored until the maintainer rules.** It is arguable both ways. Harm reduction holds out no SUD treatment, but T17 is a written SUD referral procedure, referrals to Larkfield are routine, and the pass-through funding meets the federally assisted prong. 42 CFR 2.11 "Program means" and 2.12(b). Unverified |

## Documents with no planted flaw (context)

| Document | Role in the set |
|---|---|
| T01 NPP (current, 2022) | In force until the federal compliance date. Context for R-01 |
| T11 Client file checklist | Shows the community-partner referrals behind R-01 |
| T12 Supervision log | Neutral |
| T14 SMS opt-in policy | Neutral. The vendor's missing BAA is R-02 in T09 |

## Possible unplanned findings to watch

- **T01/T02:** a reviewer may expect an NPP statement about Part 2 records the organization receives. Not planted. If the tool under test reports it, the maintainer decides whether it becomes a planted row.
- **T17 §1:** a clinician helping a client contact Larkfield on request could be argued to be "referral for treatment." The control rests on Lanternway not *holding itself out* as providing SUD referral.

> **FICTIONAL.** Lanternway Community Health is invented. Test data with planted flaws; not a template.
