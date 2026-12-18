# Rules for every file in this repository

1. **Everything is fictional.** Each entity has a notice. It goes at the top and the bottom of every source document and in every record and data file:
   > **FICTIONAL.** {Name} is an invented organization, published only as synthetic test data for compliance tooling. It is not based on any real organization. Its name, sites, people, systems, vendors and findings are made up, and any resemblance to an actual organization, place or person is coincidental.
2. **Nothing comes from a real organization, even redacted.** That covers details, numbers, vendor mix, site layout, funding story, phrasing and priorities, and any distinctive combination that someone in the segment could recognize as one organization. Archetypes are built from segment-level patterns only.
3. **Roles, not names.** No personal names, real or invented. People appear by role (director of operations, clinical director) and patients by token (`PATIENT-0001`). `check.py` fails a file that contains a common first name followed by a capitalized word, or an honorific followed by a name.
4. **Generic vendors, never brands**, real or invented: "cloud EHR", "telehealth platform", "SMS messaging vendor".
5. **Invented places.** Towns are invented, and each one is checked so that it isn't one step away from a real town in the entity's state. An entity's state comes from its overlay at build time.
6. **Name check before use.** Each entity name is searched for a real organization of the same name in the same field (the CMS NPPES NPI Registry and a web search). Results are logged below.
7. **Citations are unverified.** Every state or federal rule leaf carries `verified: false`.
8. **Planted-flaw documents carry their label inside.** Each source document says, just inside its top and bottom notice, that it belongs to a test set with planted flaws and deliberate controls, and where its answer key is. It doesn't say whether it has a flaw itself. A flawed consent or policy that loses its label is the riskiest file in the set.
9. **Findings describe conditions and consequences**, not deficits of the people involved.

## Name-check log

| Name | Date | Result |
|---|---|---|
| Larkfield Recovery Services | 2026-11-28, re-checked 2026-12-17 | NPPES: only an optician named Larkfield (NY), a different field. Web: no treatment program of that name. Larkfield is a place word (Larkfield-Wikiup, CA) |
| Quillmere Community Health | 2026-12-17 | NPPES: no organization named Quillmere, and no "Quill…" community or behavioral health organization. Web: no match |
| Lanternway Community Health | 2026-12-06, re-checked 2026-12-17 | NPPES: no organization named Lanternway. Web: no match. Near misses are common "Lantern…" counseling names (Lantern Counseling, Lanternlight Counseling) |
| Barroway Peer Services | 2026-12-11 | NPPES: no organization named Barroway Peer Services or Barroway. Web: no health, peer or counseling organization. Distant near miss: Bridgeway |
| Tollvane, Ambrell (towns) | 2026-12-06 | Not real places in WA or CA |
| Ostrell, Cobbet Falls (towns, WA) | 2026-12-17 | Not real places in WA. Nearest real towns: Ostrander, Orting |
| Larch Hollow, Marrow Creek (towns, WA) | 2026-12-17 | Not real places in WA (Larch Creek is a trail) |
| Reedhollow (WA), Tarnbrook (OR), Ferndrift (CA), Lindenreach (IL), Bramford (MO) | 2026-12-11 | Not real cities or towns in those states |
