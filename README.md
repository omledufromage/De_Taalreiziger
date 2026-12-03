# De Taalreiziger — Een Wereld van Woorden

**Campaign:** Kronieken van Faerûn · **Release:** V10.0-personal-language1-refs-start-regions-modular-walking-doors-objects-dutch-quit-styled-room-layout-quest-help-newbie-map-world-atlas-road-landmarks-inventory-shops-buy-help-lighting-harptos-calendar-help-appearance-clothing-guild-inventory-roaming-npcs-quest-discovery · **Client:** terminal only

## What the game is

A text adventure for the terminal, in the style of a single-player MUD, written in Python. It is set in western and northwestern Faerûn after the War of the Silver Marches. Old allies no longer trust each other, and the player travels between the cities to help them work together again. To travel, trade, work and solve quests, the player has to read, understand and produce Dutch.

- **Language:** standard Belgian Dutch, from A1 up to B2 and C1 where the situation calls for it, without overwhelming the player. Every quest shows its level. Informal Flemish speech (*ge/gij*, *'k*, *nen* …) appears only in what characters say, and the context always shows it is informal.
- **World:** 2,850 rooms in 17 settlements and caravan stops (Waterdeep, Neverwinter, Luskan, Baldur's Gate, Silverymoon, Citadel Adbar …), connected by walking routes, caravans, coastal boats and hired horses. Some learning areas show everyday situations in present-day Belgium.
- **Quests:** 76 quest modules in `src/taalreiziger/quests/` and 14 story modules (the main campaign) in `src/taalreiziger/story/`, plus paid jobs in three professions (koerier, handelaar, geleerde).

## How to start

You need Python 3 (tested with 3.12; standard library only) and git.

```bash
git clone https://github.com/omledufromage/De_Taalreiziger.git
cd De_Taalreiziger
python3 terminal.py
```

- Type `nieuw`, give a name, then choose a gender, a race (`mens`, `elf`, `dwerg`, `halfling`, `gnoom`) and a specialization. At the race and specialization prompts, `help` compares the choices and `help elf` or `help onderzoeker` explains one.
- You start on the village square (*het dorpsplein*). Type `oost` to walk to Waterdeep.
- Type `stop` to quit. The game asks **Spel opslaan? (J/n)**: Enter saves, `n` discards this session's changes.
- Saves are kept in `saves/`, next to `terminal.py`. Keep the `src/` and `resources/` folders next to `terminal.py`. Next time, type the character's name at the first prompt.
- `De_Taalreiziger_Quick_Start.txt` has more starting tips and explains how to recover a save from a backup.

### The side column (a second window)

Help pages (`help koop`, `woorden`, `handboek` …) can also appear in a second window beside the game, so the game window stays clean. The game never needs it. Open a second terminal window or pane, go to the same game folder, and start the side column there:

```bash
python3 terminal.py zijkolom      # or: taalreiziger zijkolom
```

Then play in the first window as usual. In the game, `zijkolom ernaast` sends pages only to the side window, `zijkolom hier` (the default) shows them in both windows, and `help zijkolom` explains the rest. Press Ctrl+C in the side window to close it.

How to put the two side by side:

- **Linux:** two terminal windows next to each other, or a split in a terminal that has one (Terminator, Tilix, kitty, WezTerm). With tmux: `tmux`, then Ctrl+B `%` splits the window left and right.
- **macOS:** two Terminal windows (Cmd+N), or in iTerm2 a split pane (Cmd+D). On macOS, Terminal's own Cmd+D only splits the view of one window; it does not start a second shell.
- **Windows:** in Windows Terminal, Alt+Shift+Plus opens a pane beside the current one, or open a second window. If `python3` is not found, use `py terminal.py zijkolom` (and `py terminal.py` for the game).

The side column has been tested on Linux (terminal and tmux), not yet on macOS or Windows. If something looks wrong there, `meld fout` in the game or an issue on GitHub helps.

### The `taalreiziger` command

To start the game from any folder by typing `taalreiziger`, install it once with pipx:

```bash
sudo apt install pipx        # once; on other systems see https://pipx.pypa.io
cd path/to/De_Taalreiziger   # the checkout
pipx install -e .            # editable install: the command runs the code in this checkout
pipx ensurepath              # once; then open a new terminal so ~/.local/bin is on your PATH
taalreiziger
```

Use the editable install (`-e`): the game reads its `resources/` folder and writes saves (`saves/`) and error reports (`meldingen/`) next to the code, so it must run from the checkout. Your saves stay in the checkout's `saves/`, the same ones `python3 terminal.py` uses, and `git pull` updates the installed game. A normal (non-editable) install copies only the code and would leave the game without its content. To remove it: `pipx uninstall taalreiziger`. From the checkout, `PYTHONPATH=src python3 -m taalreiziger` also works.

Why pipx and not `pip install`: recent Debian and Ubuntu mark the system Python as "externally managed" (PEP 668), so `pip install` into it is refused. pipx gives the game its own small environment and puts only the command on your PATH. Do not use `--break-system-packages`.

## How to play

Commands are in Dutch. `help` lists the categories (`help verkennen`, `help reizen`, `help opdrachten`, `help spullen`, `help ontwikkeling`, `help leren`). `help <commando>` shows the forms with examples, in Dutch and English side by side.

| Command | What it does |
| --- | --- |
| `kijk` / `kijk <richting>` | Look around / look into the next room without walking |
| `noord`, `zuid`, `oost`, `west` (`n`, `z`, `o`, `w`) | Walk; `ga <uitgang>` follows a named exit |
| `kaart` / `kaart <stad>` / `kaart naar <plaats>` | Local map / city map / route to a place |
| `atlas` / `atlas diensten` | Travel network between cities / fares and travel times |
| `praat <persoon>` / `praat <persoon> over <onderwerp>` | Talk to someone / ask about a topic |
| `onderzoek <voorwerp>` | Read a sign, a notice or another source |
| `quest aanbod` / `quest neem <nummer of titel>` | Quests you can accept here / accept one |
| `quest lijst` | Your quest journal, with the level of each quest |
| `quest lees` / `quest stand` | The task and its sources / your progress and next step |
| `quest route bron` | The way to a source you still need to read |
| `quest antwoord <antwoord>` | Answer in the form the quest asks for |
| `quest inleveren` | Report back to the person who gave you the quest |
| `inventaris` | What you carry, and your money |
| `prijzen` / `koop <artikel>` | A seller's price list / buy something |
| `beroep` / `loopbaan` / `werk` | Professions, career goals, paid work at a workpost |
| `handboek` | Grammar help: `handboek lidwoorden`, `handboek woordvolgorde`, `handboek werkwoorden` |
| `help` / `stop` | Help / quit (and save) |

Some quests add their own actions (for example `quest plan` for the museum visit in Waterdeep). `quest lees` always shows the exact form. A first quest: in Waterdeep, type `quest route waar kan ik wachten`. The game has 105 quest lines; `quest aanbod` shows the ones you can take where you are.

## How the game teaches

A quest gives you sources to read and listen to: a notice, a timetable, what a person tells you. Then it asks you to show what you understood, and the result of your answer changes something in the world.

Newer quests ask short, structured questions, one at a time: a number, `ja` or `nee`, a choice, a short fixed form. After each answer the game shows the full Dutch sentence that your answer stands for, so you practise three things: understanding the sources, answering, and reading the answer in correct Dutch. The museum visit in Waterdeep (*Een bezoek voor twee groepen*) is the first quest built this way. Older quests still ask for a typed answer, which the game checks against a list of accepted formulations, or offer numbered choices; many of them already end with a full Dutch result sentence. For example, in *Waar kan ik wachten?* you answer `quest antwoord wachtruimte`, and Lotte writes on the card: "Je kunt vanaf acht uur in de wachtruimte wachten." The older quests are being converted to the structured form.

The game does not try to grade free text it cannot check. Where writing is itself the aim (`schrijf`, some follow-up exercises), you compare your text with a model answer and check it yourself.

**Level labels.** `quest lijst`, `quest aanbod` and `quest reeks` show an estimated CEFR level for each quest (`[A1]`, `[A2–B1]`, `[B2]` …): the Dutch you need for that task. The label next to a room's name describes the level of the room's description. The game mixes levels on purpose, so a label tells you what to expect. It does not tell you to stay away.

## The Dutch in this game

The Dutch was written and reviewed by AI agents, including a reviewer (the *taalcoach*) who checks it against the project's language rules. It has not had a full independent review by a human teacher, so it may contain mistakes. The project keeps 250 provisional authored language-task review records; none of them counts as an independent language certification.

If you find a mistake, type `meld fout` followed by what is wrong, in Dutch or English (the short forms `fout` and `report` also work). The report records where you are and the last lines on screen. Nothing is sent: reports stay on your computer in `meldingen/fouten.jsonl`, next to the game, and you send that file to Marcio by mail or chat. Type `meldingen` to see your reports and the full path of the file, and `help fout` for details.

## For developers

### Where things live

| What | Where |
| --- | --- |
| Launcher (the player's entry point) | `terminal.py` |
| Command handling, rooms, prompts, saves | `src/taalreiziger/terminal.py` |
| Player-facing Dutch of quests, story, language and engine modules: texts, accepted answers, feedback | `resources/content/<kind>/<module>.json` (same name as the module); shared terminal text in `resources/content/terminal.json` |
| Money: prices, fares, wages, rewards | `resources/data/economy.json`, by stable ID (design table: `docs/design/ECONOMY.md`) |
| Quests (logic, IDs, stages) | `src/taalreiziger/quests/` |
| Main campaign and its consequences | `src/taalreiziger/story/` |
| Travel, money, inventory, careers, calendar, light | `src/taalreiziger/engine/` |
| Handbook, exercises, answer checks | `src/taalreiziger/language/` |
| Help pages (Dutch and English) | `resources/help/commands/`, `resources/help/creation/` |
| Rooms, districts, residents | `resources/data/regions/` (then run `python3 tools/build_world.py`, which rebuilds `resources/data/world_export.json`) |
| Items, fixed objects, doors, shops, transport | `resources/data/items/`, `resources/data/fixtures/`, `resources/data/placements/`, `resources/data/transport/` |
| Archived browser client and old world generators | `legacy/` |

Python modules keep logic, IDs, command words and save-state keys. Dutch text and amounts live only in the files above. `python3 tools/validate_content.py` checks the content keys, templates and economy references. `python3 tools/economy_report.py` lists every amount. Before changing anything in `src/` or `resources/`, read `docs/WORLD_BUILDING_AND_MODULES.md`; [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) has the file-level recipes.

Never change a stable ID (room, item, NPC, quest) without saying so: saves and other content depend on them.

### Tests

```bash
python3 tools/run_tests.py            # all tests/test_*.py, in parallel
python3 tools/run_tests.py museum     # only the tests whose name contains "museum"
python3 tools/run_tests.py -j 1       # one at a time
```

### Playing without touching your saves

The game always writes to `saves/` next to the launcher it runs from. To test, use `tools/play.py`. It copies the game into `scratch/play-<name>-<date>/` and plays there:

```bash
python3 tools/play.py --name me --refresh --fresh --transcript create.txt \
    -c nieuw -c Proef -c 1 -c mens -c onderzoeker -c kijk -c stop
printf 'oost\nstop\n' | python3 tools/play.py --name me --slot Proef
```

`python3 tools/play.py --help` lists snapshots, restores and the other options.

### Documents

Binding for all contributors:

- `LANGUAGE_LEARNING_CHARTER.md`: learning objectives, the quest design record, the Q1–Q7 quest gates, economy rules and quality gates.
- [docs/WORLD_BUILDING_AND_MODULES.md](docs/WORLD_BUILDING_AND_MODULES.md): which module or data file owns each kind of change.
- [docs/QUALITY_ASSURANCE.md](docs/QUALITY_ASSURANCE.md): the checks each feature needs.
- [docs/POSTWAR_WORLD_REFERENCE.md](docs/POSTWAR_WORLD_REFERENCE.md), [docs/GEOGRAPHY_SOURCES.md](docs/GEOGRAPHY_SOURCES.md), [docs/ALPHA9_LORE_AND_CITY_FIRST_PLAN.md](docs/ALPHA9_LORE_AND_CITY_FIRST_PLAN.md): setting, geography and the city-first policy.
- [docs/LANGUAGE_REFERENCES.md](docs/LANGUAGE_REFERENCES.md), [docs/A2_B1_LANGUAGE_PASS.md](docs/A2_B1_LANGUAGE_PASS.md): the references for levels, grammar and vocabulary.

Working references:

- [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md): placing objects, editing regions, transport, maps, help pages, save safety and what the terminal styling means.
- [docs/QUEST_INDEX.md](docs/QUEST_INDEX.md): where every quest line starts.
- [docs/design/ECONOMY.md](docs/design/ECONOMY.md): the economy table.
- [docs/SILVER_MARCHES_CHECKPOINTS.md](docs/SILVER_MARCHES_CHECKPOINTS.md): the sequence of the main campaign.
- [docs/TOLKIEN_SOURCE_POLICY.md](docs/TOLKIEN_SOURCE_POLICY.md): source policy for the Middle-earth learning area.
- For players: `De_Taalreiziger_Quick_Start.txt`.

## Notice

*De Taalreiziger — Een Wereld van Woorden* is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.

The game is free and non-commercial, made for learning Dutch.

## History

This public repository receives snapshots of the game; the development history is kept privately.
