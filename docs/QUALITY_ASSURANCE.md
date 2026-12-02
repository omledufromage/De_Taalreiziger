# Quality Assurance — binding execution guide (V10.0 alpha7)

**Authority:** The root `LANGUAGE_LEARNING_CHARTER.md` overrides this guide. An AI agent must read it in full and then this guide **before editing game content**. The QA command is the project's quality audit (kept in the private repository; not part of the public copy), run from the project root; it writes a JSON and a Markdown report. Do not edit the generated report by hand. In the public copy, run the fast tests, `python3 tools/run_tests.py`.

## Release stages and interpretation

1. **DRAFT** — a proposal or content file, not integrated.
2. **PROTOTYPE / ALPHA** — playable slice passing applicable automated checks, but not fully independent linguistic evaluation.
3. **REVIEWED CONTENT** — all new/reworked quests have complete records, seven Q gates with real evidence, a separate Dutch/CEFR editorial signoff, and successful terminal positive/negative playthroughs.
4. **RELEASE CANDIDATE** — complete world/transport connectivity, no high/critical defects, representative reviewed samples across all environments and CEFR bands, release consistency.
5. **CERTIFIED** (never implied by default) — separate evaluation of actual language-learning results, including unfamiliar transfer tasks and human review. Neither a successful test run nor a large room count proves language proficiency.

The current V10.0 alpha7 is **ALPHA**. It must not be described as fully compliant legacy educational material. Existing 2,176 legacy rooms have **not** all been linguistically reviewed.

## Mandatory dimensions, evidence and thresholds

| Check | Measurable evidence | Pass threshold / release disposition |
|---|---|---|
| Release identity | Manifest, readme, agents, title | Same release number; test `test_release_consistency.py` |
| World IDs | `world_export.json`, `room_settings.json` | All IDs unique; all area/district IDs and exit targets valid; count from data, never target estimates |
| Reachability | Unified walk + paid-travel topology | Every room reachable from start with supported transport; report separate walk-only count |
| Maps | `legacy_region_registry.json` and transport routes | 33/33 legacy themed regions have an identified institution and return; physical travel does not masquerade as local footpath |
| Fantasy map | `docs/GEOGRAPHY_SOURCES.md` | Each new physical route marked source-supported or explicitly inferred; no invented canonical precision |
| Room prose | actual room text, review log | **17/20** for each primary/critical authored room, no criterion <3/4; sampling across settings/CEFR; humans/agents must assess, never auto-score fluency |
| NPCs | actual NPC description and command | 100% of critical new NPCs are examinable, distinct in appearance/action, context-appropriate |
| Quests | `quality/reviews.json` | 12 required fields; Q1–Q7 **all** substantiated; negative tests; **independent Dutch/CEFR signoff required** to move beyond provisional |
| Grammar/articles | contextual noun tests + editorial review | Zero known high-confidence wrong DE/HET labels; ambiguous cases unhighlighted; full lexicon not automatically certified |
| Learning evidence | task traces and checker contracts | False answers uncredited; retries; hints; explicitly limit grading to verifiable facts |
| Economy | `foundation.py` and playthroughs | Nonnegative prices/balances, no repeat payouts on same job/day, no unsellable critical item loss, affordable work recovery |
| Backpack | `foundation.py` and playthroughs | 12 slots enforced, items cannot duplicate/disappear, save/reload stable |
| Transport | route graph + game clock | Tickets cost real money and time, only between supported locations, return work available |
| Terminal | `tests/` | Colours and no-color, room heading, movement, prompts, NPCs, state persistence |
| Native Dutch / CEFR | named editor and dated review | Cannot be certified solely by unit tests; track `PENDING` explicitly |
| Learning transfer | novel unseen task variants and user performance | `PENDING` until tests designed and performed; job completion alone not a language assessment |

### Editorial scoring rubric — room descriptions (0–4 each)

1. **Natural Dutch** — idiomatic language and authentic contemporary register.
2. **Place specificity** — descriptions correspond to verified mapped location or clearly framed learning exhibit.
3. **Distinctiveness** — not repeated boilerplate; at least one location-specific observation.
4. **Learning usefulness** — useful observable vocabulary/context without a forced unrelated quiz.
5. **Interactivity integrity** — objects, directions and NPCs described genuinely exist and work.

Score critical new rooms at least 17/20 and >=3 in every dimension. Reviewer, date, room ID, individual category scores, issue list, and correction evidence must be entered in a future `quality/room_reviews.json` file; **never manufacture editorial scores from automated tests**. Samples must represent all types and CEFR levels, and any systemic problem expands review scope. Room text isn't approved simply because the code can load it.

### Quest quality: strongest release gate

For every new or substantially revised quest, provide machine-readable fields: `quest_id`, `title`, `story_goal`, `cefr_target`, `language_objectives`, `transfer_scenario`, `input_evidence`, `player_language_action`, `validation_contract`, `feedback_and_retry`, `narrative_consequence`, `dependencies_and_routes`, `review_and_tests`, `gates`, `review_status`.

Each Q1–Q7 records an assessment **and evidence**, not only a checkbox. Test at least one correct route, one wrong answer, recovery path, saved state, and whether the task can be completed without using Dutch. When no meaningful language is required, reject the quest even if it has a reward. Narrative-only museum/library gateway access is **not** claimed as a quest.

**Honest grading:** accepting `werk antwoord` verifies only the specified information. `opdracht antwoord` verifies factual choice and the real delivery. Do not award grammar accuracy, communicative competence or CEFR progression based only on exact answers. Full open writing remains ungraded. Record actual coverage honestly.

### Always-run command

Run the project's quality audit (kept in the private repository; not part of the public copy) from the project root. In the public copy, run `python3 tools/run_tests.py` instead.

The audit executes key regression suites and its additional checks, then writes a machine-readable report with statuses `PASS`, `FAIL`, `NOT_ASSESSED`. A `PASS` reports what the **automated test** checked, not a blanket educational guarantee. A `NOT_ASSESSED` is an explicit blocker for asserting independent linguistic certification; it is allowed in an honestly labelled alpha checkpoint. Nonzero exit on mechanical failure.

### Reviewer workflow and code changes

- Read root charter, plans, this QA guide and current source.
- Identify changed file/room/quest IDs and which review entries to update.
- Record each review's human or agent reviewer identity (not a fabricated human name), ISO date, score/evidence links, and approval state. An agent's own opinion is not independent human review.
- Run negative and unseen-transfer tests; note where they are missing.
- Fix failing mechanics first. Do not inflate score, delete adverse tests or relabel `NOT_ASSESSED` as `PASS`.
- Update documentation, manifest and geographic registry, rerun audit, retain report artifact, and disclose unresolved issues.

## alpha5 regression additions

`tests/test_institution_tasks.py` checks both new language tasks from start to end, including wrong answers, unlimited retries, early-submit prevention, one-time payment, learning evidence and saved states. Structured records live in `quality/reviews.json`, with **PENDING** independent Dutch/CEFR and unseen transfer review. The test suite cannot certify these manually assessed aspects.


## Alpha5 additional release gates

- The directed `foundation.ROAD_LINKS` graph must be symmetric, contain exactly the three documented physical links, and be traversable in the actual terminal client; compare live room reachability with and without paid travel.
- Test local paid-work recovery when a character arrives in Daggerford or Luskan without return fare. The game must not award negative balances or a duplicate task reward.
- The two new regional quests require four independent source-based answers and submission at their designated recipient; wrong responses must not advance stages or pay.
- All twelve authored rooms must have distinct original descriptions, description-bearing NPCs, truthful physical room settings, and a `PENDING` editorial record. **No independent native-language certification is claimed.**
- New source links and uncertainties are in `docs/GEOGRAPHY_SOURCES.md`; game fare and duration are not lore claims.

## Alpha6 mandatory narrative-case checks

1. All four cases have separately navigable investigation offices and two evidence sites, each with individually written character descriptions.
2. All cases require two source observations and three verifiable factual responses. Insufficient evidence must not advance the quest.
3. Wrong answers cannot award progress or money; retries are available. Completed cases pay once even after save/reload.
4. The protected-plant case requires a permitted cultivated cutting and prohibits collecting protected wild plants. The cutting is tracked as protected quest state, not a merchant-saleable good.
5. Tests must exercise real terminal movement along at least one entire office–clue–office path, not merely set internal room IDs.
6. All 33 archive gateways remain reciprocal; the 2,112 archived thematic rooms and 64 original wilderness rooms remain accessible and **not linguistically certified**.
7. Run `tests/test_alpha6_narrative_cases.py` and the project's quality audit. Never equate 7/7 preliminary agent checkmarks with independent native-speaker language certification.

## Alpha 7 additional binding checks

- Run `tests/test_alpha7_unified_quests_and_towns.py`: six real settlements, 27 unique authored rooms and all six evidence cases. Check `quest` is the **only advertised quest command namespace**; `zaak` must display only a retirement message. Older task aliases may remain as compatibility adapters but all must be manageable from `quest`.
- For each narrative case, a failed interview topic, missing source, incorrect fixed answer or unsupported conclusion **MUST NOT** increase verified language evidence or pay any money. Re-reading an already reviewed document **MUST NOT** count as new progress. A correct outcome must have **two documents + two witness interactions + three fact checks + cited conclusion + in-person handoff**.
- `quest lijst`, `quest volg <number>`, `quest stop` and prompt tracking must not lose accepted task state. Reload a completed case and verify one-time reward. Tests must cover protected plants and non-saleable cultivated cuttings separately.
- Check every added room has distinct prose, named NPC description, legitimate scenery, CEFR badge, own room-setting colour and valid local exits. `quality/room_reviews.json` retains **PENDING** independent editorial for all newly written rooms; tests only validate structure and baseline distinctness.
- Check paid road graph is reciprocal and every new settlement has a market, caravan stop, paid workpost and return path. `atlas` MUST reflect `foundation.ROAD_LINKS` automatically, not hard-coded outdated stops. A bankruptcy recovery path may require multiple different in-game days.
- **Coverage snapshot for Alpha 7:** 2,247 rooms; 40 regions; 143 subregions; 6 physical settlements; 21 provisional task records; 6 narrative cases; 2,176 legacy rooms accessible but **0 individually recertified**. 2,196 walking-accessible from the old start and all 2,247 reachable by explicit paid travel and physical exits. Record both figures.


## Alpha8 additional release acceptance gates — +104 rooms

- **Source geography**: Four inland centers on documented road corridors, no invented canonical mileages. The game connects 10 paid transport stops and permits no direct long-distance `noord` exit between settlements. See `docs/GEOGRAPHY_SOURCES.md`.
- **New room integrity**: Exactly 26 rooms in each of Triboar, Yartar, Longsaddle and Mirabar; 104 new IDs, 104 distinct Dutch descriptions, named/inspectable scenery, honest environment colours and level labels. All 5×5 local grid cardinal exits are reciprocal; each caravan stop connects to the north gate. `tests/test_alpha8_104_rooms.py` verifies these constraints. The 5×5 map is a purpose-built game abstraction, **not a published town plan**.
- **Quest integrity**: Four new cases use **quest only**, actual documents/witnesses in town, three comprehension facts, cited conclusion and in-person report. Wrong answers/unsupported conclusions grant no money, and completed tasks cannot pay twice after save/reload. Formal Q1–Q7 design evidence in `quality/reviews.json`; neither agent-authored checks nor unit tests certify native-quality Dutch.
- **Economy**: All ten towns have markets and paid workposts. All caravan fares can be recovered locally by a zero-currency character over up to three verified distinct paid jobs. The working system permits waiting another in-game day when needed; no cash softlocks.
- **Real counts**: Current world 2,351 rooms / 44 regions / 151 subregions; 2,196 walking-reachable from old start, 2,351 with paid travel; 25 provisional language-task records (21 pre-Alpha8 + 4 new). All 2,176 old rooms accessible but 0 individually editorially recertified. Retain PENDING manual reviews for all 104 new rooms; automated structural checks are **not** quality scores.
- **Release verification**: the project's quality audit includes all prior suites and Alpha8's new regression test; doc/checkpoint versions and the packaged ZIP's source must agree. Independent Dutch editor/CEFR review and novel transfer tests remain `NOT_ASSESSED`.


## Alpha9 mandatory city-first lore verification and regression gates

- Compare `geography_registry.json` with `docs/ALPHA9_LORE_AND_CITY_FIRST_PLAN.md` and current Forgotten Realms Wiki source pages. Triboar must be classified as a northern **town**, Longsaddle as **hamlet**; major cities P0. Do not fabricate canonical locations of invented room interiors, civic services or educational institutions.
- Alpha9 new rooms: 67 distinct, appropriately situated authored spaces in 6 named locations; all 67 have an inspectable, nonportable feature and correct setting colour. Every new named NPC is examinable and distinct; independent Dutch/CEFR signoff remains `PENDING` in `quality/room_reviews.json`.
- Total 2,418 active rooms/48 regions/158 subregions; 2,176 accessible legacy rooms unchanged and **zero** individually recertified. Alpha8's 104 rooms continue under their historical regression slice; don't weaken old negative/quest tests to achieve release PASS.
- 14 market, guild and caravan services in the actual live graph. Tests must cover multiword destinations and preventing unhandled `reis gewone` at newly introduced stops; multi-day road services may abstract intermediate points but not pretend a single footstep.
- Two new civic cases must satisfy the charter's seven mandatory gates: inspect original Dutch sources in two physical rooms; talk to two witnesses with distinct topics; identify three independently supported facts; give a cited conclusion; submit to the proper NPC. Test wrong guesses, no early payout, repeat completion, and save/reload. Automated fact matching does **not** assess unrestricted Dutch reasoning, legal findings or grammar.
- Run `tests/test_alpha9_major_cities_and_lore.py` and the project's quality audit. File and heading versions must agree. Audit output must mark independent editorial validation and transfer evidence `NOT_ASSESSED`.
