# synthetic-entities

Fictional healthcare organizations, with documents and records that contain **planted compliance flaws and an answer key**, for testing tools that review HIPAA, 42 CFR Part 2 and state privacy compliance.

Each entity is an invented organization with policies, consent forms, business associate agreements, notices, patient-level request records and incident records. Some of them are wrong on purpose. Every planted flaw and every deliberate control (a passage that looks wrong but is fine) is labelled. Run your tool over an entity, then score what it reports against the key.

> **Everything here is fictional.** No organization, place, person, system or vendor in this repository is real, and none is based on a real one. Records carry patient tokens (`PATIENT-0001`), never names. The documents are **not templates**: they were written to be wrong. Do not adopt, adapt or rely on any part of them. Nothing here is legal advice, and the rule citations are unverified (see [Citations](#citations)).

## Entities

| Entity | Segment (archetype) | State overlays | Planted flaws / controls | Source documents | Patient-level records |
|---|---|---|---|---|---|
| Larkfield Recovery Services | SUD outpatient program under 42 CFR Part 2 (`sud-outpatient-part2`) | none (federal only) | 30 / 6 | 16, plus 2 revisions | 192 Part 2 consents, 22 access requests, 9 accounting requests, 23 disclosure-log rows, 12 privacy incidents |
| Quillmere Community Health | Integrated behavioral health agency (`bh-agency-integrated`) | WA | 9 / 3 | 12 | 189 HIPAA §164.508 authorizations, 22 access requests, 24 accounting requests, 70 disclosure-log rows, 6 suspensions, 30 privacy incidents |
| Lanternway Community Health | LGBTQ+ community health organization (`lgbtq-community-health`) | WA, CA | 15 / 5 (12 apply in a WA build, 15 in CA) | 29 (incl. 8 BAAs), plus 2 revisions | 30 access requests (CA) |
| Barroway Peer Services | Multistate peer support organization (`multistate-peer-support-org`) | US (50 states + DC) | 25 / 7 | 11 | roster and supervisor data files |

Some entities also carry labelled scenarios for agent-style checks (`fleet/`: document health, gap closure, regulatory watch), BAA contract-date sets (`baas/contract_dates.yaml`) and risk-register workbooks (`engagement/`).

## Where the answer key is

- **Documents.** `entities/<slug>/entity.yaml` → `planted_flaws` and `controls` is the machine-readable key: id, document, where the flaw sits, expected finding, severity. `entities/<slug>/MAPPING.md` is the same key as a readable table. Every source document carries a stamp, just inside its top and bottom notice, naming its answer key (`MAPPING.md`, `entity.yaml` → `revisions`, or for BAAs `baas/contract_dates.yaml`) and its own id, so a copied document still says what it is. The stamp says only where the key is, not whether this document has a flaw, so controls stay blind.
- **Records.** `entities/<slug>/records/<kind>/FLAWS.yaml` lists every record's expected verdict, its missing elements and its defects. Each record file (`<PFX>-<KIND>-Dnnn.yaml`) holds only the record, so you can feed it to a tool without the label. `records/MANIFEST.yaml` gives counts per case and a digest per kind.
- **Fleet scenarios.** Each scenario file holds its inputs and an `expected` block. Strip `expected` before you hand the inputs to the system under test.

This is the **dev split**. A held-out split with the same formats is kept private for blind scoring, so tuning against this data can't be scored on the same data.

## Using it

```
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt

.venv/bin/python tools/build.py --all          # render every entity for every supported state -> build/<entity>-<state>/
.venv/bin/python tools/check.py --all          # notices present, no unrendered markers, no personal names, records valid
.venv/bin/python -m pytest
```

Document templates (`*.md.j2`) take their state-specific wording from `states/<XX>.yaml` at build time, so `build/` is what you feed to a tool: rendered documents, a `profile.json`, the records and the expected findings. Files ending in `.md` are already final.

`check.py` can also screen every file against a denylist: set `SYNTH_DENYLIST` to a file of regexes, one per line (for example the names of real organizations you must never match). When it is unset, that screen is skipped with a note.

The record and scenario generators are not part of this repository. [CONTRACT.md](CONTRACT.md) describes every file format, and how each label was constructed.

## Layout

| Path | What |
|---|---|
| `archetypes/<slug>.yaml` | Segment patterns: constant practices, service toggles, typical documents, generic vendors, typical gaps |
| `entities/<slug>/` | `entity.yaml` (facts, planted flaws, controls), `documents/`, `MAPPING.md`, and where present `records/`, `fleet/`, `revisions/`, `baas/`, `engagement/`, `data/` |
| `states/_federal.yaml`, `states/<XX>.yaml` | Rule overlays. Every rule leaf carries `cite` and `verified` |
| `schema/*.schema.json` | JSON Schema (2020-12) for archetypes, entities and states |
| `tools/` | `build.py` (render), `check.py` and `records.py` (validate), `manifest.py` (digests), `engagement.py` (register workbooks) |
| `tests/` | pytest suite, including a throwaway fixture library in `tests/fixtures/` |

## Citations

Every state and federal rule leaf carries `verified: false`: its citation has not been checked against the current text of the law. The rule readings were good enough to build test labels from. Check them yourself before you treat them as a statement of the law. Corrections are welcome.

## How the data is kept fictional

[RULES.md](RULES.md) lists the rules every file follows: invented names, checked against real organizations and towns; roles instead of people; generic vendors instead of brands; and nothing taken from a real organization, even redacted. If something here matches a real organization, person or place, please report it privately (see [SECURITY.md](SECURITY.md)) so it can be renamed.

## License

[MIT](LICENSE).
