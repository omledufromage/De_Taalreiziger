# Developer guide

File-level recipes for changing the world. Read the [world-building and modules guide](WORLD_BUILDING_AND_MODULES.md) first: it says which module or data file owns each kind of change, how to build a connected place, how a quest is discovered, and how to protect saves. This guide adds the details that guide does not cover. Where quests start is in the [quest index](QUEST_INDEX.md).

## Objects

Portable objects are defined in `resources/data/items/`, fixed objects in `resources/data/fixtures/`. Each JSON file maps stable IDs to definitions. A definition on its own places nothing: no room pickup, shop listing, quest reward or entrance appears until something references it.

- In a room record, `"item": "object_id"` is the room's primary object. `"items": ["object_id"]` adds portable pickups, `"fixtures": ["fixture_id"]` adds fixed objects. Fixed objects go in `fixtures`, never in `items` (the builder refuses it).
- To place one definition in two rooms, give each placement its own ID: `{"ref": "notebook", "id": "market_notebook"}`. A placement ID may not be the ID of another definition, and may not be used twice.
- Placements outside rooms are in `resources/data/placements/`: `doors.json` (a fixture linking two rooms with reciprocal exits; one placement ID per door, plus a key ID for a lock), `shops.json` (stock and searchable finds), `quest_items.json` (items granted when a linked quest stage is completed), `magic_awards.json` and `loans.json`.
- The catalog gives an object its identity and reusable properties. Quest documents and dialogue stay with the quest that uses them; actions such as wearing an enchanted ring or returning a loan keep their own rules in the engine.

## Regions

1. Edit the region file, for example `resources/data/regions/waterdeep.json`. Most files hold a whole area with its districts and rooms. Onderweg (the roads between towns) is split by district under `resources/data/regions/onderweg/`: walking corridors in `walk_*.json` (the High Road on foot is in `highroad_walk.json`), ticketed transit scenes in `transit_*.json`. The area record stays in `onderweg.json`; the exits out of a town stay in that town's file.
2. A new room: list its ID in the `rooms` arrays of its area and district, and classify it in `resources/data/room_settings.json`. Shared language data and the stable export order are in `resources/data/world_shared.json`. Add new records after the existing ones.
3. Run `python3 tools/build_world.py`. It checks room, district and area IDs, membership, exits, object references and placements, prices, doors, transport and NPC routes, then rewrites `resources/data/world_export.json`. Errors name the source file and record. If validation fails, the last playable export stays in place. `python3 tools/build_world.py --check` validates without writing.
4. Run the fast tests (`python3 tools/run_tests.py`). Before a release, also run the project's quality audit (kept in the private repository; not part of the public copy) for the wider checks (travel, quests, saves) and read its report.

## Transport

Caravans, hired horses, coastal boats and the optional transit scenes each have a file in `resources/data/transport/` (`caravans.json`, `horses.json`, `coastal_services.json`, `transit_scenes.json`). An ordinary route is defined once, for both directions. Fares and rewards are amounts in `resources/data/economy.json` (see `docs/design/ECONOMY.md`). After a change, run `python3 tools/build_world.py --check`, which validates stops, fares, journey times and the links between services and transit scenes. Run the full audit as well when a quest depends on the service.

## Maps

- Local compass diagrams (`kaart`) are drawn from the room records in `resources/data/regions/`.
- The regional sheets (`atlas kust`, `atlas binnenland`, `atlas zilvermarsen`) take their drawing positions from `src/taalreiziger/engine/world_maps.py`. Their connections are not drawn by hand: the game reads them from the walking and transport graphs.
- The village signpost's named landmarks are in `resources/data/fixtures/interactive.json`.

## Help pages

Each help topic is a JSON file in `resources/help/commands/`; character-creation guides (races, specialisations) use the same format in `resources/help/creation/`. The index of categories is `resources/help/commands/_index.json`.

- `title`, `intro` and `notes` hold Dutch–English pairs.
- Each row under `entries` is the playable command, then the Dutch and the English description.
- `related` lists commands shown under *Zie ook*.
- The terminal shows Dutch and English side by side from 88 columns wide, stacked below that.

## Content keys the code waits for

A module's Dutch is in its content file (`resources/content/<kind>/<module>.json`), read through `CONTENT = load_content(__name__)` (the loader is `src/taalreiziger/content_loader.py`; `src/taalreiziger/paths.py` says where the `resources/` folders are) with a literal key: `CONTENT.text('key', field=value)`, `CONTENT.feedback(...)`, `CONTENT.answers(...)`. `python3 tools/validate_content.py` reads the code and asks that every key the code uses exists, that every key in the file is used, and that each text has exactly the template fields the code passes.

Sometimes the code is ready before the text: a new message, or an old message that should now show an amount. Two lists at the top of `tools/validate_content.py` let the code land first. They are usually empty; an entry is temporary and is removed as soon as the text exists.

- **A new key.** The code reads it with `optional_text(CONTENT, 'key', fallback, **fields)` from `src/taalreiziger/engine/pending_content.py`, and the key goes in `PENDING_KEYS` as `(module, 'texts', 'key')`. Until the key exists, `optional_text` returns the fallback, filled with the same fields: the text the game printed before, an existing `CONTENT.text(...)`, or `None` when the caller then prints nothing extra. The key must be a literal; `optional_text` is accepted only for a key in `PENDING_KEYS`, and a plain `CONTENT.text` of a key that does not exist yet is an error even when the key is listed (it would fail when the game runs).
- **A new field in an existing text.** The code already passes the field (`CONTENT.text('key', reward=amount)`) while the text still has the old literal; Python ignores a field the text does not use, so the old text prints unchanged. The key goes in `PENDING_FIELDS`. The text may use fewer fields than the code passes, never other ones.
- **When the text lands**, the validator fails with "now exist: remove from PENDING_KEYS" or "the text now uses every field the code passes: remove it from PENDING_FIELDS". The entry is then removed and the `optional_text` call replaced by a plain `CONTENT.text`. An entry for a key the code no longer uses is an error too ("stale entry"), so neither list can keep old entries.
- `tests/test_content_extraction.py` compares many content files with stored copies in `tests/fixtures/` (`content_snapshot.json`, `exported_content_hashes.json`). A change to one of those files, the landed text included, updates the stored copy in the same change.

## Saves and quest stages

The rules are in [Protect state and verify the whole journey](WORLD_BUILDING_AND_MODULES.md#protect-state-and-verify-the-whole-journey). In practice:

- Names, descriptions and ordinary dialogue can change freely; IDs cannot. A save whose room was deleted does not load.
- Changing an existing quest's ID, stages, items or routes can break the progress of a character in the middle of it. Test such a change with a character partway through the quest, not only with a new one.
- 53 older stages identify the player's choice by position (`main` / `alternative`): never reorder their alternatives. New stages declare `choice_codes`.
- Never test on the real saves in `saves/`. `python3 tools/play.py` copies the game to `scratch/` and plays there.

## Terminal display

What the styling means, for anyone writing text that the terminal prints (the styles are in `src/taalreiziger/terminal_colors.py`):

- Spoken lines are in italics; the speaker's name, exit labels and new-quest markers are bold. Written notices and descriptions stay in plain text, so the player can tell speech from writing. The future marking of informal Flemish speech must fit this styling.
- Room headings, de/het noun marking (`lidwoorden aan` / `lidwoorden uit`) and named entrances keep their own colours.
- When output is redirected, or the `NO_COLOR` environment variable is set, the same text appears without any styling. Text must therefore never rely on colour or italics alone to carry meaning.
- The short commands in parentheses next to items, signs, doors and people are the beginner hints: `newbie off` hides them, `newbie on` shows them again. They start on for every character and switch off for good at the *vakkracht* rank (8 XP in one profession). `help newbie` explains this to the player.

## Narrated echo

After a short command (`koop brood`, `neem folder`, `geef pakket aan Fien`, `draag sjaal`, `open deur`, `paard voer`) the game tells the player's own action in one natural Dutch sentence, optionally followed by one reaction from the person involved, then the status lines (*De prijs is 3 koperstukken.*). The echo is reading input: never graded, never evidence. The engine is `src/taalreiziger/engine/echo.py`; every Dutch word is in `resources/content/engine/echo.json` (generic texts) or in a module's content file (quest and task echoes). When a variant cannot be filled from known data, or the content is missing, nothing is printed and the command prints its old terse line: the echo never prints wrong or half-filled Dutch.

### Setting

`vertelling` shows the mode; `vertelling volledig|kort|uit` changes it (help page `resources/help/commands/vertelling.json`). It is saved as `magicSettings.echo`; a save without it gets `volledig`.

- `volledig` (default): echo, reaction, status lines.
- `kort`: echo and status lines, no reaction. A refused offer prints the plain refusal line instead of a reaction.
- `uit`: the old terse lines.
- Repeat guard: the third and later identical action in a row (same action, item and room, with no other command in between) shows the `kort` form.
- Answer echoes (the museum interview, `werk antwoord`, `opdracht antwoord`) are shown in every mode, `uit` included (`ANSWER_ECHO_ALWAYS = True` in `echo.py`); the reaction that goes with them only in `volledig`. See "Answer echoes".

### The action table

Every echoing action is a row of `ACTIONS` in `src/taalreiziger/engine/echo.py`; the engine and the validator read the same table, and `echo.act` returns False for an action that is not in it.

| Column | Meaning | Today |
|---|---|---|
| `minimum` | variants the generic list `echo.<action>` needs | 5: `neem`, `koop`, `in_rugzak`, `geef`, `eet`; 3: the rest |
| `person` | a person takes part: the generic list needs a safe variant that starts with `{Person}` | `geef`, `bied_aan` |
| `count` | the hook may pass a count: `{count}` and `{item_count}` are allowed | `koop` |
| `money` | the price line `status.<money>` and the money tail (see "Status lines") | `koop`, `voer`: `betaald`; `verkoop`: `ontvangen` |
| `need` | the hook passes `need_left`: a hunger or thirst line follows the echo | `eet`: `honger`; `drink`: `dorst` |
| `items` | item-only: no `echo.<action>`, only `item.<id>.<action>` for the listed ids | `vul`: `water`, `lampolie`; `voer`: `owned_horse` |
| `exclusive` | these items never fall back to a group or the generic list | `koop`, `verkoop`: `owned_horse` |

The actions: `neem`, `koop`, `verkoop`, `in_rugzak`, `uit_rugzak`, `geef`, `bied_aan`, `draag` (`draag`, `trek … aan` and the other put-on forms), `trek_uit` (`trek … uit`, `doe … uit` and the other take-off forms), `eet`, `drink`, `vul`, `open`, `ontgrendel`, `voer`.

- `vul` is item-only because the container differs (*je fles* for `water`, *je lantaarn* for `lampolie`): a generic text would be wrong for one of them. `echo.vul` is an error; each listed item's own list needs the minimum and a safe variant.
- An exclusive item (the horse) has no generic list to fall back to, so its own list needs at least 3 variants (`EXCLUSIVE_MINIMUM`) and a safe one. A missing own list of an item-only or exclusive item is a report: the old line prints.
- `voer` is in `SOMETIMES_FREE`: with a feed voucher nothing is paid and no `{price}` is passed, so its list needs a variant without `{price}`.

### `echo.json`

| Section | Content |
|---|---|
| `person_titles` | lower-case title words (`bewaker`, `koopvrouw` ...) used to read NPC names |
| `echo.<action>` | the generic variants of an action of the table (not for an item-only action) |
| `item.<item_id>.<action>` | optional item-specific variants, preferred over the group and `echo.<action>`; required for item-only and exclusive items |
| `item_group.<name>` | optional: `{"items": [item IDs], "<action>": [variants]}`, one block of variants shared by several items (see "Item groups") |
| `reaction.<event>.<manner>` | generic reaction pools; events `bedankt`, `verkoopt`, `koopt_in`, `weigert`, `begroet`; every event needs a pool for each of the four manners; `begroet` is known-only (`echo.KNOWN_ONLY_EVENTS`): only `reaction.begroet.<manner>.bekend` pools, all four manners, a plain pool is an error |
| `reaction.<event>.<manner>.bekend` | optional: the pool for a person the player knows (see "People") |
| `status.betaald`, `status.ontvangen` | the price line of the money column (must contain `{price}`) |
| `status.over`, `status.leeg` | optional: the money left (see "Status lines"); `over` must contain `{left}` |
| `status.honger`, `status.verzadigd`, `status.dorst`, `status.gelest` | the need lines after `eet` and `drink` (no fields, end with a period) |
| `messages.status`, `.set`, `.usage` | texts of the `vertelling` command (only field: `{mode}`) |

A variant is a string, or `{"text": "...", "tags": ["scheidbaar", "inversie"]}`. Tags name the grammar point the variant models (`scheidbaar`, `inversie`, `bijzin`, `voornaamwoord`, `meewerkend_voorwerp` ...); they are for review and are not printed.

### Template fields

| Field | Gives | Needs |
|---|---|---|
| `{item}` / `{Item}` | de folder / De folder | `nl` with a lower-case article, or `proper` |
| `{item_bare}` | folder | an article; not for `proper` items |
| `{item_een}` | een folder; laarzen; een paar leren laarzen | `indef`, else `number` + `countable: true`; not for `proper` |
| `{item_deze}` | deze folder / dit mes | `number`; not for `proper`, not for `countable: false` (*deze lampolie*) |
| `{it}` / `{It}` / `{it_subj}` | hem, ze, het / Hij, Ze, Het / hij, ze, het | `pronoun` |
| `{n:ligt\|liggen}` | the singular or plural form of any word pair | `number` (in a variant with `{item_een}` or `{item_count}`: `indef_number` if set; with a count: see below) |
| `{person}` / `{Person}` | Linde, koopvrouw Linde / Koopvrouw Linde | see "People" below |
| `{p_subj}` / `{P_subj}`, `{p_obj}`, `{p_poss}` | ze, haar, haar / hij, hem, zijn | `npc_pronoun` |
| `{p:je\|u}` | the first form for `je`, the second for `u` (any pair: `{p:je\|uw}`, `{p:dank je\|dank u}`) | `npc_register` |
| `{price}` | the amount, a typed money value: bare = `cijfer`, or `{price:woord}` ... | an action with a money column (`koop`, `verkoop`, `voer`), or an answer echo that declares it |
| `{count}` | the count: bare *3* | an action with the count column (`koop`), when the hook passed a count |
| `{item_count}` | 1: *een brood* (as `{item_een}`); above 1: *3 broden*, `{item_count:woord}` *drie broden*, *3 porties drinkwater*, *2 paar leren laarzen* | as `{count}`; the plural is the item's `plural` field, else the head noun's lexicon plural; unknown for `proper`, for `countable: false` without `plural`, for a pair item without `plural`, without a lexicon plural, and for 0 |

In a variant with `{count}` or `{item_count}`, `{n:…\|…}` follows the count (1: the item's number, else plural); `{item_count}` together with `{item}`, `{Item}`, `{item_deze}` or `{item_een}` and an `{n:…}` field is refused (ambiguous). `{price}` in a count variant is the total. `{item_count:kort}` and `{count:kort}` are errors (the form prints no count), and `{item_count}` takes no agreement pair. The `koop` hook passes the count as a plain number, so today only the bare `{count}` fills; `{count:woord}` and `{count:kist|kisten}` drop out at run time (the validator, which fills with a typed number, does not see it): write `{item_count:woord}` for a count in words.

The capitalised forms exist only to start a sentence. **Safe** fields are present whenever the data is valid: `{item}`, `{Item}`, `{Person}`, `{price}`. A variant that uses any other field is dropped for an item or person whose data does not give it, so the safe variants carry the cases where data is missing. A variant that combines `{item_een}` with `{item}`, `{Item}` or `{item_deze}` and an `{n:…}` field is refused (its agreement would be ambiguous).

### Item data

On item records in `resources/data/items/` (`trade.json`, `clothing.json`, `room_items.json`, `equipment.json`), and on the door fixtures (`kind: door`) in `resources/data/fixtures/interactive.json`:

- `nl`: the name with its article in lower case (`de reizigersrugzak`). A title keeps the capitals of its own words: `"nl": "de Speld van Twee Vakken"` with `"proper": true`. A name without an article (`Prisma`) is allowed only with `proper` and must start with a capital.
- `number`: `sg` | `pl`. A `het` name is singular; a head noun marked `pluralOf` in the lexicon is plural; otherwise unknown, never assumed singular.
- `countable`: `true` | `false` (mass nouns: *water*, *meel*). Unknown means no `{item_een}`.
- `pronoun`: `hem` | `ze` | `het`. `het` only for a singular het-name; a plural takes `ze`. A de-noun may inherit `hem`/`ze` from `resources/data/noun_lexicon.json`.
- `indef`: the indefinite phrase when the rule is wrong (*een portie drinkwater*, *een paar leren laarzen*). Required for a singular het-name with an inflected adjective: `het groene handelaarsvest` takes `"indef": "een groen handelaarsvest"`.
- `plural`: the bare plural phrase for `{item_count}` and `koop <aantal> <ding>` (*porties drinkwater*, *flesjes lampolie*, *paar leren laarzen*); a non-empty text, not on a `proper` item. Without it the plural is built from the lexicon plural of the head noun (*kleine tekening* → *kleine tekeningen*). A pair item (`number: pl`, `indef_number: sg`, *een paar leren laarzen*) needs it: without it the item has no plural.
- `indef_number`: `sg` | `pl`, only with `indef`, when the phrase's number differs from the item's (*een paar leren laarzen*: `number: pl`, `indef_number: sg`, so *Er ligt een paar leren laarzen*).

Two echo items are not inventory things: a door is its fixture record (`echo.fixture_record`), and the horse is the item `owned_horse` in `equipment.json` (`echo.horse_record`), never placed in an inventory.

### People

On a resident's room record (the region files in `resources/data/regions/`), or a roaming NPC's record in `resources/data/npcs/`:

- `npc_pronoun`: `zij` | `hij`. `npc_register`: `je` | `u`. `npc_manner`: `vriendelijk` (default) | `formeel` | `druk` | `nors`; it picks the reaction pool and says nothing about *je* or *u*.
- `npc_short_name`: the name used mid-sentence (`Marrit` for *Mandendrager Marrit*); it must not start with a capitalised title.
- `npc_reactions`: `{"<event>": [variants]}`, this person's own reactions (at least 3 per event).
- `npc_known_after`: a non-empty list of quest, lesson or contract ids (as `quest_system.all_ids`; Fien and Ilse have `["contract:caravan"]`). When any of them is done the player *knows* the person: `echo.known(game, record)` is True and the reaction picks the `.bekend` pool first. A hook passes `known=echo.known(game, person_record)`: `koop`/`verkoop` (the seller), `paard koop`/`verkoop` (the stable resident), `echo.offer_refused` (the person) and the parcel hand-in, where it is read *before* `quest_state` becomes `complete`, so nobody greets the player as known at the hand-in that makes them known. Nothing is saved for it: it is read from the quest state.
- `{person}` is, in this order: `npc_short_name`; `npc` when it is one word; `npc` with its first word lower-cased when that word is in `person_titles` (*koopvrouw Linde*); otherwise unknown. `{Person}` is `{person}` capitalised, or the raw `npc` value, so it is always available.

**A `.bekend` pool** (`reaction.bedankt.formeel.bekend`) is optional per event and manner. When present it has at least 3 variants and passes every check of a plain pool (fields, address forms only through `{p:…}`, one variant without `{p:…}` and the pronoun fields, length). Order when the player knows the person: the manner's `.bekend` pool, the manner's plain pool, `vriendelijk.bekend`, `vriendelijk`.

### Writing rules

- Item names: lower-case article in the data; a capital only at the start of a sentence, through `{Item}` or, in code, `capitalize_first` in `src/taalreiziger/engine/echo.py` (which changes the first letter only). Code that compares names uses `name_key`, never the raw `nl`.
- Never a title and a name mid-sentence as the raw `npc` (*Je geeft het aan Koopvrouw Linde*): use `{person}` mid-sentence, `{Person}` at the start.
- In reactions, address the player only through `{p:je|u}`: no bare *je, jij, jou, jouw, u, uw, alsjeblieft, alstublieft*, *dank je*, *dank u* inside the quotes. The narrator's *je* outside the quotes is the player and is fine. An NPC's own `npc_reactions` may use bare forms that match its `npc_register`.
- No money in the text (*koperstuk*, *goud*, *3 kp* ...): only `{price}`.
- An echo is one sentence ending in a period, at most 120 characters after filling; a reaction at most 160 (one narration sentence and one spoken sentence in curly quotes “…”). The validator fills every list with the sample items and people of `tools/echo_samples.py`, and a counted list also with the counts 1, 3 and 12.
- Minimums: see the action table; 3 per reaction pool. Each `echo.<action>` needs at least one safe variant; for `geef` and `bied_aan` it starts with `{Person}`. Each reaction pool needs one variant without `{p:…}` and the pronoun fields, so an NPC without `npc_register` or `npc_pronoun` still reacts. Variants differ in structure (inversion, separable verb, pronoun, subordinate clause), not only in words.
- Echo texts must not say more than happened: an `open` or `ontgrendel` echo does not take the player through the door (moving is a separate command).
- No tussentaal in generic pools; only an NPC's own `npc_reactions` may use it, marked as the language conventions require.

### Selection and reactions

The engine tries the item's own list, then its group's, then `echo.<action>` (not for an item-only action, and not after the own list for an exclusive item); in each list it drops variants with unknown fields; it moves to the next list when none is left; it skips the last two used for that list and picks at random (seed with the `TAALREIZIGER_ECHO_SEED` environment variable for reproducible transcripts). The reaction is the first that exists of: the quest's own (`reaction_*` in the module's `echoes`), the NPC's `npc_reactions.<event>`, the generic pool for the NPC's manner (the `.bekend` pool first when the player knows the NPC), the `vriendelijk` pool. The same NPC never gives the same reaction twice in a row. Refusals (no money, item absent, full inventory, already worn, door already open) print no echo.

**With a count above 1** (`koop 3 broden`) only echo variants with `{count}` or `{item_count}` are used; a list without one falls through to the next list (an item's own `koop` list without count variants hands over to the group or the generic list). A reaction with an item field (`{item}`, `{it}` ...) is dropped at a count above 1, since it speaks of one thing; a reaction without item fields fits every count. Reaction pools cannot use the count fields (the validator refuses them), so a reaction to a counted purchase is one without item fields. The validator reports a generic list of a counted action with fewer than 3 count variants (`COUNT_MINIMUM`).

### Status lines

`act` prints, after the echo and the reaction, in this order:

1. The price line `status.<money column>` (`betaald`, `ontvangen`), unless the chosen echo variant already used `{price}`. A hook that charged nothing (the feed voucher) passes `status=False`: no price line.
2. The need line of `eet` / `drink` when the hook passes `need_left`: `status.verzadigd` / `status.gelest` at 0, else `status.honger` / `status.dorst` (the first falls back to the second when absent).
3. The change line (`change_text`, built by `money_format.change_line` from `resources/content/engine/money.json`, never copied into `echo.json`) when change was given.
4. The money left when the hook passes `left`: `status.over` with `{left}`, or `status.leeg` when the balance is exactly zero (without `status.leeg`, `status.over` is printed for zero too). `{left}` is only for these lines.

Status lines are information, not narration: they print in `volledig` and `kort` and when the repeat guard shortens the echo, never in `uit` or when the echo drops out (the command then prints its old line, and the change line itself). Write typed fields in `status.*` with an explicit form (`{price:cijfer}`, `{left:cijfer}`); a bare one is a report now (`STATUS_FORMS_ARE_ERRORS = False`). Any key under `status` that is not in the table above is an error.

### Answer echoes and quest reactions (`echoes`)

A module content file (`resources/content/<kind>/<module>.json`) may have a group `echoes`: keys `echo_<name>` (an answer echo: one sentence with a period, at most 120 characters) and `reaction_<name>` (a quest reaction: narration plus one spoken sentence in “…”, at most 160), each a non-empty list of variants in the `echo.json` shape. The code reads one with `CONTENT.variants('echo_<name>')` (a literal key; the entries, not filled). Fields: item, person and agreement fields, plus the fields the module declares for that key in `echo_fields`: `"echo_fields": {"echo_contract_choice": ["price"]}` (the code passes them as `price=...`; a declared `price`, `count` or `left` is a typed value, any other declared field is plain text without a form). Address forms in a reaction only through `{p:…|…}`; no money literal. `tools/validate_content.py` checks the module (keys used by the code and keys in `echoes` must match) and each list (`check_echoes`). A single-string `texts.reaction_*` stays valid as one variant.

- **Answer echo** (`echo.answer(game, variants, **fields)`): after a correct answer only, it says what the answer means, never the verdict. Shown in every mode (D2). Used by `werk antwoord` (`src/taalreiziger/engine/careers.py`, lists `echo_<job>` in `resources/content/engine/professions.json`) and `opdracht antwoord` (`foundation.run`, `echo_contract_choice` in `foundation.json`).
- **Quest reaction** (`echo.answer_reaction(game, variants, person)`): only in `volledig`; Ilse's `reaction_contract_accepted`, only in her room. Inside `echo.act` a quest passes its reaction list as `quest_reaction=` (Fien's `reaction_parcel_handin`).
- **Remainder line** (`<old key>_echo`): when the old terse line says the action *and* something else (a hint, the pay, the next step), the writer adds `<old key>_echo` in the same content file with only the something-else, and the hook prints it after the echo: `run_print_84_echo`, `run_print_16_echo` (foundation), `accept_answer_print_echo`, `_2_echo`, `_7_echo` (careers), `handle_print_3_echo` (doors), `handle_print_5_echo`, `handle_print_17_echo` (owned_mount). The old line stays for `uit` and the fallback.
- **All or nothing**: a hook prints echo and remainder only when it has both; otherwise the old line prints as it was, so the player never gets half the new output and half the old.

### Item groups

An `item_group` gives several items the same variants for one action without repeating them per item. The sixteen wilderness finds (`item_wild_0_0` ... `item_wild_4_7`) share `item_group.wild.neem`:

```json
"item_group": {
  "wild": {
    "items": ["item_wild_0_0", "item_wild_0_1", "..."],
    "neem": ["..."]
  }
}
```

- `items` is a non-empty list of existing item IDs; every other key is an action from `ACTIONS` (not an item-only one). An item may be in only one group per action.
- The group's variants follow the same rules as `echo.<action>` (fields, one sentence, a period, the length limit). They need no minimum number and no safe variant, because `echo.<action>` catches every item the group cannot fill.
- An item in a group that also has its own `item.<item_id>.<action>` is not an error: its own variants win, and `python3 tools/validate_content.py --reports` lists it so the group entry can be dropped. `python3 tools/echo_samples.py --key item_group` prints the group variants.

### Counted purchases: `koop <aantal> <ding>`

`koop 3 broden`, `koop drie brood`, `koop 2 flesjes lampolie`, `koop 2 paar wandelschoenen` (`foundation.run`, helpers `parse_quantity`, `quantity_keys`, `countable_for_quantity`):

- The count is 1 to 10 (`MAX_QUANTITY`), in digits or words; 0 or above 10 prints `buy_count_range`; a word that is not a number before a counted noun prints `buy_count_invalid`.
- The noun may be the singular name, the item's plural phrase, the plural head noun alone (*reismantels*), or the plural phrase with its unit word left out or in the singular (*flesje lampolie*). A singular count with a plural noun (`1 broden`) buys one. A plural without a count (`koop gebreide mutsen`) prints `buy_usage`. A head noun shared by several goods asks `buy_which` (`{options}`: the names, joined with `run_print_108` and `buy_which_or`).
- A count above 1 only for an item that is `countable: true` or has a known plural, never for a `proper` item or the backpack, lantern and key ring (`buy_count_not_countable`).
- All or nothing: when stock, room, the 999 limit or money is short, nothing is bought, and the refusal names the lot with `{items}` (*3 broden*, digits; `buy_count_stock`, `buy_count_room`, `buy_count_too_many`, `buy_count_money`). Without the echo the purchase prints `buy_count_message`.
- One echo for the lot: the hook passes `count=` and the total `price`. A plain `koop <ding>` passes no count, so every variant fits.

### Commands the echo teaches

The verbs the echo uses work as commands, so the player can type what the echo just showed:

- Doors (`doors.handle_phrase`, before the crafting `maak`): `doe <deur> open` and `maak <deur> open` = `open <deur>`; `doe <deur> van het slot` = `ontgrendel <deur>`. Only for a door of the current room; anything else falls through.
- Clothing (`appearance.handle`): put on with `draag`, `trek … aan`, `doe … aan`, `doe … om`, `gesp … om`, `zet … op`, `speld … op` (echo `draag`); take off with `trek … uit`, `doe … uit`, `doe … af`, `zet … af`, `haal … af`, `gesp … los`, `maak … los`, `speld … los` (echo `trek_uit`). Any verb works for any garment.
- The object may carry `de`/`het` or a possessive (`je`, `jouw`, `mijn`: *trek je jas uit*). A bare noun of at least 4 letters resolves to the owned garment whose name ends with it (*sjaal* for *wollen sjaal*), or asks `handle_which` (`{options}`, joined with `show_worn_print_6` and `handle_which_or`) when several fit. A bare noun that names an owned magic item (`mantel`, `ring` ...), and `speld <klasse> op`, never resolve here: they fall through to their own commands.
- Usage line (`wear_usage`, [R35]): bare `trek`, bare `doe`, bare `draag` (the refusal branch of `terminal.py` takes `draag <thing>` only), a wear verb (`doe`, `trek`, `zet`, `gesp`, `speld`) with a garment but no particle (`doe muts`; the garment is any known one, owned or not), and an object that is only articles or possessives (`draag het`, `trek de aan`). An object that names no garment falls through (`doe deur open`). `haal … los` and `maak … af` are not accepted.
- Wearing what is already worn prints `handle_already_worn` (a refusal, no echo); swapping clothes in a slot echoes only the new item.

### Greeting (`begroet`)

`echo.greet(game, person)` runs in the generic `praat`/`spreek` branch of `terminal.py` before the NPC's dialogue (not when a quest, story or guild handler answers first; for a recognised guild member only `echo.mark_talked`). The visit lives in `game.echo_state` (`visit_room`, `visit_known`, `talked`), session only, nothing saved: `echo.begin_command` starts a new visit when the room differs from `visit_room` and reads `echo.known` once for the people present then. `natural_commands.talk` marks `talked` for a topic conversation (`praat X over Y`, `vraag X naar Y`), which never greets.

### Doors and the stable

- Doors (`src/taalreiziger/engine/doors.py`): `ontgrendel` (the `op slot` door with the key) echoes `ontgrendel` and then `handle_print_3_echo` (the door is still closed, the `open` hint); `open` echoes `open`. The item is the door's fixture. No echo when the door is already open, locked without the key, or the target is wrong.
- Stable (`src/taalreiziger/quests/owned_mount.py`, `act`): `paard koop` (echo `koop`, event `verkoopt`, then `handle_print_5_echo`), `paard verkoop` (echo `verkoop`, event `koopt_in`), `paard voer` (echo `voer`, no reaction). The item is `owned_horse`, the person the stable resident; the money tail is the table's, with typed values. With a feed voucher `voer` passes `status=False` and no balance, then prints `handle_print_17_echo`. When the echo drops out the old line prints and `announce_change` prints the change. `paard reis` is movement: no echo.

### Recipes

**A new echoing action.**
1. Engineer: add a row to `ACTIONS` (see the table) and call `echo.act(game, action, item=..., person=..., event=..., price=..., ...)` after the state change and `game.save()`, on the success branch only; when it returns False, print the old terse line.
2. Writer: add `echo.<action>` (or the `item.<id>.<action>` lists of an item-only action), the reaction pools for a new event (all four manners), a `<old key>_echo` remainder where the old line says more than the action, and the data fields of the items and NPCs the command touches.
3. Check: `python3 tools/validate_content.py` (errors; `--reports` lists items and NPCs with missing data; the name-article rule is an error, `ECHO_NAMES_ARE_ERRORS = True`). `python3 tools/echo_samples.py [--key <action>]` prints every variant filled with the sample items and people, with `-` where a variant drops out; the taalcoach reviews that output.

**A reaction pool.** Add `reaction.<event>.<manner>` (or `.<manner>.bekend`) with at least 3 variants: narration, then one spoken sentence in “…”; address only through `{p:…|…}`; at least one variant without `{p:…}` and the pronoun fields; no count fields. For a `.bekend` pool, give the people it is meant for an `npc_known_after`.

**A counted variant.** In `echo.koop` (or an item's own `koop` list), write the item through `{item_count}` and let the agreement follow it: *Je koopt {item_count} voor {price}.*, *{Person} pakt {item_count:woord} voor je in.* Do not combine `{item_count}` with another item-name field and `{n:…}`. Give the items that may be counted a `plural` where the lexicon rule fails (*porties groentesoep*, *paar lage wandelschoenen*). Keep at least 3 count variants in the generic list.

**Text the code waits for.** When the engineer's code is ready before the Dutch, it reads the key with `optional_text` and lists it in `PENDING_KEYS` (see "Content keys the code waits for"); when the writer adds the key, the validator fails with "now exist: remove from PENDING_KEYS" until the engineer removes the entry.

## Numbers and coins

The player pays in copper, silver and gold coins (1 zilverstuk = 10 koperstukken, 1 goudstuk = 100: the rates are `coins.zilverstuk` and `coins.goudstuk` in `economy.json`). Numbers up to 999 999 are written as digits or Dutch words. The engine keeps amounts typed, so one amount is printed the same way in every text and answers accept the same amount in every natural spelling. Word and number rules are in `src/taalreiziger/language/numbers.py`; the printing forms in `src/taalreiziger/engine/money.py`; every Dutch word (coin nouns, symbols, *en*) is in `resources/content/engine/money.json`.

### Amounts in `economy.json`

An entry in `resources/data/economy.json` holds a count in its field (`amount`, `price`, `buyback`, `reward` ...). Add `"coin": "zilver"` or `"goud"` when the count is not copper; without `coin` it is copper. The validator refuses an unknown coin, a `coin` on a percent entry, and a zilverstuk rate not below the goudstuk rate. Code reads an entry with `taalreiziger.records.economy`:

- `amount(section, key, field)`: the value in copper (count times rate), what the code compares and pays with.
- `money(section, key, field)` (imported as `economy_money`): a `Money(amount, coin)`: the count in its own coin, what a text prints. `reward_money(key, copper)` and `quest_reward_money(ref)` do the same for quest rewards.
- A quest that prints an amount passes `economy_money(...)` (the import alias of `money`), never the copper value, to its text.

### Numbers: `src/taalreiziger/language/numbers.py`

- `number_word(n)`: the produced word (*twaalf*, *honderdtwintig*; 1 alone is *één*). `parse_number(text)`: digits (`12`, `12.000`, `12 000`) or words, with or without accents; `None` when it is not a number. `diagnose_number(text)` says why: `ok` (a valid number), `hyphen`, `spacing`, `comma`, `range`, `none`. `spellings(n)` is every spelling that reads back to `n` (the one list answers use). The range is 0 to 999 999.
- The word tables are language data in `numbers_words.json`. Change a rule there and in `numbers.py` only; the taalcoach's rules R1-R11 are the reference.
- `getallen` (or `help getallen`) prints a generated page and `getal <n>` converts one number, in `src/taalreiziger/engine/numbers_help.py`. Its headings and glosses are in `resources/content/engine/numbers_help.json`.

### Printing an amount in a text

A module passes a typed value to its text: `money(n, coin)` for an amount, `purse(g, s, c)` for a set of coins, `number(n)` for a count that is not money (all in `src/taalreiziger/engine/money.py`). The text names the form after a colon:

| Form | Prints | Use for |
|---|---|---|
| `{x:woord}` | *twaalf koperstukken*; *één koperstuk* | spoken dialogue and number puzzles (the player must read the word) |
| `{x:beide}` | *twaalf koperstukken (12 ks)* | written in-world and quest texts (letters, signs, work orders) |
| `{x:cijfer}` | *12 koperstukken* | system lines (status, change, bank, refusals) |
| `{x:kort}` | *12 ks*; *3 gs 2 zs 15 ks* | lists and tables (inventory, shop prices); not for `number` |
| `{x:Woord}`, `Cijfer`, `Beide` | the same with a capital | a field at the start of a text |
| `{x:koperstuk\|koperstukken}` | the first form when the count is exactly 1, else the second (for a purse: the number of coins in all, so 1 gs and 1 zs is plural) | verbs and nouns that agree with the amount (`{left:blijft\|blijven}`) |

Rules:

- One form per text for money and purse fields (the validator does not count `number` fields; keep to one form there too). The exception is `woord` inside a quotation: a text may be `cijfer` outside the quotes and `woord` inside.
- The noun is part of the form: write `{price:woord}`, never `{price} koperstukken`. A bare `{x}` prints only the count and exists for old texts.
- A purse has no bare form, and an empty purse has no printed form at all (it raises `ValueError`): write a text of its own for it, or use `purse_text(counts, form='cijfer')` (the purse in that form, or *Je hebt geen geld.* when empty) or `purse_short(counts)` (the `kort` form, or *geen*). `money(0, ...)` does print (*0 koperstukken*); an amount that can be zero needs its own text.
- After a payment, `announce_change(purse.pay(...))` prints the change line (*Je geeft ... Je krijgt ... terug.*); an exact payment prints nothing. `purse.pay` hands over the exact coins, or else the smallest overpayment, and returns (handed, change).
- Echo texts (`echo.json`) use the same forms: `{price}`, `{left}` and `{count}`, bare as `cijfer` (for `{count}` the count), or with a form (`{price:woord}`, `{left:kort}`). A form the value cannot print drops the variant.

### The purse

The purse is `foundation['purse']`, three counts (`goud`, `zilver`, `koper`). `src/taalreiziger/engine/purse.py` is the way to read, receive and pay: `purse_value(f)` (value in copper, what a price is compared with), `can_pay`, `receive(f, money)` (adds coins of the money's own type, up to `wallet.maximum`) and `pay(f, price)`. The exchange in `bank.py` moves coins between kinds in place; it never changes the total value. An old save's integer `coins` loads as copper. A price is copper (an int) or a `Money`.

### Answers with an amount

An accepted answer in a content file may hold fields: `"afhalen {price_afhalen} 12"`. The module declares them in `ANSWER_FIELDS` (a dict of name to `Money` or `number`, or `register_answer_fields`) and expands them with `answer_fields.expand(templates, **ANSWER_FIELDS)`. The slot then accepts the digits (`12`, `12.000`, `12000`), the number word with or without accents, and, for 1100-9999, the hundreds form (*twaalfhonderd* for 1200). For a `Money` each of these also comes with the coin noun in the right number or with `ks`/`zs`/`gs`; for a `number` only the digits and the word. The answer therefore always matches the amount the text prints; the writer never lists the spellings.

Two wrong forms get their own message, from the `feedback` keys of `money.json`:

- `find_slip(reply, templates, **fields)` finds the right amount with the wrong noun number (*1 koperstukken*, *12 koperstuk*) or in another coin (*30 koperstukken* for 3 zilverstukken).
- `form_refusal(slip)` is the wrong-noun message: print it without counting an attempt. `coin_pointer(slip)` is a hint to print after the quest's own wrong-amount feedback. Both return `None` when there is no slip, and the reply is then an ordinary wrong answer.

Hours and other numbers that are not amounts stay typed in the answers.

### A bank room

Set `"bank": true` on a room record in `resources/data/regions/` (the Waterdeep *wisselkantoor* is the example; the exchanger there is Govert). In that room `wissel 1 goudstuk in zilverstukken` and the polite frames (*Kunt u een goudstuk in zilverstukken wisselen?*, *Ik wil graag twintig koperstukken in zilverstukken wisselen*) work; elsewhere a line that names a coin, or the bare command, prints the `outside` pointer (it names the Waterdeep office: change that text when a second bank room is added); any other line (*wissel van beroep*) is not the bank's. Rules in `src/taalreiziger/engine/bank.py`: any two coins, a whole number of target coins, no fee, so the purse keeps its value. A polite frame must end with the full infinitive; only the `in|voor|tegen` phrase and polite words may follow it. All its Dutch words are the `answers` lists of `resources/content/engine/bank.json` (`commands`, `frame_starts`, `fillers`, `paired_fillers`, `prepositions`, `infinitives`, `polite_tail`, `separable_particles`, `voor_pronouns`, `modal_verbs`, `coin_aliases`). Every printed line is one of its `texts` (after an exchange Govert's `reaction` line prints too), except the wrong-noun-number refusal, which is the `wrong_noun_number` feedback of `money.json`. Give the exchanger a dialogue that teaches the frame, and write the room's own text without prices.

### What the validator checks

`python3 tools/validate_content.py` reads, for every module with a content file, how it passes values to each text (`economy_money`, `money(...)`, `purse(...)`, `number(...)`, or a name listed in `FIELD_KINDS` in `tools/validate_content.py` when the call is not readable).

Always errors:

- an unknown form, or an agreement that is not exactly two forms (`one|two`);
- a text that cannot be printed with sample values (a `kort` on a count, an empty purse);
- more than one form in one text (see above);
- a field with a form that the validator cannot type: pass a `money`, `purse` or `number` it can see, or add the field to `FIELD_KINDS`;
- an amount that is 0 in the economy;
- `{x} koperstuk(ken)` where the amount is 1 or in another coin (the noun would be wrong);
- an answer field the module does not declare (when the declaration is readable; a module that expands at import fails with a `KeyError` first);
- `literal_numbers` that is not `{"12": "reason"}` (see below);
- the echo rules above (money words in an echo text, an unknown form on `price`, `left`, `count`).

Reports now (they become errors when `TYPED_AMOUNTS_ARE_ERRORS` in the validator is set to True, after the migration):

- a typed amount in a text or answer (*12 koperstukken*, *twaalf ks*);
- a legacy `{x} koperstukken` that is otherwise correct;
- an answer that holds a number equal to an economy amount the module reads (quest rewards excluded), without a field.

`literal_numbers` is an optional record key, `{"12": "the hour of the appointment"}`: a number in an answer that equals an economy amount but is not one (an hour, a count). Every number needs a reason. List every spelling the answer uses (`"12"` and `"twaalf"` are two keys). It does not exempt a number directly before a coin word.

### Migrating an old text

1. Find it: `python3 tools/validate_content.py --reports` lists the typed amounts and legacy `{x} koperstukken` per file and key.
2. A text with a legacy field: replace `{price} koperstukken` by `{price:cijfer}` (system lines), `{price:beide}` (written text) or `{price:woord}` (dialogue). Check which coin the amount is in: a zilver or goud amount is wrong as `{price} koperstukken`, and that is already an error.
3. A text with a typed amount that is an economy amount: make the module pass the typed value (`economy_money`) and write a field. A number that is not an amount (an hour, a quantity of goods) stays typed, with its reason in `literal_numbers` if an answer holds it.
4. An answer with a typed amount: replace it by a field and declare it in `ANSWER_FIELDS`; delete the hand-written variants.
5. Re-run the validator and the tests of the module. A module is migrated when it has no report left.

## Player reports (`meld fout`)

A player who sees a mistake types `meld fout <tekst>` (short form `fout <tekst>`, English form `report <tekst>`). The game appends one report to a file on the player's own computer and changes nothing else: no game state, no save, no autosave, no network call. The player decides whether to send the file. The engine is `src/taalreiziger/engine/player_reports.py`; its Dutch is in `resources/content/engine/player_reports.json`; the help page is `resources/help/commands/fout.json` (`help meld`, `help report` and `help meldingen` reach it too).

### Commands

- `meld fout <tekst>`, `fout <tekst>`, `report <tekst>`: only these exact words, followed by a space or the end of the input (`meld fouten` and `fout:` are not reports). Without text the game asks for it; Enter, end of input or a single character cancels and writes nothing. The text is cut to 1000 characters.
- Bare `meld` prints a hint (`meld_hint`).
- `meldingen` (or `reports`): the number of reports, the full path of the file, the nickname, and the last three reports.
- `meldingen naam <bijnaam>` sets a nickname (1–30 letters, digits, spaces, `-` or `_`) for later reports; `meldingen naam wis` removes it; `meldingen naam` shows it.
- The command is read in `Game.run()` before any other command, so it works in the dark and during a journey. It is not read inside an `input()` prompt (exercises, character creation, the save question): there `fout ...` is the answer to the prompt, and the player reports afterwards.

### Files

- `meldingen/fouten.jsonl`, next to the launcher (the same rule as `saves/`, so a copy made by `tools/play.py` keeps its own reports): one JSON object per line, UTF-8, appended and flushed to disk. The game never rewrites or deletes it. The folder is in `.gitignore`.
- `meldingen/installatie.json`: a random install ID (32 hex digits) and the optional nickname, written atomically. It is not part of the save. If it is damaged, the game leaves it alone and saves reports without ID or nickname (`identity_damaged`).
- A report holds: `id`, `created`, `install_id`, `nickname`, `release`, `commit` (read from `.git` without running git; null without a repository), `save_version`, `room_id`, `room_name`, `area`, `clock`, `quest` (the tracked quest's ID, label, progress and done flag, or null), `quest_state` (that quest's own save record, cut at 2 KB), `screen` (the last 40 printed lines, without ANSI codes), `commands` (the last 10 commands, each cut at 200 characters), `text` and `form` (which of the three commands was used). It holds no character name, slot, inventory, money or learning evidence. `screen` and `commands` can contain what the player typed in an exercise, and the help page says so.
- Received files go in `meldingen/ontvangen/`, one file per sender and date, for example `meldingen/ontvangen/tom-2026-12-01.jsonl`.

### Content keys

`player_reports.json`, section `texts`: `ask_text`, `saved` (`{count}`), `saved_privacy`, `nickname_tip` (after the first report only), `cancelled`, `truncated`, `write_failed` (`{error}`), `meld_hint`, `list_empty`, `list_header` (`{count}`, `{path}`), `list_header_one` (`{path}`), `list_line` (`{date}`, `{room}`, `{text}`), `list_nickname` (`{nickname}`), `list_nickname_none`, `nickname_set` (`{nickname}`), `nickname_removed`, `nickname_invalid`, `identity_damaged` (`{path}`). The opening screen prints `main_ai_notice` from `resources/content/terminal.json` once per session.

### Handling a report

`python3 tools/player_reports.py <command>` reads `meldingen/*.jsonl` and `meldingen/ontvangen/*.jsonl`, shows each report ID once, and skips a malformed line with a warning. `--reports <folder>` and `--triage <file>`, before the command, point it at another reports folder or triage file (for example the `meldingen/` of a `tools/play.py` copy in `scratch/`).

- `list [--status new|accepted|fixed|rejected] [--since YYYY-MM-DD] [--from NICKNAME_OR_ID]`: reports grouped by tracked quest, then by room.
- `show <id>`: one report in full, with its screen lines and commands. An ID prefix is enough.
- `brief <id>...`: a Markdown block (room and quest IDs, source files to look at, the player's text, the last screen lines, the last commands) to paste into a task.
- `status <id> <new|accepted|fixed|rejected> [--note TEXT] [--todo N]`: records the triage.

The triage is kept in `quality/player_reports.json` (in the private repository), written only by the tool: per report ID the status, the date, the room and quest IDs, a short summary in the maintainer's own words and a task number. It never holds the player's text, nickname, install ID, screen or commands. A report without an entry is `new`.

To handle a report:

1. `list --status new`, then `show <id>`. Read the screen lines and commands: they usually show what the player saw. The `commit` field says which version they played.
2. Decide: `accepted` (a real mistake) or `rejected` (not a mistake, or a duplicate), with a `--note` in your own words, never the player's text.
3. For an accepted report, `brief <id>` gives the block for the task. Dutch goes to the writer and then the language check; mechanics and amounts go to the engineer or the economy designer.
4. Mark it `fixed` only after the fix has been checked again (language check or playtest), with the task number in `--todo`.
