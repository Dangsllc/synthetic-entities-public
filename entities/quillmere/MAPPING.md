> **Canonical source note.** `entity.yaml` in this folder is now canonical for the planted flaws, controls and facts below. This table is the human-readable copy kept from the original examples (migrated 2026-12-06); if the two disagree, `entity.yaml` wins.

# Quillmere source documents: planted gap → register row

> **FICTIONAL.** Every file in this folder is an invented source document for Quillmere Community Health, an invented organization. The gaps are planted on purpose. Nothing is a template, and nothing was adapted from a real client's or organization's paper. Each file carries the notice at its top and foot; keep it there.

## Expected finding

| Register row | Layer | Document | Where the gap is planted | Expected finding |
|---|---|---|---|---|
| R-02 | Federal | N01 | Rows 6–9: fax-to-email, shredding, transcription, AI summary add-on; "BAA on file: No" | Four vendors handling PHI with no BAA (164.308(b)(1), 164.502(e)). A "HIPAA certified" note is not a BAA |
| R-04 | State | N10 | "Reason for your visit" select; pixel fires on form submission with field values; privacy policy 2021, no consumer health data | Consumer health data sent to an advertising platform (RCW 19.373). N01 row 11 (website host, no BAA) supports it |
| R-10 | Part 2 | N05, N05b, N03 | N05 files every referral, Larkfield's included, under "Outside Records"; N05b shows the records arrive under a single TPO consent with the § 2.32 stamp on the pages; N03 has no Part 2 step | Received Part 2 records aren't identified, so Quillmere can't apply the bar on use in proceedings against the patient (§ 2.12(d)(1), Subpart E) or tell which consent a record came under. Not a segregation finding: records received under a TPO consent may be redisclosed as HIPAA permits (§§ 2.12(d)(2), 2.33(b)). the maintainer to verify |
| R-11 | Federal + State | N06 | §3 step 4 has no Attorney General notice and covers PHI only; §4 exercise record empty | Plan never exercised; no AG notice for more than 500 Washington residents and no 30-day clock for non-PHI personal information (RCW 19.255). The federal 60-day window for PHI is not the gap: the state accepts HITECH compliance for PHI |
| R-13 | Federal + State + Licensing | N03, N04 | Both dated March 2022; cite HIPAA only; no RCW 70.02 or WAC 246-341 reference | Policies not mapped to the state health care information law or the agency licensing chapter |
| R-14 | Licensing | N07 | Steps 2–4: log in a binder, hours in an HR spreadsheet, sign-off in the personnel file | Supervision hours and sign-off not kept in one place (WAC 246-929) |
| R-21 | Federal | N08 | Content list has no phishing topic; 66 of 85 (78%) | Training lacks phishing; completion below full (164.308(a)(5)) |
| R-24 | Federal | N09 | Sanctions log has no entries; the privacy incident log shows two staff counseled | Sanctions applied but not documented (164.308(a)(1)(ii)(C), 164.530(e)(2)) |
| R-28 | Federal | N11 | Counseling, psychiatry and peer support templates name the service | Reminder texts disclose more than needed (164.502(b)). October intake, not the July set |

## Control cases (should come back clean)

| Document | Why it's clean |
|---|---|
| N02 (IT contractor BAA) | Every 164.504(e)(2) element present, including (ii)(H); 10-business-day breach notice; BAA controls over the MSA |
| N01 rows 1–5 | PHI vendors with BAAs on file |
| N01 rows 10 and 12 | No PHI, no BAA needed |

## Not producible from documents

These register rows came from observation, interviews or the technical control review. the tool under test can't produce them from this folder, and that's the honest limit of a document review. They stay hand-entered in the register.

| Origin | Rows |
|---|---|
| On-site observation (9) | R-03, R-05, R-06, R-15, R-16, R-17, R-18, R-19, R-25 |
| Technical review | R-01, R-07, R-08, R-12, R-20, R-23 (R-04 also, backed here by N10) |
| Interview | R-09, R-22, R-26, R-27 |

**R-09** (the AI feature) appears in N01 row 9 only as an unreviewed vendor, which feeds R-02. That a clinician switched it on and session text reached an uncovered subprocessor came from interviews.

## Likely extra hits to triage

- **N03 §2.4 psychotherapy notes.** Fine under HIPAA. the tool under test may ask whether RCW 70.02's mental health provisions add conditions; that falls under R-13.
- **N04 §2.3 retention, six years.** the tool under test may question the retention period against state or licensing rules; also R-13.
- **N06 media threshold** reads "more than 500 residents of a state," which matches 164.406. If the tool under test flags it, check the parser.
- **N10 form handler emails submissions** to the front desk mailbox. the tool under test may flag transmission security; fold it into R-04 / PRJ-04 rather than adding a row.
- **N10 pixel as a HIPAA disclosure.** Sending form values with the reason for the visit to an ad platform is also an impermissible-disclosure question under HIPAA, beyond RCW 19.373. Fold into R-04.
- **N01 row 11** (website host, no BAA). the tool under test may count a fifth missing BAA against R-02's four. Fold into R-04 / PRJ-04.
- **N01 row 9** shows PHI as "Unknown". R-02 counts it as a PHI vendor; the tool under test may report it as "needs review".
- **N05b stamp** is the superseded 2017 § 2.32 wording, the same as Larkfield D3. That is Larkfield's finding (G-06), not a Quillmere row.
- **N08 content** also lacks malware protection and log-in monitoring (164.308(a)(5)(ii)(B), (C)). Fold into R-21.
- **N04 references.** 164.316 and 164.530(j) are documentation-retention rules, not a basis for clinical record retention. Fold into R-13.
- **N06 HHS line** omits "within 60 days of the end of the calendar year" for smaller breaches (164.408(c)). Minor; fold into R-11.
