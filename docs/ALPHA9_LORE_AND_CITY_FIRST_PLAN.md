# Faerûn lore audit and city-first expansion policy (binding, Alpha9)

**Effective release:** 10.0-alpha9 (27 Nov 2026). **Read with:** root `LANGUAGE_LEARNING_CHARTER.md`, `docs/QUALITY_ASSURANCE.md`, `geography_registry.json` and `docs/GEOGRAPHY_SOURCES.md`. This policy supersedes any target that allocates identical large room counts to small peripheral settlements.

## Lore-based correction to earlier room planning

The **Forgotten Realms Wiki** (`https://forgottenrealms.fandom.com/`) is a useful secondary reference for broad geography and regional categories. Its articles often combine information from multiple game editions/eras; **do not treat all eras as simultaneously canonical**. The game currently uses an unspecified era, avoids copying wiki descriptions or official map images, and treats market names, room layouts, NPCs, fares and time values as original game design.

| Place | Lore-grounded identity | Action and priority | Wiki evidence |
|---|---|---|---|
| Waterdeep | Major metropolis of the North/Sword Coast, with distinct wards | **P0:** prioritize Dock/Trades/Castle/North/Sea/Southern ward-adjacent educational districts; existing House of Language remains an explicitly original educational institution | [Waterdeep](https://forgottenrealms.fandom.com/wiki/Waterdeep) |
| Neverwinter | Major city of the northern Sword Coast | **P0:** substantially expand civic and trade life | [Neverwinter](https://forgottenrealms.fandom.com/wiki/Neverwinter) |
| Baldur's Gate | Major Western Heartlands port on the Chionthar with an Upper City, Lower City and busy Gray Harbor | **P0:** 16 new urban/water-front rooms in Alpha9; future comprehensive districts | [Baldur's Gate](https://forgottenrealms.fandom.com/wiki/Baldur%27s_Gate) |
| Silverymoon | Major North/Silver Marches city split by River Rauvin into Northbank/Southbank, joined by Moonbridge | **P0:** 16 new original locations; knowledge/civic learning; ensure bridge references do not assert a specific edition's condition | [Silverymoon](https://forgottenrealms.fandom.com/wiki/Silverymoon) |
| Citadel Adbar | Dwarven fortress-city of the Silver Marches | **P1:** 12 mountain/fortress areas and staged eastern road connection, not a port | [Citadel Adbar](https://forgottenrealms.fandom.com/wiki/Citadel_Adbar) |
| Mirabar | Northern city and mining/trade centre near the Spine of the World and River Mirar | **P1:** retain 26 rooms, later deepen engineering/exploration and mountain safety instead of filler | [Mirabar](https://forgottenrealms.fandom.com/wiki/Mirabar) |
| Triboar | Trading town in **the North**; crossroads of Long Road and Evermoor Way | **P2:** retain 26 existing rooms and practical route-interpretation stories; not equal priority with Waterdeep | [Triboar](https://forgottenrealms.fandom.com/wiki/Triboar) |
| Yartar | Trading city near the Surbrin/Dessarin waterways on Evermoor Way | **P2:** retain 26 rooms, develop real river commerce only when implemented | [Yartar](https://forgottenrealms.fandom.com/wiki/Yartar) |
| Longsaddle | Small **hamlet** on Long Road; known in lore for the Harpell family | **P3:** no further large grid expansions until core cities meet targets | [Longsaddle](https://forgottenrealms.fandom.com/wiki/Longsaddle) |
| Everlund | Important city and journey waypoint on Evermoor Way toward Silverymoon | **P2:** 3-room functional waypoint slice, explicitly incomplete | [Evermoor Way](https://forgottenrealms.fandom.com/wiki/Evermoor_Way) |

## Corridor integrity

- **Southern trunk**: Waterdeep → Daggerford → Baldur's Gate via Trade/Coast Way. The Daggerford–Baldur's Gate route is a **long staged caravan service**, not a fictional short direct road; the game abstracts intermediate waystops.
- **Inland trunk**: Waterdeep → Amphail → Triboar → Longsaddle → Mirabar on the Long Road. A 26-room hamlet was built in the earlier pass; **do not infer similar counts for future villages**.
- **Eastern branch**: Triboar → Yartar → Everlund → Silverymoon on the Evermoor Way; the Everlund waypoint and Silverymoon regional city are now playable.
- **Mountains**: Silverymoon → Citadel Adbar uses an **abstracted multistage regional route** via the Fork/Adbar road corridors, not a direct footpath or an assertion of canonical timetable.
- **Coastal trunk**: Daggerford ↔ Waterdeep ↔ Leilon ↔ Neverwinter ↔ Luskan; the older Waterdeep–Neverwinter express journey remains a stated gameplay abstraction.
- Every operating road is defined in exactly one live source: `foundation.ROAD_LINKS`, and `atlas` must read from it. All new exits within settlements are reciprocal cardinal links, with named local links where necessary; **no day-long cross-country walking teleports**.
- All places in `geography_registry.json` have `name`, `type`, `parent_region`, `priority`, and a wiki reference. This is the source for the **regional identity audit**; it does not replace a future edition-locked coordinate model.

## Expansion allocation after Alpha9: quality-weighted, city-first

**Reject the old practice of uniformly allocating 26–50 rooms per small town.** For the next substantial work, plan in coherent reviewed *district packages*, in descending priority:

1. **Waterdeep**: Dock Ward, Trades Ward, Castle Ward and relevant practical institutions; several short quests at A1–C1, including realistic commerce/administration.
2. **Baldur's Gate**: Upper/Lower/Outer City, port, guilds, class and employment issues; invoices, contracts, civic mediation.
3. **Neverwinter**: trade, reconstruction, community life, schooling and health contexts framed appropriately.
4. **Silverymoon**: Northbank/Southbank, archives, learning centres and public information.
5. **Citadel Adbar, Luskan, Mirabar**: distinctive mountain/maritime settings after quality checks.
6. **Regional connectors and wild terrain**: only when a useful travel, landscape or quest purpose requires them.

The *960 new rooms* number remains a **long-term ceiling-like planning ambition**, not a quota for release approval. Add a district only when it contributes a believable geographic function, distinctive original room content and explicit transferable Dutch activities. No irrelevant scenery padding. If output quality is weak, reduce the room count rather than weakening the language charter.

## Mandatory quality evidence per city expansion

- Lore: classify city/town/hamlet, historical region, verified water/road relations with wiki citations and edition caveat; avoid invented canonical street maps.
- Connectivity: every room reachable through real walking + priced travel; no transport stop without local paying work and market to avoid money softlocks.
- Text: original natural Dutch at stated approximate CEFR, distinct scene, named inspectable object, honest setting colour, truthful NPC examination; independent editorial review **PENDING** until actually done.
- Quests: 7/7 documented Q1–Q7 educational gates **with working negative tests**, source comprehension and real-world skill transfer; no NPC conversation or money reward accepted as language assessment by itself.
- Reports: the project's quality audit (kept in the private repository; not part of the public copy) gives JSON and Markdown; tests must cover multiword place names (e.g. **Baldur's Gate**, **Citadel Adbar**), difficult spelling, and every new travel edge.

## Current implementation, counts and unresolved issues

Alpha9 added **67 actual rooms** since Alpha8: Baldur's Gate 16, Silverymoon 16, Citadel Adbar 12, Everlund 3, Waterdeep 10, Neverwinter 10. Alpha8 already added **104** in Triboar, Yartar, Longsaddle, Mirabar. Therefore **171 new rooms since Alpha7** (2,247 → **2,418**); **242 rooms since the 2,176-room legacy baseline**. **48 regions / 158 subregions**, 14 operating caravan stops, and 12 structured evidence cases. All 2,176 legacy rooms are reachable; **zero individually recertified**. The 64-room original wilderness still has no defensible canonical Faerûn placement.

**Not certified:** independently reviewed Dutch prose, true CEFR, unseen transfer, worldmap coordinates, era-specific lore, spoken/listening competence, linguistic mastery. The two new civic quests are source-based and structurally tested but still use the earlier structured-interview engine; genuinely branching, freely phrased witness dialogue remains planned.
