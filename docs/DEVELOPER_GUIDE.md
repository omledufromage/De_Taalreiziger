# Developer guide

File-level recipes for changing the world. Read the [world-building and modules guide](WORLD_BUILDING_AND_MODULES.md) first: it says which module or data file owns each kind of change, how to build a connected place, how a quest is discovered, and how to protect saves. This guide adds the details that guide does not cover. Where quests start is in the [quest index](QUEST_INDEX.md).

## Objects

Portable objects are defined in `game/data/items/`, fixed objects in `game/data/fixtures/`. Each JSON file maps stable IDs to definitions. A definition on its own places nothing: no room pickup, shop listing, quest reward or entrance appears until something references it.

- In a room record, `"item": "object_id"` is the room's primary object. `"items": ["object_id"]` adds portable pickups, `"fixtures": ["fixture_id"]` adds fixed objects. Fixed objects go in `fixtures`, never in `items` (the builder refuses it).
- To place one definition in two rooms, give each placement its own ID: `{"ref": "notebook", "id": "market_notebook"}`. A placement ID may not be the ID of another definition, and may not be used twice.
- Placements outside rooms are in `game/data/placements/`: `doors.json` (a fixture linking two rooms with reciprocal exits; one placement ID per door, plus a key ID for a lock), `shops.json` (stock and searchable finds), `quest_items.json` (items granted when a linked quest stage is completed), `magic_awards.json` and `loans.json`.
- The catalog gives an object its identity and reusable properties. Quest documents and dialogue stay with the quest that uses them; actions such as wearing an enchanted ring or returning a loan keep their own rules in the engine.

## Regions

1. Edit the region file, for example `game/data/regions/waterdeep.json`. Most files hold a whole area with its districts and rooms. Onderweg (the roads between towns) is split by district under `game/data/regions/onderweg/`: walking corridors in `walk_*.json` (the High Road on foot is in `highroad_walk.json`), ticketed transit scenes in `transit_*.json`. The area record stays in `onderweg.json`; the exits out of a town stay in that town's file.
2. A new room: list its ID in the `rooms` arrays of its area and district, and classify it in `game/data/room_settings.json`. Shared language data and the stable export order are in `game/data/world_shared.json`. Add new records after the existing ones.
3. Run `python3 tools/build_world.py`. It checks room, district and area IDs, membership, exits, object references and placements, prices, doors, transport and NPC routes, then rewrites `game/data/world_export.json`. Errors name the source file and record. If validation fails, the last playable export stays in place. `python3 tools/build_world.py --check` validates without writing.
4. Run `python3 quality/audit.py` for the wider checks (travel, quests, saves) and read `quality/reports/latest.md`.

## Transport

Caravans, hired horses, coastal boats and the optional transit scenes each have a file in `game/data/transport/` (`caravans.json`, `horses.json`, `coastal_services.json`, `transit_scenes.json`). An ordinary route is defined once, for both directions. Fares and rewards are amounts in `game/data/economy.json` (see `docs/design/ECONOMY.md`). After a change, run `python3 tools/build_world.py --check`, which validates stops, fares, journey times and the links between services and transit scenes. Run the full audit as well when a quest depends on the service.

## Maps

- Local compass diagrams (`kaart`) are drawn from the room records in `game/data/regions/`.
- The regional sheets (`atlas kust`, `atlas binnenland`, `atlas zilvermarsen`) take their drawing positions from `game/engine/world_maps.py`. Their connections are not drawn by hand: the game reads them from the walking and transport graphs.
- The village signpost's named landmarks are in `game/data/fixtures/interactive.json`.

## Help pages

Each help topic is a JSON file in `game/help/commands/`; character-creation guides (races, specialisations) use the same format in `game/help/creation/`. The index of categories is `game/help/commands/_index.json`.

- `title`, `intro` and `notes` hold Dutch–English pairs.
- Each row under `entries` is the playable command, then the Dutch and the English description.
- `related` lists commands shown under *Zie ook*.
- The terminal shows Dutch and English side by side from 88 columns wide, stacked below that.

## Saves and quest stages

The rules are in [Protect state and verify the whole journey](WORLD_BUILDING_AND_MODULES.md#protect-state-and-verify-the-whole-journey). In practice:

- Names, descriptions and ordinary dialogue can change freely; IDs cannot. A save whose room was deleted does not load.
- Changing an existing quest's ID, stages, items or routes can break the progress of a character in the middle of it. Test such a change with a character partway through the quest, not only with a new one.
- 53 older stages identify the player's choice by position (`main` / `alternative`): never reorder their alternatives. New stages declare `choice_codes`.
- Never test on the real saves in `saves/`. `python3 tools/play.py` copies the game to `scratch/` and plays there.

## Terminal display

What the styling means, for anyone writing text that the terminal prints (the styles are in `game/terminal_colors.py`):

- Spoken lines are in italics; the speaker's name, exit labels and new-quest markers are bold. Written notices and descriptions stay in plain text, so the player can tell speech from writing. The future marking of informal Flemish speech must fit this styling.
- Room headings, de/het noun marking (`lidwoorden aan` / `lidwoorden uit`) and named entrances keep their own colours.
- When output is redirected, or the `NO_COLOR` environment variable is set, the same text appears without any styling. Text must therefore never rely on colour or italics alone to carry meaning.
- The short commands in parentheses next to items, signs, doors and people are the beginner hints: `newbie off` hides them, `newbie on` shows them again. They start on for every character and switch off for good at the *vakkracht* rank (8 XP in one profession). `help newbie` explains this to the player.
