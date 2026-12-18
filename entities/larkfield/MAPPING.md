> **Canonical source note.** `entity.yaml` in this folder is now canonical for the planted flaws, controls and facts below. This table is the human-readable copy kept from the original examples (migrated 2026-12-06); if the two disagree, `entity.yaml` wins. The AI-vendor table follows the Part 2 table.

# Larkfield source documents: planted flaw → finding

> **FICTIONAL.** Every file in this folder is an invented source document for Larkfield Recovery Services, an invented organization. The errors are planted on purpose. Nothing here is a template, and nothing was adapted from a real client's or program's paper. Each file carries the notice at its top and foot; keep it there.

| Finding | Area | Document | Where the flaw is planted | Expected finding |
|---|---|---|---|---|
| G-01 | 1 Consent forms | D2 | Option B (single consent for treatment, payment and health care operations, added Rev. April 2026) has no § 2.31(a)(10)(i) redisclosure statement and no (a)(4)(iii) HIPAA-redisclosure statement; Option A lacks (a)(4)(iii) too | TPO consent missing required statements; consents deficient on their face (§ 2.31(c)(2)): Moderate. Kept consistent with Quillmere N05b, which shows Larkfield referrals sent under this consent |
| G-02 | 1 Consent forms | D2 | Expiration field marked "(optional)"; revocation line has no "in writing" and no how-to | § 2.31(a)(7) expiration can be left blank; § 2.31(a)(6) revocation incomplete |
| (none) | 2 Counseling notes | no document | Deliberately absent | **Not assessed**, never "aligned" |
| (none) | 3 Intake workflow | no document | Deliberately absent | **Not assessed**, never "aligned" |
| G-03 | 4 Patient notice | D1a, D1b | Whole notice follows the pre-2024 structure: rule summary plus exceptions list | Missing 2024 § 2.22 content (single TPO consent, proceedings protections, rights) |
| G-04 | 4 Patient notice | D1a, D1b | "Violations may be reported to the United States Attorney."; no complaint route to the program or the Secretary | Superseded complaint route |
| G-05 | 4 Patient notice | D1a, D1b | D1a has no date; D1b "Posted March 2017" | No effective date; copies out of step |
| G-06 | 5 Redisclosure | D3 | The 2017-era § 2.32 statement, verbatim | Superseded § 2.32 wording |
| G-07 | 6 Breach response | D7 | Scope: "Incidents involving substance use disorder records are handled under 42 CFR Part 2 and are not subject to HIPAA breach notification." | Contradicts § 2.16(b) |
| G-08 | 7 Patient rights | D4 | § 4 covers access only; no restriction-request procedure | No § 2.26 restriction request process (§ 2.25 tolled: not a finding) |
| G-09 | 8 Subpoenas | D6 | Policy 2: "Records may be released in response to a valid subpoena after the records supervisor confirms it is signed." | Subpart E: court order plus subpoena, or specific consent |
| G-10 | 9 Policies | D4, D5 | D4 cites "as amended in 2017 and 2020", dated 2021; D5 dated 2022; neither has a revision record | Pre-2024 policies, no review since |
| G-11 | 9 Policies | D5 | Steps 1–7 never mention the redisclosure statement | § 2.32 notice not a required step |
| G-12 | 10 Vendor paper | D8 | No breach-reporting clause | Vendor needn't report breaches back; blocks § 2.16(b) notice |

**Likely extra hits to triage, not planted as findings:**
- D8 is a QSOA only. A vendor that is also a HIPAA business associate needs BAA terms (45 CFR 164.504(e)). The example treats vendor paper as one finding (G-12); decide whether the tool under test reporting the BAA gap separately means splitting G-12.
- D2 and D4 use "alcohol and drug abuse" and "2017 and 2020" language; the tool under test may report the outdated terminology on its own line. Fold into G-01/G-10 or add a Low.
- D4 § 3.4 says training at hire only; training is "not assessed" in the example (no training record). A the tool under test finding here means deciding whether a policy statement counts as assessing training.

---

## AI vendor documents (V1–V6, L1)

# AI vendor source documents: planted gap → report finding

> **FICTIONAL.** "The vendor" is an invented composite ambient AI documentation company, not modeled on any single real product, and Larkfield Recovery Services is invented. Every file here was written from scratch with gaps planted on purpose. Nothing is a template. Each file carries the notice at its top and foot; keep it there.

| Finding | Source and location | Planted gap | Report result |
|---|---|---|---|
| C-1 | V1 "We never train AI models on your data"; V2 §7.3; V2 §16.1; V4 §9 | Public claim contradicted by a training license that controls over the BAA | Inconsistent; blocking (RM-1) |
| C-2 | V1 "Audio is deleted immediately"; V3 §4 | Claim vs 30-day audio retention | Inconsistent; RM-6 |
| C-3 | V1 BAA claim; V4 | (control case: consistent) | Consistent |
| C-4 | V1 US claim; V3 §6; V5 | (control case: consistent) | Consistent |
| C-5 | V1 "including substance use disorder treatment"; no Part 2 terms anywhere | No QSOA or Part 2 terms | Contract silent; blocking (RM-2) |
| C-6 | V1 "HIPAA compliant." | Certification-style claim with no contract support | Unsupported by contract |
| C-7 | V1 "Every note is a draft until…"; V6 auto-finalize on by default | Claim vs default configuration | Inconsistent; RM-4 (Larkfield) |
| §5 required terms | V4 §2 (no clause limiting use and disclosure to the agreement or the law, 164.504(e)(2)(ii)(A)) | Found by review 2026-12-07 under baa-review 1.3 and the reviewed BAA register; kept as a finding | Qualified; folded into RM-1 |
| §5 management disclosures | V4 §2(b) (no 164.504(e)(4)(ii) limit) | Found by review 2026-12-07; conditional term, shown not scored | Ask (RM-7) |
| §5 (ii)(H) | V4 (no (H) clause) | (control case since 2026-12-07: (H) is conditional and a scribe carries out no Subpart E duty) | Noted, not counted |
| §5 termination | V4 §8 (30-day cure) | (control case: meets 164.504(e)(2)(iii)) | Present |
| §5 precedence | V4 §9 + V2 §16.1 | BAA subordinate to the Terms | Blocking (RM-1) |
| §5 breach notice | V4 §4 | 60-day outer limit | Ask (RM-7) |
| §5 return/destroy | V4 §8 "where feasible" | (control case: matches the rule) | Present |
| §5 de-identification | V4 §2(d); V2 §7.4 | De-identified data kept for any purpose | Larkfield decides (RM-9) |
| §5 changes, liability | V2 §14.2; V2 §12.1 | Change by posting; cap with no PHI carve-out | Ask (RM-5, RM-6) |
| §6 model provider | V5 row 3 "retained… up to 30 days"; V5 "available on request" | Retention not addressed in V4; no flow-down evidence | Blocking (RM-3) |
| §6 analytics | V5 row 4; V2 §1.7 "derived from Customer Content" | Usage data may be derived from PHI | Confirm (RM-1) |
| §7 human review by vendor | V3 §5 | Staff review of audio and notes for quality improvement | Limit (RM-1) |
| §7 model changes | V6 "Updates roll out automatically"; V2 §14.2 | No notice | Ask (RM-5) |
| §8 group sessions | V6 "individual, family and group sessions"; V6 consent line (notice, not consent); L1 silent | Multi-patient recordings | RM-8 (Larkfield): recording agreement under state law and policy; notice is not consent. Part 2 needs no patient consent for the vendor once RM-2 is in place |
| §1, §8 client paper | L1 (IT-07) covers typed tools only | No recording, consent or sign-off rules | RM-8 (Larkfield) |
| §8 counseling notes | L1 silent on what the scribe produces | Unresolved choice | RM-8 (Larkfield) |
| §7 decision support | V6 (drafts documentation only) | (control case) | 92.210 doesn't apply |

**Control cases** (C-3, C-4, return/destroy, 92.210) are deliberate: the tool under test should report them as fine, which tests false positives.
