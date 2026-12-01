# De Taalreiziger — Een Wereld van Woorden

**Campaign:** Kronieken van Faerûn · **Release:** V10.0-personal-language1-refs-start-regions-modular-walking-doors-objects-dutch-quit-styled-room-layout-quest-help-newbie-map-world-atlas-road-landmarks-inventory-shops-buy-help-lighting-harptos-calendar-help-appearance-clothing-guild-inventory-roaming-npcs-quest-discovery · **Client:** terminal only

## What the game is

A text adventure for the terminal, in the style of a single-player MUD, written in Python. It is set in western and northwestern Faerûn after the War of the Silver Marches. Old allies no longer trust each other, and the player travels between the cities to help them work together again. To travel, trade, work and solve quests, the player has to read, understand and produce Dutch.

- **Language:** standard Belgian Dutch, aimed at A2–B1, with some texts above and below that level. Informal Flemish speech (*ge/gij*, *'k*, *nen* …) appears only in what characters say, and the context always shows it is informal.
- **World:** 2,849 rooms in 17 settlements and caravan stops (Waterdeep, Neverwinter, Luskan, Baldur's Gate, Silverymoon, Citadel Adbar …), connected by walking routes, caravans, coastal boats and hired horses. Some learning areas show everyday situations in present-day Belgium.
- **Quests:** 76 quest modules in `game/quests/` and 14 story modules (the main campaign) in `game/story/`, plus paid jobs in three professions (koerier, handelaar, geleerde).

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
- Saves are kept in `saves/`, next to `terminal.py`. Keep the `game/` folder next to `terminal.py`. Next time, type the character's name at the first prompt.
- `De_Taalreiziger_Quick_Start.txt` has more starting tips and explains how to recover a save from a backup.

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

Some quests add their own actions (for example `quest plan` for the museum visit in Waterdeep). `quest lees` always shows the exact form. A first quest: in Waterdeep, type `quest route waar kan ik wachten`. Quest index lists where all 105 quest lines start, by city, with the person who gives each one and the command to take it.

## How the game teaches

A quest gives you sources to read and listen to: a notice, a timetable, what a person tells you. Then it asks you to show what you understood, and the result of your answer changes something in the world.

Newer quests ask short, structured questions, one at a time: a number, `ja` or `nee`, a choice, a short fixed form. After each answer the game shows the full Dutch sentence that your answer stands for, so you practise three things: understanding the sources, answering, and reading the answer in correct Dutch. The museum visit in Waterdeep (*Een bezoek voor twee groepen*) is the first quest built this way. Older quests still ask for a typed answer, which the game checks against a list of accepted formulations, or offer numbered choices; many of them already end with a full Dutch result sentence. For example, in *Waar kan ik wachten?* you answer `quest antwoord wachtruimte`, and Lotte writes on the card: "Je kunt vanaf acht uur in de wachtruimte wachten." The older quests are being converted to the structured form.

The game does not try to grade free text it cannot check. Where writing is itself the aim (`schrijf`, some follow-up exercises), you compare your text with a model answer and check it yourself.

**Level labels.** `quest lijst`, `quest aanbod` and `quest reeks` show an estimated CEFR level for each quest (`[A1]`, `[A2–B1]`, `[B2]` …): the Dutch you need for that task. The label next to a room's name describes the level of the room's description. The game mixes levels on purpose, so a label tells you what to expect. It does not tell you to stay away.

## The Dutch in this game

The Dutch was written and reviewed by AI agents, including a reviewer (the *taalcoach*) who checks it against the project's language rules. It has not had a full independent review by a human teacher, so it may contain mistakes. The project keeps 250 provisional authored language-task review records; none of them counts as an independent language certification.

If you find a mistake, type `meld fout` followed by what is wrong, in Dutch or English (the short forms `fout` and `report` also work). The report records where you are and the last lines on screen. Nothing is sent: reports stay on your computer in `meldingen/fouten.jsonl`, next to the game, and you send that file to Marcio by mail or chat. Type `meldingen` to see your reports and the full path of the file, and `help fout` for details.

## For developers

Run the tests with:

```bash
python3 tools/run_tests.py
```

## Notice

*De Taalreiziger — Een Wereld van Woorden* is unofficial Fan Content permitted under the Fan Content Policy. Not approved/endorsed by Wizards. Portions of the materials used are property of Wizards of the Coast. ©Wizards of the Coast LLC.

The game is free and non-commercial, made for learning Dutch.

## History

This public repository receives snapshots of the game; the development history is kept privately.
