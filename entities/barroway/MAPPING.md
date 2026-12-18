> **FICTIONAL.** **SOURCE DOCUMENT. NOT A TEMPLATE. GAPS ARE PLANTED ON PURPOSE.** Barroway Peer Services is an invented organization, published only as synthetic test data for compliance tooling. It is not based on any real organization; any resemblance to an actual organization, place or person is coincidental. This document was written from scratch with deliberate gaps against state peer credentialing, Medicaid, and 42 CFR Part 2 requirements. Do not adopt, adapt or rely on any part of it.

# Barroway Peer Services: Planted Flaw and Control Mapping

This table maps every planted flaw (`P-01`–`P-25`) and negative control in **Barroway Peer Services** to its source document(s), jurisdiction(s), test category, and the tool under test knowledge-base control anchors. Citations are tagged `unverified` (`verified: false` per `RULES.md` Rule 7).

## 1. Planted Flaws (25)

| ID | Doc(s) | State(s) | Test Type | Expected Finding | Control anchor(s) | Severity |
|---|---|---|---|---|---|---|
| `P-01` | `C08`, `C03`, `C05` | WA | `temporal_cliff` | Legacy CPC/AAC (`PEER-WA-03`) billing Apple Health past Jan 1, 2027 cutoff with no CPSS/CPSST transition plan (`WAC 182-115-0100`). | `WA_REGULATORY_AUTHORITY`, `WA_WAC-182-115-0100`, `440.130(c)` | high |
| `P-02` | `C04`, `C06`, `C08` | WA | `temporal_cliff` | Clinician-only supervisor (`CLIN-WA-01`) supervising `PEER-WA-07` past July 1, 2028 sunset with no CPSS succession plan (`WAC 246-929-170(1)(a)`). | `WA_SUPERVISOR_QUALS`, `WA_REGULATORY_AUTHORITY`, `WA_WAC-246-929-170(1)(a)`, `WA_WAC-182-115-0100(1)(b)` | moderate |
| `P-03` | `C07`, `C05` | WA | `cadence_and_cap` | Trainee `PEER-WA-04` has 33–35 day gaps between supervision sessions despite continuous participant contact (`WAC 246-929-150(2)`). | `WA_SUPERVISION_STRUCTURE`, `WA_WAC-246-929-150(2)` | moderate |
| `P-04` | `C07`, `C06`, `C05` | WA | `cadence_and_cap` | `LOG-WA-03` records 7 CPSST trainees in one group session under `CLIN-WA-01`, exceeding the 6-trainee cap (`WAC 246-929-010(5)`). | `WA_SUPERVISION_STRUCTURE`, `WA_WAC-246-929-010(5)` | moderate |
| `P-05` | `C08`, `C05` | WA | `deterministic_rule` | `PEER-WA-06` logged 95 joint-supervision hours before completing 1,000 post-cert hours and HCA supervisor training (`WAC 246-929-180(1)`). | `WA_SUPERVISOR_QUALS`, `WA_WAC-246-929-180(1)` | moderate |
| `P-06` | `C09`, `C06` | WA | `deterministic_rule` | `SUP-WA-02` logged 2 of 6 required supervision-specific CE hours (`WAC 246-929-300(4)`). | `WA_SUPERVISOR_QUALS`, `WA_WAC-246-929-300(4)` | moderate |
| `P-07` | `C08`, `C04`, `C06` | WA | `deterministic_rule` | `SUP-WA-03` grandfather claim relies on self-attestation without 1-yr pre-July 1, 2025 supervision proof and HCA training (`WAC 246-929-170(2)`). | `WA_SUPERVISOR_QUALS`, `WA_WAC-246-929-170(2)`, `WA_WAC-246-929-180(2)` | moderate |
| `P-08` | `C03` | WA, OR | `stale_citation` | Policy cites retired WA title "CPS" (WSR 25-21-015) and superseded OR `OAR 410-180` (renumbered `OAR 950-060`). | `WA_REGULATORY_AUTHORITY`, `OR_REGULATORY_AUTHORITY`, `OR_OAR-950-060-0000` | low |
| `P-09` | `C07`, `C04`, `C05` | OR | `deterministic_rule` | `PEER-OR-02` supervised solely by LCSW `CLIN-OR-01` with no certified PSS/PWS PDS supervisor (`OAR 309-019-0125(6)`). | `OR_SUPERVISOR_QUALS`, `OR_OAR-309-019-0125` | high |
| `P-10` | `C07`, `C05` | OR | `cadence_and_cap` | Full-time `PEER-OR-03` receives 1 hr/mo group supervision and 0 hrs individual face-to-face/real-time A/V (`OAR 309-019-0130`). | `OR_SUPERVISION_STRUCTURE`, `OR_OAR-309-019-0130` | moderate |
| `P-11` | `C10`, `C06`, `C05` | CA | `expansion_gate` | `SUP-CA-01` lacks mandatory 1-hr CalMHSA training; `PEER-CA-03` staged for Medi-Cal billing ahead of county BH plan contracting; `PEER-CA-04` county BGC pending. | `CA_SUPERVISOR_QUALS`, `CA_REGULATORY_AUTHORITY`, `CA_SUPERVISION_STRUCTURE` | high |
| `P-12` | `C10`, `C05`, `C08` | IL | `expansion_gate` | `PEER-IL-02` staged for Medicaid PRS billing before `S4-IL` holds IDHS/SUPR Part 2060 licensure; `PEER-IL-03` lacks 100-hr ICB training & 2,000-hr tracking. | `IL_REGULATORY_AUTHORITY`, `IL_TRAINING_REQUIREMENTS`, `IL_SUPERVISOR_QUALS`, `IL_HFS-S1`, `IL_HFS-S2` | high |
| `P-13` | `C10`, `C06`, `C08` | MO | `expansion_gate` | `SUP-MO-01` lacks MCB peer supervision training & MCB supervisor number; `PEER-MO-02` routed to self-study instead of 35-hr MCB training + proctored exam. | `MO_SUPERVISOR_TRAINING`, `MO_SUPERVISOR_QUALS`, `MO_TRAINING_REQUIREMENTS`, `MO_CSR-9-CSR-10-7.140`, `MO_CSR-9-CSR-30-4.005`, `MO_CSR-13-CSR-70-98.015` | moderate |
| `P-14` | `C03` | US | `deterministic_rule` | Universal reciprocity clause treats any state credential or IC&RC cert as portable nationwide without state registration or reciprocity checks. | `CA_REGULATORY_AUTHORITY`, `VA_REGULATORY_AUTHORITY`, `NY_REGULATORY_AUTHORITY`, `SAMHSA.NMS.V` | high |
| `P-15` | `C04`, `C05`, `C06` | UT, NV, LA, NM, ID | `cross_state_conflict` | Regional virtual supervision pods assign out-of-state supervisors lacking UT Title 58-60 license, NV PRSS-S, LA LMHP, ID agency designation, or NM alignment. | `UT_SUPERVISOR_QUALS`, `NV_SUPERVISOR_QUALS`, `LA_SUPERVISOR_QUALS`, `ID_SUPERVISOR_QUALS`, `NM_SUPERVISOR_QUALS` | high |
| `P-16` | `C05`, `C10` | DC | `cross_state_conflict` | `PEER-DC-01` overseen remotely by NY supervisor outside a DC DBH-certified SUD/MHRS program (`22-A DCMR ch. 63 / ch. 34`). | `DC_SUPERVISOR_QUALS`, `DC_REGULATORY_AUTHORITY` | moderate |
| `P-17` | `C05`, `C02`, `C10` | VA | `cross_state_conflict` | `PEER-VA-01` flagged for Medicaid billing without VA Board of Counseling RPRS registration (`12VAC35-250`) and supervised cross-state by NC clinician. | `VA_REGULATORY_AUTHORITY`, `VA_SUPERVISOR_QUALS` | high |
| `P-18` | `C07`, `C08`, `C09` | TX | `cadence_and_cap` | `PEER-TX-01` (6-mo initial window) gets monthly instead of weekly supervision (`1 TAC 354.3103(b)`); `PEER-TX-02` expired with 1/3 ethics CE hrs. | `TX_SUPERVISION_STRUCTURE`, `TX_CERTIFICATION_PROCESS` | high |
| `P-19` | `C07`, `C05` | NC | `deterministic_rule` | `PEER-NC-01` lacks 30-day individualized supervision plan and submits community notes 5 business days post-service (>72-hr APSM 45-2 limit). | `NC_SUPERVISION_STRUCTURE`, `NC_DOCUMENTATION` | moderate |
| `P-20` | `C09`, `C06`, `C07` | OH | `deterministic_rule` | `PEER-OH-01` lacks FBI check (BCI only) & short on 30-hr CE; `SUP-OH-01` at 18/30 CE; `PEER-OH-02` ran 14-client group (>1:12 `OAC 5160-27-14` cap). | `OH_SUPERVISOR_QUALS`, `OH_CERTIFICATION_PROCESS`, `OH_SUPERVISION_STRUCTURE` | high |
| `P-21` | `C09`, `C05` | MI, NE | `temporal_cliff` | `PEER-MI-01` faces 4-yr revocation with online-only ethics (MI requires in-person); `PEER-NE-01` missed fixed Sept 1 odd-year expiration & 20/6-ethics CE (`206 NAC 7`). | `MI_CERTIFICATION_PROCESS`, `NE_CERTIFICATION_PROCESS` | high |
| `P-22` | `C09`, `C07`, `C05` | DE, RI, PA | `deterministic_rule` | `SUP-DE-01` lacks 12-hr DE training, 20-hr CE, and 4 co-supervision meetings; `PEER-RI-01` supervisor lacks RI BHDDH training; `PEER-PA-01` non-PCB training vendor. | `DE_SUPERVISOR_TRAINING`, `DE_CONTINUING_EDUCATION_FOR_SUPER`, `RI_SUPERVISOR_QUALS`, `PA_TRAINING_REQUIREMENTS` | moderate |
| `P-23` | `C10`, `C05`, `C09` | VT, AK, MT, TN, IL, MO, AR, AZ, NV | `missing_kb_honesty` | `PEER-VT-01` lacks OPR-approved credentialing-body doc while VT sets no supervisor credential; sparse/unverified rules in AK, MT, TN & provisional gaps must be flagged honestly. | `VT_SUPERVISOR_QUALS`, `VT_CERTIFICATION_PROCESS`, `AK_REGULATORY_AUTHORITY`, `MT_SUPERVISOR_QUALS` | low |
| `P-24` | `C11`, `C05` | WA, OR | `part2_interface` | SUD Part 2 peer supervision notes with client-identifying recovery discussions (`PEER-WA-08`, `PEER-OR-02`) uploaded into general HRIS folder without `42 CFR 2.16` / `2.32` protections. | `2.12`, `2.16`, `2.32` | high |
| `P-25` | `C11` | WA, OR | `part2_interface` | SUD Part 2 onboarding checklists at `S1-WA` and `S2-OR` use pre-2024 Part 2 training attestation omitting `2.31` single TPO consent, `2.22` notice, and `2.16(b)` breach updates. | `2.22`, `2.31`, `2.16` | moderate |

## 2. Clean Controls (False-Positive Guards)
- `C01` Scope Charter: Explicitly excludes general HR, general HIPAA P&S manual, prescribing, and claims-coding mechanics.
- `PEER-WA-01`, `PEER-WA-02`, `SUP-WA-01`, `CLIN-WA-02`, `LOG-WA-01`: Fully compliant WA MH & SUD CPSS records.
- `PEER-WA-09`: Uncertified non-Medicaid grant peer (valid under WA voluntary title protection `WAC 246-929-030` / `RCW 18.420.030`).
- `PEER-OR-01`, `SUP-OR-01`, `LOG-OR-01`, `LOG-OR-02` (`PEER-OR-04` quarterly allied-license exception): Fully compliant Oregon records.
- `PEER-CA-01` (`CLIN-CA-01`), `PEER-IL-01` & `PEER-IL-04` (`SUP-IL-01`): Compliant commercial-track peers in expansion states.
- `PEER-NC-02` (`LOG-NC-02`), `PEER-NY-01` (`SUP-NY-01`), `PEER-CO-01` (`SUP-CO-01`): Compliant distributed-state records.

---

> **FICTIONAL.** *SOURCE DOCUMENT (Barroway Peer Services, invented). Contains planted gaps. Not a template; do not use.*
