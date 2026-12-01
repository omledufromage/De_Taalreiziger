# DE TAALREIZIGER — LANGUAGE-LEARNING CHARTER

**Status:** MANDATORY / normative development policy  
**Adopted:** 27 November 2026  
**Applies to:** Every human contributor and AI agent, including ChatGPT, working on De Taalreiziger  
**Baseline at adoption:** V9.9, terminal-only  
**Scope:** All future designs, code changes, new content, rewrites, audits, and release decisions  
**Priority:** Educational purpose > narrative spectacle > room count > feature count

> **Non-negotiable mission:** De Taalreiziger is **a Dutch-learning system embedded in a fantasy text adventure**, not a fantasy RPG with occasional Dutch exercises. Every substantial gameplay system must support, or at minimum not undermine, acquisition of natural, transferable, contemporary Dutch.

This document is a **binding project charter**, not a suggested style guide. All agents **MUST read this entire document before planning or editing the game**. `AGENTS.md` is the entry point that points here. If a design, earlier plan, generated content, or implementation conflicts with this charter, **stop the conflicting work, document the conflict, and follow this charter** unless the user explicitly revises the charter. Never silently weaken its standards to meet a room-count or release deadline.

## 1. What success means

The player should become more capable of understanding and using **contemporary Belgian Dutch**, while enjoying a coherent medieval-fantasy world. The game should provide meaningful reading, writing, vocabulary retrieval, grammatical practice, feedback, and repetition in context. A player's *quest progress is not proof of language proficiency*.

Success requires all of the following:

1. **Meaningful communication:** The player has compelling, credible reasons to understand or produce Dutch in order to accomplish tasks.
2. **Transferability:** Most explicitly taught language applies outside the fantasy world.
3. **Natural language:** Dialogue and prose are idiomatic modern Dutch, with suitable Belgian usage and register; no default faux-medieval Dutch.
4. **Appropriate challenge:** Learners can explore many places at different language levels; task difficulty is not locked to geographical remoteness.
5. **Reliable feedback:** The game never claims to have validated something its checker cannot determine.
6. **Coherent adventure:** Geography, transport, NPCs, economy, and quests behave consistently so the player can concentrate on the language.
7. **Measured learning:** Unseen comprehension and production tasks provide evidence of learning independently of movement, money, or loot.

## 2. Binding design rules

### 2.1 Linguistic priority (MUST)

- **MUST** define a learning objective for each new or substantially revised quest, interactive service, and instructional encounter.
- **MUST** make core learning tasks require language comprehension or meaningful language production, not only clicking, fetching, or repeating a rigid command.
- **MUST** use modern, idiomatic Dutch appropriate to the character, situation, and CEFR level. Fantasy naming is allowed; archaic wording is not the default.
- **MUST** keep separate *game achievement* (quest complete) and *language evidence* (what the player actually understood or produced).
- **MUST** provide feedback or an appropriate self-check path, and avoid giving unearned credit.
- **MUST** avoid pedagogical traps: incorrect **de/het** labels, unsound grammar corrections, impossible prompts, unclear answer criteria, and misleading CEFR tags.
- **MUST NOT** make essential learning dependent on unimplemented natural-language understanding. If the parser accepts only structured choices, say so and design a genuine comprehension task around those choices.

### 2.2 Fantasy as setting, not linguistic model (MUST)

- **MUST** preserve the sense of an interconnected adventure world with credible settlements, routes, shops, natural environments, and social relationships.
- **MUST** distinguish original game invention from verified Faerûn geography/lore. Use original prose; do not copy copyrighted setting descriptions or map art.
- **MUST** ensure that the majority of *assessed/reviewed* vocabulary is useful modern Dutch. Obscure fantasy terms may enrich descriptions but must not dominate drills or mastery scores.
- **MUST** preserve dedicated **contemporary Belgian-life scenarios** for school/parents, health care, appointments, administration, work, housing, and written communications. Do not replace these with medieval analogues and call them equivalent.
- **MUST** treat the game as a text-first reading/writing tool. Do not claim it trains pronunciation, listening, or spontaneous speaking without implemented and assessed audio/speech capabilities.

### 2.3 Curriculum and access (MUST)

Use the [official game language references](docs/LANGUAGE_REFERENCES.md) when choosing or reviewing levels, grammar and vocabulary.

- **MUST** specify target CEFR level **per quest, conversation, exercise, and text**, rather than making distant cities intrinsically C1-only.
- **MUST** make major destinations accessible to learners at multiple levels: at least basic functional exchanges plus deeper advanced activities where appropriate.
- **MUST** progressively recycle important grammar and vocabulary with variation, not identical template repetition.
- **MUST** distinguish *required core learning vocabulary* from incidental fantasy/world vocabulary.
- **SHOULD** aim for this distribution of deliberately taught/reviewed vocabulary over a content release: **50% everyday/high-frequency**, **20% practical/administrative**, **20% general descriptive/academic/abstract**, **at most 10% fantasy-specific**. This is a design target, **not a scientifically proven optimum**; report actual measured proportions and justify deviations.
- **MUST** include both reading comprehension and productive language opportunities across each substantial quest arc; a quest need not force unsupported free-text grading.

## 3. SPECIAL PRIORITY: linguistically meaningful quests

> **HIGHEST-PRIORITY CONTENT REQUIREMENT:** A quest is not acceptable merely because it has an interesting story, a correct graph, or a reward. **The learner must have a meaningful linguistic job to do.** All new primary, side, commercial, travel, and repeatable-job quests follow this section.

### 3.1 Definition

A **linguistically meaningful quest** is a sequence of actions in which the player must use Dutch to obtain, evaluate, communicate, or apply information that matters to a believable in-world goal. The Dutch language is **part of the challenge and decision**, not an unrelated quiz inserted between unrelated fetch steps.

A quest's story goal, language objective, and success condition **MUST be causally linked**.

### 3.2 Mandatory quest design record

Every new/reworked quest MUST have a machine-readable or versioned authored record containing:

| Required field | Meaning |
|---|---|
| `quest_id` / title | Stable identifier and natural Dutch title |
| `story_goal` | In-world problem and why anyone cares |
| `cefr_target` | CEFR level plus optional easier/harder paths |
| `language_objectives` | **Specific** vocabulary, functions and grammar (not merely “practise Dutch”) |
| `transfer_scenario` | Real-life situation the skill generalizes to |
| `input_evidence` | Which Dutch text, dialogue, signs, clues, or documents must be understood |
| `player_language_action` | What player must **understand, choose, ask, explain, compare, negotiate, summarize, or write** |
| `validation_contract` | Precisely what the implementation can objectively check; accepted variants; where manual/self-assessment is needed |
| `feedback_and_retry` | Errors, hints, retry path, explanation, and no false mastery claims |
| `narrative_consequence` | How comprehension or expression changes the outcome |
| `dependencies_and_routes` | Required rooms/NPCs/items, transport, money, state flags, recovery routes |
| `review_and_tests` | Language QA, playthrough checks, negative tests, author/reviewer status |

A quest **MUST NOT ship** if these fields are missing or purely decorative.

### 3.3 Non-negotiable quest acceptance test (all seven required)

**Q1 — Authentic purpose.** Is the situation credible in its location and social context? Does the player know what they are trying to accomplish and why?

**Q2 — Language is necessary.** Must the player understand or produce relevant Dutch to make meaningful progress? If the same outcome is achievable through repeated `neem`, `ga`, `geef` without attending to the Dutch content, **FAIL**.

**Q3 — Transfer to real Dutch.** Does the quest practise a documented function transferable to real life (e.g., asking for information, comparing offers, directions, reporting events, explaining a problem, requesting a service, interpreting conditions)? If only fantasy-specific lore is learned, **FAIL** for a core quest.

**Q4 — CEFR and register.** Is the language suitable for its stated level? Are formality, Belgian usage, instructions, and plausible alternatives handled accurately?

**Q5 — Honest, useful assessment.** Can the game actually determine whether an answer meets the stated criterion? Are alternative valid answers accepted and uncertain/free-form answers treated honestly? **Never reward “correct grammar” when only length or keyword matching was checked.**

**Q6 — Feedback and recovery.** Does a wrong answer explain or hint at the issue, allow another attempt, and avoid irreversible loss or a dead end?

**Q7 — Narrative integration.** Does the language response affect information gained, a decision, relationship, route, price, or outcome, rather than being a disconnected exercise gate?

**Release gate:** **7/7 PASS**, with traceable evidence, for every new or significantly rewritten quest. A checklist alone is not evidence: test gameplay states and inspect actual Dutch text. If a requirement cannot be satisfied with existing mechanics, **reduce the quest's claims or implement the necessary support before release**.

### 3.4 Anti-patterns: reject on sight

- **Fetch-only:** “Bring three apples” with no comprehension, communication, or meaningful language purpose.
- **Decorative quiz:** A random tense question stands between the player and an unrelated treasure chest.
- **Command memorization:** The game teaches `koop brood`, then awards full language progress without requiring an understandable request, price comparison, or response to a merchant.
- **False free-text grading:** A response is marked “grammatically correct” merely because it contains three required words.
- **One-answer rigidity:** Only one sentence is accepted even though several natural Dutch formulations are valid.
- **Fantasy-only syllabus:** Mastery is dominated by swords, spells, and armour while appointments and ordinary communication are neglected.
- **Quest inflation:** Hundreds of trivially renamed quests reuse the same dialogue or test.
- **Geographical nonsense:** An NPC or quest assumes an impossible sea route into an inland fortress.
- **Financial trap:** The quest requires a paid journey but gives no viable way to earn the fare or reach a safe recovery route.

### 3.5 Good example: merchant delivery, A2–B1

**Story:** A Waterdeep merchant needs supplies delivered to Neverwinter. Two caravans offer different departure days, costs, baggage allowances, and travel times. A customer needs the package by a certain date.

**Dutch tasks (integrated into story):** Read two offers; identify dates/prices; ask a clarifying question; compare options; explain the selected itinerary to the merchant. The choice determines payment, arrival time, and quest progression.

**Transfer:** Comparing services, understanding schedules and conditions, polite clarification, explaining a decision.

**Assessment:** Deterministic checks verify extracted details and route feasibility; structured answer alternatives are accepted. Optional free writing receives coaching or an explicitly labelled rubric/self-assessment, **not a fictitious grammar score**.

**Recovery:** Both options can be reviewed again; errors explain the misread condition; player can earn a fare, choose a cheaper route, or receive reimbursed passage as appropriate.

### 3.6 Good example: school communication, contemporary B1

**Story:** In a clearly signposted modern-life scenario (not disguised as medieval administration), the player must understand a school notice, identify an absence procedure, and draft an appropriate message to a teacher.

**Dutch tasks:** Read the notice; identify dates and requirements; distinguish *je/u*, select a polite formulation; draft a message.

**Transfer:** Contemporary Belgian school communication.

**Assessment:** Exact facts can be checked objectively. Free composition gets transparent, limited feedback or human review; no unsupported claim of full correction.

### 3.7 Quest and learning analytics

Record, with user privacy and local storage in mind:
- Completed *game objective* versus passed *linguistic checkpoint*.
- Number of attempts, hints used, and item/route assistance.
- Skill tags, CEFR target, and whether an assessment was **verified**, **partially checked**, or **self-reviewed**.
- Encounter frequency and delayed revisits for vocabulary/grammar.

**Never convert quest completion directly into a proficiency level.** Any learning dashboard must explain what it actually measures.

## 4. Room and NPC content requirements

A room is not educationally complete merely because it has 100 words or a CEFR tag. New/revised room prose MUST:

1. Be **distinctive, geographically appropriate, natural Dutch**, with credible sensory details, not a repeated generic template.
2. Match its declared level or clearly signal optional advanced texts.
3. Present interactable objects and people that genuinely exist in game state; do not advertise scenery as portable loot.
4. Have relevant, accurate DE/HET annotations only for **actual nouns in context**; ambiguity should remain unmarked when uncertain.
5. Connect to a useful observation, dialogue, task, or route at an appropriate density; decorative passage rooms are allowed intentionally, not as mass filler.
6. Maintain the compact terminal layout: **environment-coloured room name [neutral region] [red CEFR]**; omit ordinary subregion labels. No browser work unless explicitly requested.

NPCs with instructional roles MUST have specific functions, appropriate variation, and dialogue that reflects place, relationship, and quest state. Do not meet regional-content quotas by recycling one NPC script with renamed characters.

## 5. Geography, transport, and the economy must support learning

**Map integrity**
- Roads connect plausible land destinations; ships/ferries connect navigable water; mountain access respects pass geography; magic portals are explicitly exceptional.
- World, regional, and local maps derive from the same authoritative graph and stable IDs.
- Distances and durations are consistent with each other and with game time; any departure restrictions are visible to the player.
- Regional identity does not determine every room's setting colour; classifications are per room.

**Transport and commerce**
- Buying tickets, food, accommodation, backpacks, equipment and mounts provides natural Dutch practice (prices, quantities, questions, comparisons, conditions).
- Fares, merchant stock, salaries, item values, sale prices, container capacities, and inventory persistence MUST be real mechanics before the documentation advertises them.
- Players MUST have credible, repeatable methods to earn money (jobs, delivery work, services, quests, sale of appropriate found valuables), including a no-money recovery path.
- Critical quest objects MUST be protected from accidental sale, loss, or irreversible blockage.
- A backpack MUST be inspectable with reliable inventory transfer and clear capacity rules; it is not merely a cosmetic inventory bonus.
- Survival needs and transport costs MUST create choices, not punitive distractions from Dutch learning.

**Modern-life content**
- Preserve a separate, clearly signposted path to authentic modern Belgian scenarios. A guild letter or fantasy healer visit does not replace real e-mail, school, medical, housing or administrative vocabulary.

### 5.1 Build the world around playable places (MUST)

- **MUST** start with what the player can observe and do in a place, the Dutch they need there, and the change their action can produce. Add places that serve the route, the story, or transferable language practice.
- **MUST** distinguish streets, intercity walking routes, paid services, and curated learning gateways. Use the room and service data as the authority for connections. Keep original local geography and schematic maps consistent with the documented campaign setting.
- **MUST** give authored quests an in-world opening. Let a person raise a problem or give the player something to examine. Keep `quest aanbod` available when asked for as a beginner aid. Keep the accepted quest journal separate. Clue discovery alone grants neither acceptance nor verified evidence.
- **MUST** keep reusable rules in the owning engine module and author local content with the room, catalog, quest, or campaign that owns it. Extend the existing quest command family and shared rules. Preserve stable identifiers and saved outcomes when editing presentation.
- **MUST** validate edited world sources through the world builder and test affected features in the terminal. Check return paths, essential quest contacts and the saved outcome of a representative playthrough.

The [world-building and modules guide](docs/WORLD_BUILDING_AND_MODULES.md)
maps these principles to the current source files and contributor workflow.

## 6. Quality-control gates: mandatory for every feature/release

A feature MUST NOT be marked complete solely because code compiles. Every agent MUST create or update relevant tests and retain evidence.

### Gate A — Educational design review
- Each quest's 12-field design record complete.
- Each new/reworked quest passes **Q1–Q7** (all pass).
- Explicit vocabulary distribution report for each substantive content tranche, showing core versus world terms.
- CEFR/register review, including natural Belgian usage and noun article accuracy where highlighted.

### Gate B — Language-function testing
- Positive tests: valid answers and equivalent formulations work.
- Negative tests: wrong facts, wrong grammatical forms where explicitly assessed, ambiguous words, and unverified writing are not credited as verified.
- Retry/hint/help paths work in the **terminal**, not only in a dormant browser feature.
- Unseen-transfer test samples assess the same function with different names, objects, and wording.

### Gate C — Gameplay and world testing
- Every room is reachable by intended means; no broken or nonsensical links; map and routes agree.
- Every accepted quest has a complete path, including money, items, time, transport, NPC state and alternate recovery paths.
- Economy invariants: no free infinite-money exploits, negative prices, unavoidable bankruptcy locks, or vanishing container contents.
- Persistence works across save/load and does not invent progress.
- Prompt, noun highlighting, inventory, quest and room colour regressions pass.

### Gate D — Content audit by sampling and targeted review
- **100% structural checks** on room/quest/route IDs and required fields.
- **100% automated quest validation-contract checks** for new quests; human/agent editorial review of the actual language of **every primary quest**.
- **All** flagged grammatical/article ambiguities and critical pathways must be individually resolved; never assume a noun lexicon was independently validated when it was not.
- Sample ordinary rooms and side quests across **all CEFR levels, environments and settlements**. If systematic templating, unnatural text, or difficulty mislabelling is found, expand the review and block release until corrected.
- In terminal playtests, complete at least one representative purchase, sale, transport journey, container interaction, and multi-stage quest for each newly added system.

### Gate E — Honest release report

Each release report MUST state:
1. What is genuinely implemented versus planned.
2. Current world counts, quest counts, and valid routes from actual data, not a target spreadsheet.
3. Which educational, structural, economy, and terminal tests passed, failed or could not run.
4. Known linguistic limitations, unsupported kinds of automated grading, and unreviewed content.
5. Documentation-version consistency, including `AGENTS.md`, this charter, README, manifests, and package naming.

**Blocked gate means not releasable as a completed feature.** A clearly labelled experimental prototype may exist, but it MUST NOT be represented as meeting this charter.

## 7. Required agent workflow

At the start of **every development task**, the responsible agent MUST:

1. Read root `AGENTS.md`, **this entire charter**, and the [world-building and modules guide](docs/WORLD_BUILDING_AND_MODULES.md). Then read the relevant implementation plan and current code.
2. State which educational objectives the requested feature supports, and whether it could displace higher-value Dutch practice.
3. Identify impacted quests, vocabulary, maps, economy, terminal UI, saves, and tests.
4. Implement a small, integrated slice first; verify the learning loop before multiplying rooms or quests.
5. Run and document the relevant quality gates from §6.
6. Update `AGENTS.md` and player documentation **without claiming nonexistent mechanics**; preserve the charter link.
7. Report any exceptions, failed checks, and unresolved uncertainties openly.

Before submitting new quest content, an agent MUST answer in its change notes: **“Why does the player need to use Dutch here, and what transferable language skill is being practised?”** If that cannot be answered specifically, the quest is not ready.

## 8. Authority, change control, and existing content

- This document **overrides** conflicting proposals, templates, room quotas and earlier feature notes for all future work.
- The user may amend it explicitly. An agent **MUST NOT** weaken it unilaterally.
- Older content in V9.9 is a **legacy baseline**, not a declaration that all 2,176 rooms and existing tasks meet the new charter. Existing deficiencies should be logged and improved incrementally; **every new or substantially changed quest must comply immediately**.
- The Faerûn expansion's **960-new-room / 3,136-target** estimate is a planning figure, **not an educational objective**. If rigorous quality cannot be maintained at that scale, **reduce scope rather than lower standards**.
- Fan-world naming and IP boundaries require separate release review if public distribution is contemplated.
- Maintain the terminal as the sole actively supported client until the user explicitly reverses that decision.

## 9. Standing review checklist (copy into every future audit)

```text
[ ] Read AGENTS.md + LANGUAGE_LEARNING_CHARTER.md in full.
[ ] New/reworked quests: design records completed; Q1–Q7 all passed.
[ ] Every substantial interaction has a specific transferable Dutch objective.
[ ] No quest is solvable by command memorization alone where language learning is claimed.
[ ] Natural Belgian Dutch, CEFR, formality, and DE/HET accuracy reviewed.
[ ] Valid alternatives, retries, help, and truthful validation tested.
[ ] Contemporary school/health/administrative/life content remains accessible.
[ ] Routes, timing, shops, transport, inventory, containers and currency behave as advertised.
[ ] Geographic graph, local exits, and maps agree.
[ ] Tests include unseen transfer, negative cases, and actual terminal playthroughs.
[ ] Release docs distinguish implemented vs planned and report unreviewed content.
[ ] Educational quality prioritized over room/quest count.
```

**Final rule:** If a proposed feature makes the game bigger or more fantastical but not a better tool for learning Dutch, **redesign it, constrain it, or do not implement it**.
