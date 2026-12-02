# World building and game modules

Read the [Language-Learning Charter](../LANGUAGE_LEARNING_CHARTER.md) before
designing content. Use the [QA guide](QUALITY_ASSURANCE.md) for verification. This
guide describes the current terminal game and where to make changes.

## Start with the player's experience

Design a place around what people do there. A market supports reading prices
and resolving a delivery mix-up. A workpost supports clarifying instructions.
A road junction supports giving directions. Decide what the player should
understand or express in Dutch and what changes when they act on it. Prefer
reusing a suitable place or building one playable branch through an existing
district. Add rooms when the route, activity, or story needs them.

*Kronieken van Faerûn* takes place in western and northwestern Faerûn after
the War of the Silver Marches. Prioritise established cities and useful
connections. Consult the [postwar world reference](POSTWAR_WORLD_REFERENCE.md),
[geography sources](GEOGRAPHY_SOURCES.md) (which include the geographic scope)
and the [city-first plan](ALPHA9_LORE_AND_CITY_FIRST_PLAN.md) for the setting
and provenance.
Original local stories, streets, travel times, and schematic maps are game
design choices. The calendar opens on 4 Alturiak 1490 DR.

Keep ordinary places where people work, shop, learn, or visit neighbours
alongside the main story. Explicitly marked Belgian-life simulations,
historical exhibits and fictional book worlds enter through their curated
institutional gateways. Their portals and return links belong to that
educational institution.

## Find the owner of the change

| To change… | Start here |
| --- | --- |
| A room, district, resident, local exit or on-foot corridor | [Regional sources](../resources/data/regions/) and [room settings](../resources/data/room_settings.json). Resident appearance uses `npc_description`. Walking and ticketed scene rooms live in district files under `regions/onderweg/`. |
| A moving person | [NPC route definitions](../resources/data/npcs/) and [roaming NPC rules](../src/taalreiziger/engine/roaming_npcs.py). Store a recurring route once, with a description, dialogue, and dwell times for its stops. |
| A local, regional or world map | [Local maps](../src/taalreiziger/engine/local_maps.py) and [world maps](../src/taalreiziger/engine/world_maps.py) read the live room graph. [Interactive fixtures](../resources/data/fixtures/interactive.json) place labels for local signs. Draw representative landmarks and connecting routes. |
| A fare, transport stop or journey | [Transport definitions](../resources/data/transport/) own ordinary caravan, coastal and hired-horse services and transit-scene selection. [Geography](../src/taalreiziger/engine/geography.py), the [route planner](../src/taalreiziger/engine/journey_planner.py), [foundation](../src/taalreiziger/engine/foundation.py) and [transit](../src/taalreiziger/engine/transit.py) apply those rules. The [Rauvin ferry](../src/taalreiziger/quests/river_ferry.py) has its own local implementation. |
| An item, door, shop or loan | Define reusable properties in [items](../resources/data/items/) or [fixtures](../resources/data/fixtures/). Reference them from rooms or [placements](../resources/data/placements/) for doors, shop stock, quest awards, magic awards, and loans. [Object catalogs](../src/taalreiziger/records/objects.py) load definitions. |
| Inventory, prices, locks or clothing | [Foundation](../src/taalreiziger/engine/foundation.py) owns much of commerce and container transfer. [Capacity](../src/taalreiziger/engine/capacity.py) counts loose inventory, [carried items](../src/taalreiziger/engine/carried_items.py) lists and examines it, [doors](../src/taalreiziger/engine/doors.py) separates unlocking from opening, and [appearance](../src/taalreiziger/engine/appearance.py) handles clothing and self-description. |
| Jobs, a guild or character progression | Use [professions](../src/taalreiziger/engine/professions.py), [careers](../src/taalreiziger/engine/careers.py), [guild rules](../src/taalreiziger/engine/guilds.py), [guild definitions](../resources/data/guilds.json) and [guild work](../src/taalreiziger/quests/guild_work.py). Character progression and earned benefits also use [advancement](../src/taalreiziger/engine/advancement.py) and [reward perks](../src/taalreiziger/engine/reward_perks.py). XP measures game progress. |
| Dutch quest text, accepted answers and feedback | Use the same-stem JSON file in [resources/content](../resources/content/) for quests, story, language, and engine modules. Shared terminal text uses [terminal.json](../resources/content/terminal.json). Preserve template field names, punctuation, and answer order when moving content. |
| Prices, fares, wages and rewards | Set amounts in [economy.json](../resources/data/economy.json) with a stable ID and usage metadata. Item, transport, loan, and case records resolve their economy references when loaded. World sources still own locations, endpoints, and route durations. |
| A quest, its evidence or how it begins | [Quest modules](../src/taalreiziger/quests/) own their content and effects. [Linked quests](../src/taalreiziger/quests/linked_quest.py) provide the stage lifecycle, [quest system](../src/taalreiziger/quests/quest_system.py) owns acceptance and the journal, and [quest openings](../resources/data/quest_openings.json) supplies additional context when the existing brief and sources do not suffice. |
| A campaign chapter or public consequence | [Story modules](../src/taalreiziger/story/) own campaign choices, later dialogue and changes in the world. The [campaign journal](../src/taalreiziger/story/campaign_journal.py) resumes the main or private narrative thread. |
| The calendar, darkness or light | [Harptos](../src/taalreiziger/engine/harptos.py) defines the calendar and seasonal daylight. [World clock](../src/taalreiziger/engine/world_clock.py) handles elapsed game time and weather. [Lighting](../src/taalreiziger/engine/lighting.py) combines room conditions with the character's active light source. |
| Dutch exercises, commands, help or saves | [Language tools](../src/taalreiziger/language/) own practice and answer checks, with vocabulary and exercise data in [game data](../resources/data/). [Help topics](../resources/help/) pair Dutch with English. [The terminal](../src/taalreiziger/terminal.py) dispatches commands, displays rooms and prompts, and reads or writes save files. [The root launcher](../terminal.py) is the player entry point. [paths.py](../src/taalreiziger/paths.py) says where the code finds the data, content and help folders. |

The [museum quest](../resources/content/quests/museum_visit.json) shows the
content format and its economy reference. The Python module handles commands,
decisions, and state. World records and bilingual help retain their existing
locations. Run `python3 tools/validate_content.py` to check content keys,
template arguments, and economy references. Run
`python3 tools/economy_report.py` to see the registered amounts and their uses.

For a local content change, start with the record or quest that owns it.
Use the engine when the rule should apply to every occurrence. Keep one
definition for each reusable object or rule, with separate placements and
stable references. Current responsibilities overlap in places, particularly
in `foundation.py` and `src/taalreiziger/terminal.py`. Trace the existing command and
save path before moving shared code.

## Build a connected place

1. Read the district, its neighbouring rooms, its exits, and any quest
   or transport that uses them. Prefer a compass exit for adjacent rooms.
   Reserve named entrances for cases where the name describes how to enter.
   For a long journey, use successive walking rooms or a transport service.
2. Edit the region source under `resources/data/regions/`. Most files contain
   an area, its districts, and their rooms. A split region such as Onderweg
   has the area metadata in its top-level file and one district with its
   rooms in each child file. Add new IDs to the relevant membership lists
   and give each new room a classification in `room_settings.json`.
3. Place what the prose says is there. Give residents an examinable
   description, and use an item or fixture reference for each object players
   can interact with. Reused portable objects in multiple rooms need distinct
   placement IDs. A locked door needs reciprocal room exits and a defined
   key or an intentional route condition. Test the return journey as well.
4. Use public, reciprocal compass exits for roaming NPCs. Their location
   is derived from elapsed game time. The clock advances through elapsed-time actions such as walking or waiting. Put essential quest contacts and sellers where a
   player can reach them reliably.
5. Regenerate the compiled `resources/data/world_export.json` with
   `python3 tools/build_world.py`. The builder checks identifiers, district
   membership, exits, object references, transport definitions and NPC
   routes. Keep generated output in step with the source. Keep the archived
   browser and JavaScript generator under `legacy/`.

## Design how a quest is discovered and resolved

Lead with an in-world reason to act. A resident can mention a visitor who
needs help. A letter, disputed receipt, or missing item can give the player
a contradiction to investigate. Use the existing dialogue or first readable
source wherever it already provides a clear opening. Add a short authored
opening where the quest brief alone does not establish a believable situation.

For example, the missing-crate story starts with a letter from Triboar.
Examining it reveals the problem and gives the player a way to accept the
case. The case itself still requires comparing records and applying what
the player read. A preview of the letter does not record quest evidence.
Keep `quest aanbod` as an explicit beginner aid and `quest lijst` for
accepted assignments. Leave generic room exercises associated with their
ordinary play actions or the optional list.

Put sources, answer rules, retry feedback and consequences in the quest that
owns them. Keep one quest command family. Record verified facts separately
from completion, participation, XP and optional writing self-checks. Use an
existing stage or quest when the local change supplies a better opening to
the same task. Add an independent quest when the Dutch decision or story
outcome genuinely differs. Use Q1–Q7 and the
[language references](LANGUAGE_REFERENCES.md) to review every new or
substantially changed quest.

## Protect state and verify the whole journey

A character save stores identifiers for its room, inventory and accepted
quests. Keep those IDs and persisted outcome codes when changing wording.
If an ID or state shape must change, document the affected saves and test
load, replay and retry behaviour for the supported save format. The internal
save schema has its own version. The long release identifier is build
metadata, separate from the short title shown to players.

Run these from the project directory:

```bash
python3 tools/build_world.py --check
python3 tools/run_tests.py
python3 terminal.py
```

Before a release, also run the project's quality audit (kept in the private repository; not part of the public copy).

Replay the changed feature from its normal entry point. Walk there and
back, find the clue with beginner hints off, accept by the displayed title,
try a wrong answer, finish the quest, and reload. For a service, check the
relevant price, clock change, blocked route or item transfer. Inspect
the current audit report (written by the quality audit) for world counts and
test results, and update the release report when shipping changes. Automated checks document playable behaviour. Report
editorial review, CEFR calibration and learner transfer separately.
