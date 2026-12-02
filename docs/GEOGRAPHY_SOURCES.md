# Geographic sources and confidence (V10.0 alpha3)

## Scope and IP

Primary future cartographic reference: an edition-specific **official Faerûn map**, such as the D&D Beyond Map of Faerûn (`https://www.dndbeyond.com/resources/1782-map-of-faerun`). The current small pilot adopts only the widely known city-level relation that Waterdeep and Neverwinter are settlements on the Sword Coast. Exact roads, travel times, coordinates, distances and era-sensitive details are **not verified or claimed canonical** here. The pilot caravan takes 48 hours in game as a balancing approximation. Written Dutch room descriptions are original, and the game does not reproduce map artwork or source text. Third-party IP and licensing were reviewed before public distribution (2026-12-01): the project owner accepted the remaining risk for this small fan project, links to unofficial full copies of commercial books were replaced by plain citations or official pages, and the README carries the Wizards of the Coast fan-content notice.

## Current physical sites

| Settlement | Status | Confidence | Notes |
|---|---|---|---|
| Waterdeep | Pilot city, market, caravan, knowledge quarter | Broad setting association, not precise cartography | Institution blocks are designed additions for the educational game; not asserted canonical sites. |
| Neverwinter | Pilot market, caravan, workpost | Broad setting association, not precise cartography | Caravan route has game-designed price and duration. |
| Old village + 64-room wilderness | Legacy physical micro-world | **Not placed in canonical Faerûn** | Connection from old village to Waterdeep is a declared educational transition, not a geographically justified road. |

## Before new physical areas are claimed map-accurate

Record the map **edition, campaign era, source citation, location name, coordinates/scale, roads/passages/waterways, route distance, estimated duration, and confidence flag**. Map-based assertions with unknown evidence should be marked `inferred`, not `canonical`. This document intentionally makes no unsupported claims about precise placement of Citadel Adbar, Mirabar, Silverymoon, inland waterways or shortcut routes.

## Alpha5 addition — published road topology (27 November 2026)

These are **adjacency claims**, not precise coordinates or mileage. The Dutch prose is original; route costs and travel times are deliberately invented gameplay estimates. No edition-locked georeferenced map has been imported.

| Connection | Road relationship | Provenance | Classification |
|---|---|---|---|
| Daggerford ↔ Waterdeep | Trade Way, Daggerford south of Waterdeep | [Daggerford geography](https://forgottenrealms.fandom.com/wiki/Daggerford); [Waterdeep](https://forgottenrealms.fandom.com/wiki/Waterdeep) | Documented general road connection; uninterrupted in-game service is a simplification |
| Waterdeep ↔ Neverwinter | High Road / coastal north-south trade | [Neverwinter](https://forgottenrealms.fandom.com/wiki/Neverwinter); [Waterdeep](https://forgottenrealms.fandom.com/wiki/Waterdeep) | Documented general road relationship; no precise itinerary claimed |
| Neverwinter ↔ Luskan | High Road toward Luskan | [Neverwinter](https://forgottenrealms.fandom.com/wiki/Neverwinter); [Luskan](https://forgottenrealms.fandom.com/wiki/Luskan) | Documented general road relationship; no precise stops claimed |

The service timings (Daggerford 42h, Neverwinter 48h, Luskan 36h on their respective links) and prices (35, 40, 30 copper respectively) are balancing numbers only. Do **not** cite these as Forgotten Realms canonical travel times. Intermediate locations are omitted, not asserted to be absent. Future expansion should define dated campaign-era cartography before claims about precise distance or alternative inland roads.

## Alpha 7: Leilon and Amphail, and links to the transport graph (2026-11-27)

**General geographic relations sourced; invented settlement interiors and schedules are original gameplay, not canon.** We have not imported a copyrighted official map, fixed edition-era coordinates or published road mileage. Never present invented precise routes as official Forgotten Realms canon.

| Settlement/edge | Supported broad relationship | Public reference | Implementation caveat |
|---|---|---|---|
| **Leilon** | Small settlement/rest stop on the **High Road** between **Waterdeep and Neverwinter**. | [Leilon — Forgotten Realms Wiki](https://forgottenrealms.fandom.com/wiki/Leilon); [High Road](https://forgottenrealms.fandom.com/wiki/High_Road) | Six-room or longer realistic itinerary not documented here; the 13 game rooms and local names/descriptions are invented. |
| **Waterdeep ↔ Leilon ↔ Neverwinter** | Ordinary road topology matches Leilon's position between the larger cities. | Above sources; [High Road](https://forgottenrealms.fandom.com/wiki/High_Road) | Direct Waterdeep–Neverwinter caravan remains an express service passing over intervening geography without a playable intermediate stop. 30h, 32h, 25 copper per segment are gameplay estimates. |
| **Amphail** | Village on the **Long Road** north of **Waterdeep** in the direction of Red Larch and Mirabar. | [Amphail village](https://forgottenrealms.fandom.com/wiki/Amphail_%28village%29); [Long Road](https://forgottenrealms.fandom.com/wiki/Long_Road) | Amphail's town layout and 14 room descriptions are invented. The Waterdeep–Amphail 60-hour service / 32 copper fare is an approximation, not an official timetable or mileage. |

Source **confidence**: high for settlement association and broad road direction, limited for in-game adjacency granularity and absent for exact geographic distances. The fictional storm, bridge closure, horse contracts, named NPCs, and price lists are original educational examples, not Faerûn canon. The main game continues to be a privately authored fan-style learning project; distribution/IP permission would need an independent review.

## Alpha 8: inland Long Road and Evermoor Way — four added settlements (2026-11-27)

**Cartographic level:** Road *adjacency* and town association, not a georeferenced edition-locked canonical map. The following connections are supported by the named sources; individually written Dutch interiors and the 26-room town grids are **fictional educational elaborations**. No site-by-site canonical claim is made. Never represent the route price and hours as official miles or timetable.

| Added connection | Basis and scope | Sources | In-game estimate |
|---|---|---|---|
| **Amphail ↔ Triboar** | The Long Road runs inland from Waterdeep via the Amphail direction toward Triboar. A direct game caravan simplifies intermediate stops and road bends. | [Long Road](https://forgottenrealms.fandom.com/wiki/Long_Road); [Triboar](https://forgottenrealms.fandom.com/wiki/Triboar) | 90 hours, 46 copper |
| **Triboar ↔ Longsaddle** | Triboar lies at the junction of the Long Road and Evermoor Way; Longsaddle is farther north on the Long Road. | [Long Road](https://forgottenrealms.fandom.com/wiki/Long_Road); [Triboar](https://forgottenrealms.fandom.com/wiki/Triboar) | 74 hours, 39 copper |
| **Longsaddle ↔ Mirabar** | The Long Road connects the southern inland junction with Mirabar through the Longsaddle corridor. | [Long Road](https://forgottenrealms.fandom.com/wiki/Long_Road); [Map of Faerûn (official)](https://www.dndbeyond.com/resources/1782-map-of-faerun) | 98 hours, 55 copper |
| **Triboar ↔ Yartar** | Evermoor Way runs east from Triboar toward Yartar, then farther inland. | [Evermoor Way](https://forgottenrealms.fandom.com/wiki/Evermoor_Way); [Yartar](https://forgottenrealms.fandom.com/wiki/Yartar); [Triboar](https://forgottenrealms.fandom.com/wiki/Triboar) | 38 hours, 29 copper |

**Map-confidence rule:** these are general Forgotten Realms relationships. We have not specified one canon edition/era; gameplay reproduces no official map image and does not claim precise settlement layouts or travel times. The route signs, markets, municipal offices, individual characters, four cases and dialogues are wholly original learning-world constructions. Yartar river scenes are treated as **local walkable docks**, not a working boat transport system. The original legacy wilderness is still **geographically unplaced**.


## Alpha9 — Forgotten Realms Wiki lore-verified regional identity and major-city corridors

**Source caveat:** The Forgotten Realms Wiki synthesizes multiple editions/eras. The game has NOT locked a canonical year, official map scale, or all ward boundaries. Sources below justify **broad regional placement and travel-corridor relationships only**. Original scenes, names of minor rooms, encounters, salaries and prices are invented and not quotations from the wiki.

| Playable place / route | Broad source-supported claim | Evidence and limitations |
|---|---|---|
| Triboar | Trading crossroads in **the North**; Long Road meets Evermoor Way | [Triboar](https://forgottenrealms.fandom.com/wiki/Triboar), [Savage Frontier](https://forgottenrealms.fandom.com/wiki/Savage_Frontier) |
| Longsaddle | Hamlet on the Long Road, not a major city | [Longsaddle](https://forgottenrealms.fandom.com/wiki/Longsaddle) |
| Mirabar | Mining city near the Spine of the World and River Mirar | [Mirabar](https://forgottenrealms.fandom.com/wiki/Mirabar) |
| Yartar → Everlund → Silverymoon | Evermoor Way carries traffic toward the northern interior; Silverymoon on Rauvin with Northbank, Southbank, Moonbridge | [Evermoor Way](https://forgottenrealms.fandom.com/wiki/Evermoor_Way), [Silverymoon](https://forgottenrealms.fandom.com/wiki/Silverymoon), [Moonbridge](https://forgottenrealms.fandom.com/wiki/Moonbridge). Exact game fare/hours not sourced. |
| Daggerford → Baldur's Gate | Daggerford on Trade Way between Waterdeep and Baldur's Gate. Baldur's Gate is a Western Heartlands port on the Chionthar, Upper/Lower City distinct | [Daggerford](https://forgottenrealms.fandom.com/wiki/Daggerford), [Baldur's Gate](https://forgottenrealms.fandom.com/wiki/Baldur%27s_Gate), [Coast Way](https://forgottenrealms.fandom.com/wiki/Coast_Way). Express journey abstracts intermediate halts. |
| Silverymoon → Citadel Adbar | Both in northern Silver Marches; Adbar Road exists and reaches the Fork Road | [Citadel Adbar](https://forgottenrealms.fandom.com/wiki/Citadel_Adbar), [Adbar Road](https://forgottenrealms.fandom.com/wiki/Adbar_Road). This is a *staged regional itinerary*, **not** a claim of a single direct canonical road. |
| Waterdeep | Dock Ward and other wards have canonical identity; newly added Dock area rooms are fictional interiors | [Waterdeep](https://forgottenrealms.fandom.com/wiki/Waterdeep), [Dock Ward](https://forgottenrealms.fandom.com/wiki/Waterdeep/Dock_Ward) |

**Machine-readable identity reference**: `geography_registry.json`. **Priority directive**: `docs/ALPHA9_LORE_AND_CITY_FIRST_PLAN.md`.

## Revised west/northwest checkpoint

The physical boundary is western and northwestern Faerûn: the Sword Coast
and Sword Coast North, the western part of the Western Heartlands around
Baldur’s Gate, the North and Dessarin Valley, and the Silver Marches. The
city priority order is in the
[city-first plan](ALPHA9_LORE_AND_CITY_FIRST_PLAN.md). The coastal slice’s
sources were accessed on 27 November 2026. They support coastal placement and
harbor relationships; the itinerary, fare, duration and local service rooms
are original design.

## West31 intercity scenes

The new waystops and onboard rooms occupy the existing
services. The [5e-era regional map](https://www.dndbeyond.com/resources/1782-map-of-faerun)
and the road references above give broad context. The High Road coastal
links, the Trade Way towards Daggerford, the Long Road inland, the
Evermoor Way and the Adbar–Fork Road relationship are broad geography.
The playable stops and their exact placement are inventions. Their
depictions introduce no new settlement, named canonical crossing or
transport connection.

## West32 public foot routes

West32 adds timed room-to-room walking over 13 existing land corridors.
The High Road legs through Leilon follow the north–south relationships in
the road sources above. The direct service abstracts the same coast-road
journey. The Long Road and Evermoor links use the documented broad
relationships. The southern journey to Baldur’s Gate and the mountain
journey to Adbar remain staged itineraries. The fictional footpaths, local
waypoints, scenery and in-game clock weights are game-designed.

## West60 in Citadel Adbar

The *Sword Coast Adventurer’s Guide*, chapter 2, identifies Drorn Waranvil
as a retired member of Adbar's Iron Guard and Felbarr's guard. His
previously placed NPC remains at the control desk. His new written
advice at Fenn’s workpost and the underground incident are original.
The quest’s sources are six existing public rooms; the measurement gallery
(*peilgalerij*) appears only in the story and the public notice, outside the
playable rooms.

## West61 in Baldur’s Gate

The *Baldur’s Gate Gazetteer* gives Gray Harbor an official customs
authority and places the Guild’s activities in the city. The same
gazetteer identifies Allandra Grey with the Water Queen’s House and
Nine-Fingers Keene with the Guild. The new dispute and the named
characters’ lines are game inventions. Players use the existing harbor
archive, temple pier and municipal complaints office.

## West62 — Silver Road, Sundabar and Citadel Felbarr

The [Silver Road article](https://forgottenrealms.fandom.com/wiki/The_Silver_Road)
places Auvandell where the road leaves the pass for Sundabar.
[Citadel Felbarr](https://forgottenrealms.fandom.com/wiki/Citadel_Felbarr)
places the fortress by the Redrun and Sundabar to its southeast along
a trade route. The late-fifteenth-century sources for Sundabar’s damaged
surface and occupied dwarven undercity are the *Sword Coast Adventurer’s
Guide* and *Storm King’s Thunder*. The royal couple appear in the latter.
The guest exchange, carriage stages, clock durations and toll-free paths
are game adaptations.

## West63 in the Dock Ward

The Dock Ward includes Waterdeep’s real City Watch jurisdiction and
maritime guilds. *Waterdeep: Dragon Heist* identifies Staget and Jalester.
The city’s influence and their roles inform the new episode. All
correspondence, disputed permits and procedural remedies are original.

## West64 in Neverwinter

The *Sword Coast Adventurer’s Guide* describes Dagult Neverember’s
rebuilding after his tenure as Open Lord of Waterdeep. This new
case uses the existing ward and housing offices to explore an original
reopening announcement. The local policy is fictional.

## West65 between Silverymoon and Sundabar

The *Sword Coast Adventurer’s Guide* describes the former alliance’s
breakup and Taern Hornblade’s continuing representation of Silverymoon.
The new original correspondence uses the established Silver Road and
receiving offices.

## West66 in Luskan

The sources identify the High Captains, their Ships and the
division between fishing and dock administration. The original
case uses Baram and Kurth via new documents in existing Luskan
rooms.
