# Economy

Owned by the designer. Every price, fare, wage and reward in the game comes from this document and from `resources/data/economy.json`; files that hold the numbers (data or code) apply them. The playtester checks the game against it.

Version 1, 2026-12-03, from the data and code at commit a1e8313. Version 1.1, 2026-12-03: Marcio's decisions on the findings ("Agreed, follow your suggestions", recorded in `NOTES.md`, Decisions) applied to `economy.json`: F1–F3, F5, F6, F11 and the five new IDs of "Amounts without an economy ID".

How to read this document:

- **The complete list is generated, not copied.** `resources/data/economy.json` holds about 310 IDs in five sections (`items`, `transport`, `quests`, `wages`, `other`); `python3 tools/economy_report.py` prints every one of them (about 320 rows: an item with a price and a buyback gives two rows) with its amount, flow, repeatability, where it is used and its quest stage. This document holds the rules, the targets and a representative table with ranges and the notable single amounts. When the two disagree, `economy.json` is what the game does and this document is what it should do: the difference is a finding.
- **Amounts** are written as the game abbreviates them: *ks* (koperstuk), *zs* (zilverstuk), *gs* (goudstuk). Ranges and totals are in copper value. (The report prints *kp* where the game says *ks*; known, to be fixed in the tool.)
- **Where defined** gives the `economy.json` section and ID. **Where used** gives the module or data file that reads it.
- **Proposals** are marked **PROPOSAL** and are not applied: `economy.json` changes only after the owner and the playtester have seen them. An applied proposal is marked **APPLIED** with its date.

## Money sources

| Source | Amount | Repeatable? | Time or effort | Where defined |
|---|---|---|---|---|
| Starting purse | 3 gs (300 ks) | Once | None | `other` `new_character.starting_wallet`; used in `src/taalreiziger/engine/foundation.py` |
| Work, new job (`werk` at a guild workpost) | 25 ks | Once per job: 3 core jobs and 2 guild-board jobs per profession, 15 in all (A1–B1) | Read one short text, answer one fact; about 1–2 minutes; 2 game hours | `wages` `careers.base_pay`; `src/taalreiziger/engine/careers.py`, jobs in `src/taalreiziger/engine/professions.py` |
| Work, chosen job (`werk kies`, from rank *vakkracht*, 8 experience points) | 30 ks | Once per job | As above | `wages` `careers.skilled_pay` |
| Training shifts | 0 ks (the first placement of the first profession is paid at the new-job rate) | 2 per new profession | 48 game hours of placement | `src/taalreiziger/engine/careers.py` (no ID: zero) |
| Work, repeat of a done job | up to 12 ks | Once per 24 game hours, and only up to a purse of 100 ks (F6) | As above | `wages` `careers.repeat_pay`, cap `other` `careers.travel_fund` |
| Emergency work (`werk nood`) | up to 20 ks | Once per 24 game hours (shared with repeats), only while the purse is below 100 ks (F6); at any guild, caravan stop, port or stable | One courier text (3 texts in rotation) | `wages` `careers.recovery_pay`, cap `other` `careers.travel_fund` |
| Quest stages (linked quests, chains, story) | 4 ks – 12 zs; most 10–36 ks; 237 rewards, about 5,550 ks in all | Once | One stage: read one to three sources, give one structured answer | `quests` `<quest>:<stage>` and `quest.*`; paid by `src/taalreiziger/quests/*.py` and `src/taalreiziger/story/*.py` |
| Narrative cases (`case:*`) | 34–53 ks | Once each (12) | A multi-source investigation | `quests` `case:*`; `resources/data/narrative_cases.json` |
| Lessons and task letters | 15–35 ks; the museum dossier 3 zs | Once each | One document task | `quests` `institution_tasks.*`, `regional_tasks.*`, `lesson:dossier` |
| Journey contracts | Caravan contract 11 zs; coastal dispatch 85 ks (*depot*) or 12 zs (*omleiding*) | Once | Choose a service by price and time, pay the fare, travel, hand in | `quests` `foundation.contract.reward`, `coastal_dispatch.*.reward` |
| Class actions | 8 ks each (5) | Once | One optional extra action inside a quest | `quests` `class_action.*`; `src/taalreiziger/engine/class_actions.py` |
| Harbor order (Baldur's Gate) | Cargo value refunded + 20 ks | Once | Order cloth by count and price, deliver | `other` `harbor_order.fee`; `src/taalreiziger/quests/harbor_order.py` |
| Selling goods (`verkoop`) | 0–35 ks per item (buyback, see the rule under Targets) | Yes | One command per lot | `items` `<item>` field `buyback` |
| Found valuable (`oude_munt`, Waterdeep quay) | 35 ks | Once (found once) | `onderzoek`, then sell | `items` `oude_munt` |
| Selling an owned mount | 95 ks | Yes (after buying one) | — | `items` `owned_mount.sale_price` |
| Deposit refund (Adbar lamp loan) | 12 ks back | Once per loan | Net zero | `other` `loan.adbar_lamp_loan.deposit` |
| Bank (*wisselkantoor*) | 1:1, no fee | Yes | Changes coins only, creates no money | No ID (no fee) |

## Money sinks

| Sink | Amount | Needed or optional | Where defined |
|---|---|---|---|
| Food: *appel* 3, *brood* 8; kitchen *groentesoep* 5, *gerstpap* 7 | 3–8 ks | Optional today: hunger has no effect yet, and wild apples are free (spec 05 proposes escalating nudges and a soft sink, no penalty) | `items` `appel`, `brood`, `groentesoep`, `gerstpap` |
| Water | 2 ks | Optional: `vul fles` at a spring or well is free | `items` `water` |
| Light: *fakkel* 6 (6 hours), *lampolie* 8 (48 hours), *lantaarn* 40 | 6–40 ks | Needed in dark rooms and outdoors at night, or wait for daylight | `items` `fakkel`, `lampolie`, `lantaarn` |
| Carrying: *rugzak* 80, *sleutelring* 12 | 12–80 ks | Optional (more capacity) | `items` `rugzak`, `sleutelring` |
| Clothing: *muts* 10, *sjaal* 12, *reisbroek* 24, *wandelschoenen* 28, *reismantel* 36 | 10–36 ks | Optional | `items` (clothing) |
| Harbor cloth: *katoenen doek* 6, *zeildoek* 14 (daily stock 4 and 2) | 6–14 ks | Needed for the harbor order (refunded with it) | `items` `katoenen doek`, `zeildoek` |
| Caravan, ordinary (*gewone*), per route | 25–90 ks; most 25–46; the long routes 78, 85, 90 | Needed to travel between cities (walking is the free, slow alternative where a road exists) | `transport` `road.<stop>.<stop>`; `resources/data/transport/caravans.json`; Waterdeep–Neverwinter `foundation.gewone.price` 40 |
| Caravan, fast (*snelle*) | ordinary fare + 30 ks, about half the hours (at least 12) | Optional | `transport` `caravan.fast_surcharge`; Waterdeep–Neverwinter `foundation.snelle.price` 70 |
| Boat | 38 ks (Waterdeep–Neverwinter), 44 ks (Neverwinter–Luskan) | Needed for the coast routes | `transport` `coastal.*` |
| River ferry (Silverymoon) | 4 ks | Optional (the bridge is free, slower) | `transport` `river_ferry.fare` |
| Hired horse | 72 ks, 76 ks | Optional (faster) | `transport` `riding.*` |
| Relief ride (Silver Marches story) | 0 ks | Free by design | `transport` `marches_ride.journey.price` |
| Owned mount | buy 155 ks; feed 4 ks; stable fee 12 ks | Optional | `items` `owned_mount.buy_price`, `owned_mount.feed_price`; `other` `owned_mount.stable_fee` |
| Specialisation switch | 75 ks | Optional | `other` `advancement.switch_fee` |
| Lamp loan deposit | 12 ks (refunded) | Needed for one Adbar quest | `other` `loan.adbar_lamp_loan.deposit` |
| Lodging | none: `slaap` is free | — | — |
| Bank fees | none | — | — |

Reward perks lower some sinks: the caravan pass gives 25 % off fares (`other` `reward_perks.caravan_discount`), the merchant card 25 % off shop prices (`reward_perks.shop_discount`); a discounted price is never at or below the item's buyback (`src/taalreiziger/engine/reward_perks.py`).

Puzzle parameters in `other` are not money flows: `coastal_dispatch.*.budget` (50, 75), `dock_cart.quote.*` (12, 17, 21) and `dock_cart.budget` (18), `stable_hire.budget` (75), `coast_handoff.budget` (45), `river_ferry.budget` (5), `recovery.notice_threshold` (25, F5), `wallet.maximum`.

## Quest reward tiers

One stage is one answered step: the player reads one to three sources and gives one structured answer. The reward depends on the stage's CEFR level (the quest record's `cefr_target`, or the quest's `LEVEL`); a stage with a mixed level (A2–B1) uses the higher band. The bands below come from the current data (about the 10th to 90th percentile per level), so most rewards already fit; the aim is the value for a new stage.

| Tier | Reward | For a quest that ... |
|---|---|---|
| A1 stage | 7–14 ks, aim 10 | asks for one fact from one short text |
| A2 stage | 10–19 ks, aim 14 | asks the player to compare two or three facts (a time, a price, a place) |
| B1 stage | 16–29 ks, aim 22 | asks the player to combine sources, apply a condition, or produce a short structured answer |
| B2 stage | 20–36 ks, aim 28 | asks for a judgement over several sources (authority, exceptions, register) |
| C1 stage | 24–45 ks, aim 32 | asks for a formal or public text, or a fine distinction |
| Final stage, or a one-stage quest with several sources | up to 1.5 times the top of its band, never above 54 ks | closes a chain of three or more stages, or is a whole quest in one step |
| Narrative case | 34–53 ks, aim 45 | is a multi-source investigation with a reasoned conclusion |
| Journey contract | the fare of the intended service + 45–70 ks | needs a paid journey to complete (net gain 45–70 ks) |
| Guild work (`guild_*`, rank work) | 27, 35, 54 ks by step | is a profession's three-step guild order (a documented exception to the level bands: the middle step pays above B1) |
| Class action | 8 ks | is an optional extra action inside a quest |
| Wage job | 25 ks (30 ks chosen at *vakkracht*) | is a profession job; not tiered by level, because the jobs are the dependable income |

Coin rule for rewards: a one-time reward that is a whole number of tens is paid in silver (20 ks = 2 zs); any other amount, every repeatable reward and every wage stay copper. A proposal that moves a reward onto or off a whole ten also changes its coin and therefore its text; prefer a number that keeps the coin, or name the text change.

## Targets

All targets are in copper value. **Guess** marks a number not yet measured in play; the playtester measures it (copper earned per real minute over a session, and the number of tasks between purchases).

1. **Income per hour of play** (guess): A2 120–200 ks; B1 180–300 ks; B2 and above 250–400 ks. Evidence so far: the caravan contract nets 70 ks in about 3 minutes; a new job pays 25 ks for about one minute but only 15 exist; quest stages pay 17–28 ks for several minutes of reading.
2. **Reward per task**: the tier table above.
3. **Cost in tasks**:
   - A meal (one *brood*) costs at most one A1 stage (≤ 10 ks). Met (8 ks).
   - An ordinary fare between neighbouring cities costs 2–3 A2 stages (25–46 ks). Met.
   - The longest ordinary fare costs at most 4 B1 stages and at most the no-money fund (below). Met (90 ks against a fund of 100 ks since F6).
   - Speed costs about 2 A2 stages extra (fast caravan +30 ks for half the hours). Met.
   - A key item costs at most half an hour of play at the player's level: *rugzak* 80 ks (about 5 A2 stages), *lantaarn* 40 ks; an owned mount (155 ks) about an hour at B1. Met.
   - Each clothing item costs at most 2–3 A2 stages (≤ 36 ks). Met.
4. **Daily upkeep**: food, water and light for one game day of travel cost at most 10 % of what an hour of play earns, and are never needed to finish a quest. Since spec 05 (needs rise with game time everywhere) the rates are hunger 2 and thirst 3 per game hour (lowered from 3 and 4 on 2026-12-03, Marcio, after PT1-1). Expected cost per game day: 8–13 ks awake (apples and water 8 ks, *brood* and water 13 ks; PT1-1 measured 14–21 ks at the old rates), 5–9 ks with 8 h sleep; playtester estimate 5–13 ks. At about 1.5 game days per real hour that is 5–13 % of a 150 ks A2 hour: met with cheap food, just over with *brood* (guess, to be re-measured). Nothing is needed to finish a quest; the 1.5× window after a severe meal applies to everyone. See F8, F12.
5. **Buyback rule**: an item sells back for 25–50 % of its price, rounded down; prepared meals and water sell for 0; trade goods (cloth) may reach 50 %; a large asset (the owned mount, 61 %) may reach about 60 %; a found valuable sells only and is found once. A discounted price is always at least buyback + 1. Met for every item (lowest *lampolie* 25 %, highest the cloths 50 %).
6. **No loops**: no buy-low, sell-high at one place or between places (shops have one price list everywhere); repeatable income is capped (repeats and emergency work stop at 100 ks and wait 24 game hours); a deposit returns exactly what was paid; the bank is 1:1 without a fee. Met (playtests 2026-12-02 and 2026-12-03 found no loop: buying and selling a *brood* loses 5 ks).
7. **Money never blocks learning** (charter §5, binding):
   - A player with 0 ks can always earn, without a quest and without the bank, enough for the longest needed fare: emergency work pays 20 ks per 24 game hours at any guild, caravan stop, port or stable, up to the fund (100 ks). From zero that is 5 shifts plus 4 waits of 24 game hours (`wacht 12` or `slaap`), about 15 commands, which reach 100 ks. Met. The hint to `werk nood` shows at a recovery site when the purse is below 25 ks, the cheapest ordinary fare (`recovery.notice_threshold`, F5).
   - No quest asks for more money than the fund: the highest required payment is a journey contract fare (at most the dispatch budget, 75 ks); the harbor cloth (at most 14 ks) and the lamp deposit (12 ks) are below it. Met. A new quest that needs a payment keeps it at or below the fund.
   - A new job (25 ks) at a workpost is always open while one is left, whatever the purse.
   - The bank is never needed: shops, fares and fees accept any coins and give change.
8. **Total supply**: one-time rewards (about 5,550 ks) plus the start (300 ks) plus new jobs (about 400 ks) are far above what is needed to buy (a few hundred). Not a target yet; see F7.

## Findings and proposals

Checked against `economy.json` and the code at a1e8313. Marcio decided on all of them on 2026-12-03 ("Agreed, follow your suggestions"; `NOTES.md`, Decisions); the status of each is in its row. Where a number changes, the text that prints it changes with it only if the text types it; texts that take the amount as a field follow automatically.

| # | Finding | PROPOSAL | Files to update |
|---|---|---|---|
| F1 | `community_key:door` pays 4 ks for an A2 stage: below the A2 band (10–19) and below half a *brood*. | 12 ks (stays copper). **APPLIED** 2026-12-03 (Marcio's approval). | `resources/data/economy.json` |
| F2 | The 15 `medium:*` stages all pay 23 ks whatever their level (5 at A2, 8 at B1, 2 at B2): the A2 stages pay above their band, the B2 stages at its bottom. | A2 stages (`medium:billing:counts`, `medium:notice:public`, `medium:passage:needs`, `medium:detail:tag`, `medium:access:scope`) 16 ks; B1 stages keep 23 ks; B2 stages (`medium:notice:revision`, `medium:access:confirmation`) 28 ks. `medium.default_reward` stays 23. **APPLIED** 2026-12-03 (Marcio's approval). | `resources/data/economy.json` (texts print the reward as a field) |
| F3 | Some stages pay below their band: B1 `listening_survey:count` 12, `civic_receipt:channel` 14, `exhibition_loan:intake` 14, `waiting_time_study:calculate` 14, `rauvin_access:marker` 15; B2 `civic_receipt:status`, `listening_survey:compare`, `waiting_time_study:check` 18; C1 `waiting_time_study:publish` 22. | B1 ones 16 ks; B2 ones 22 ks; `waiting_time_study:publish` 26 ks. All stay copper. About +40 ks in all. **APPLIED** 2026-12-03 (Marcio's approval). | `resources/data/economy.json` |
| F4 | The caravan contract (11 zs, fare 40 ks) and the coastal dispatch (85 ks with a 38 ks boat; 12 zs with a 70 ks fast caravan) net 47–70 ks for A2–B1 work, above any single stage. | No change: they fit the journey-contract rule (fare + 45–70 ks). | — |
| F5 | `recovery.notice_threshold` is 20 ks, below the cheapest caravan fare (25 ks): a player with 20–24 ks cannot take any caravan and gets no hint to `werk nood`, though emergency work would pay. | 25 ks (the cheapest ordinary road fare; the hint shows below it). **APPLIED** 2026-12-03 (Marcio's approval). | `resources/data/economy.json` |
| F6 | `careers.travel_fund` is 90 ks, exactly the longest ordinary fare (Baldur's Gate–Daggerford): a broke player reaches that fare with nothing left for a meal. | 100 ks (1 gs): the longest fare plus a meal, and a round coin. Repeats and emergency work then stop at 100 ks. **APPLIED** 2026-12-03 (Marcio's approval). | `resources/data/economy.json` (the careers texts print the fund as a field); `tests/test_profession_training.py` (lines 127–132: purse 87, "Beloning: 3", "vult alleen aan tot 90") and `tests/fixtures/content_snapshot.json` (constant `TRAVEL_FUND`, read by `tests/test_content_extraction.py`) hold 90 (engineer) |
| F7 | Money piles up: after the first hours the purse is far larger than anything to buy, so fares and gear stop being choices (charter §5: costs should create choices). | No number now. Options for the owner: (a) accept (money is practice material, not pressure); (b) a later spec for optional sinks that carry Dutch practice (lodging per night, repairs, better gear, gifts); (c) raise fares in the far north and east. Designer's recommendation: (b), after the playtester measures income per hour (target 1). **DECIDED** 2026-12-03: option (b); waits for the income-per-hour playtest. | — |
| F8 | Hunger and thirst have no consequence and rise only in the wilderness, so daily upkeep is zero. | No number now; question for the owner: should needs matter (for example slower walking when hungry), within charter §5 ("choices, not punitive distractions")? **DECIDED** 2026-12-03: no penalty; narrated nudges that escalate when ignored, and eating only at the severe stage makes the need return sooner (a soft sink). Spec `docs/design/05-hunger-and-thirst.md` (draft, awaiting Marcio's approval). | — |
| F9 | New jobs pay 25 ks also at A1, above the A1 band. | No change: a documented exception (the dependable income; 15 jobs only). | — |
| F10 | The emergency work cycles three courier texts; from the fourth shift the player already knows the answer. | No number; content for the writer: more emergency texts, so the floor keeps teaching. Status: writer, in progress. | — |
| F11 | The `used_in` fields in `economy.json` still name the old layout (`game/...`); the files now live under `src/taalreiziger/` and `resources/data/`. | Update the paths with the next `economy.json` change (designer). **APPLIED** 2026-12-03: all 307 `game/...` paths moved to `src/taalreiziger/...` and `resources/data/...`; every path resolves. | `resources/data/economy.json` |
| F12 | Six A2–B1 stages pay below the B1 band (16–29), although a mixed stage uses the higher band (playtest PT1-5): `local_lives:rehearse` 12, `local_lives:leilon_table` 13, `sundabar_table:site` 13, `ordinary:contact` 14, `approaches:pass_on` 15, `marches:lead` 15. | All six 16 ks, the band floor (the F3 rule: a stage below its band goes to the band floor, so the quest keeps its place in the reward ladder and no stage jumps above its neighbours). All stay copper. +20 ks in all. **APPLIED** 2026-12-03 (Marcio's approval: "3. Yes."). | `resources/data/economy.json` |

## Amounts without an economy ID

Marcio accepted these decisions on 2026-12-03 (TODO 7). The five new IDs are in `economy.json` (**APPLIED** 2026-12-03); the engineer makes the code read them and pass them to the texts as fields, and the writer replaces the typed amounts in the texts. Until then `tools/validate_content.py` reports the five as unused amounts.

Rule: an amount needs an ID in `economy.json` when (1) the game pays or charges it, (2) a text compares it with an amount the game pays or charges (a budget or limit next to a real fare or price), or (3) it is a coin rate. An amount that lives only inside a source text and its accepted answers, with no link to a real payment, is puzzle data and may stay in the text. A derived amount (a remainder, a total) has no ID of its own: the code computes it from the IDs and passes it as a field.

| Amount | Where | Decision |
|---|---|---|
| 24 ks, `dock_neighbourhood:scarf` reward (B1) | typed in `src/taalreiziger/quests/dock_neighbourhood.py` and in its text | Economy amount: new ID `dock_neighbourhood:scarf` (section `quests`, `reward` 24, copper, B1 band). Code reads it; text takes the field. ID added 2026-12-03. |
| 25 ks, `rebuilding_yard:priorities` reward (B1) | typed in `src/taalreiziger/quests/rebuilding_yard.py` and in its text | Economy amount: new ID `rebuilding_yard:priorities` (`reward` 25, copper). ID added 2026-12-03. |
| 100 ks = 1 gs, 10 ks = 1 zs | texts that explain coins | Rate: the IDs exist (`coins.goudstuk`, `coins.zilverstuk`); texts take them as fields. |
| "0 koperstukken" for the relief ride | Silver Marches ride text | The ID exists (`marches_ride.journey.price`, 0). The text should say *gratis* rather than print a zero amount; a test ties the word to the fare being 0. |
| dock_cart 18 and 21 | dock_cart texts | IDs exist (`dock_cart.budget`, `dock_cart.quote.haast`); texts take fields. |
| dock_cart 6 and 1 (what is left) | dock_cart plan texts | Derived: budget minus quote, computed in code and passed as fields. No ID. |
| stable_hire 75 ("hoogstens vijfenzeventig koperstukken") | stable_hire source text | Economy parameter (a budget compared with the real horse fare, 72 ks): new ID `stable_hire.budget` 75 (section `other`). Rule: horse fare ≤ budget; the caravans are excluded by the hours. ID added 2026-12-03. |
| coastal_handoff 45 ("Budget: 45 koperstukken") | coastal_handoff source text | Economy parameter (compared with the real boat fare 44 ks and fast caravan): new ID `coast_handoff.budget` 45 (section `other`). Rule: boat fare ≤ budget < fast caravan fare. ID added 2026-12-03. |
| silverymoon_ferry 5 ("maximaal vijf koperstukken") | silverymoon_ferry source text | Economy parameter (compared with the real ferry fare 4 ks): new ID `river_ferry.budget` 5 (section `other`). Rule: ferry fare ≤ budget. ID added 2026-12-03. |
| harbor_second_charge 3 | a source text (an unofficial charge that is never paid) | Puzzle data: may stay in the text. |
| guild_work 50, 44, 8, 46 | supplier offers in a source text | Puzzle data: may stay. |
| regional_tasks 45, 35, 42, 30 | transport offers in a letter | Puzzle data: may stay. |
| professions 16, 20, 80, 48, 140 | job texts (price comparisons and sums) | Puzzle data: may stay; the answers are computed from them. Note: "twee broden samen 16" and "een rugzak kost 80" match today's shop prices by coincidence; if those prices change, the writer renames the item in the job text rather than tying the exercise to the shop. |

## Changing a number

1. Change it here first (the reason and the date), then in `resources/data/economy.json`.
2. Run `python3 tools/economy_report.py` and check the row.
3. If a text types the amount instead of taking it as a field, that text changes in the same commit; the content validator lists typed amounts.
4. A reward that moves onto or off a whole ten changes coin (see the coin rule) and so its text.
5. The playtester checks the change in play against the targets above.

## Coins

- Rates: 1 zilverstuk (zs) = 10 koperstukken (ks); 1 goudstuk (gs) = 100 ks. In `economy.json`: `coins.zilverstuk` 10, `coins.goudstuk` 100 (section `other`). The purse holds coins; every amount is stored and compared in copper value.
- Coin-type rule: an amount with no `coin` is copper. Sinks and parameters (prices, fares, surcharges, fees, fines, deposits, budgets, quotes, thresholds) and all wages (`careers.*_pay`) are copper; repeatable rewards are copper. Percent parameters and `wallet.maximum` have no coin type.
- One-time rewards that are a whole number of silver coins are silver (10 = 1 zs, 20 = 2 zs, ..., 110 = 11 zs, 120 = 12 zs); the starting purse 300 is 3 gs. Exception: if one text compares a silver reward with a copper amount, the reward stays copper and the reason goes in its `note`. Today 29 rewards are silver and none is kept copper under the exception.
- Payment: the purse pays with the fewest coins and gives change (*wisselgeld*). The bank (*wisselkantoor*, Waterdeep first) exchanges 1:1 without a fee, so no `bank.*` ID exists. The bank is never needed for the no-money path. `owned_mount.buy_price` stays 155 ks (copper).
- dock_cart amounts: `dock_cart.quote.afhalen` 12, `dock_cart.quote.bezorgen` 17, `dock_cart.budget` 18, `dock_cart.quote.haast` 21 (afhalen and bezorgen ≤ budget < haast, all below 100; changing one changes texts, remainders and answers together).
