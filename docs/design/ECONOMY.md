# Economy

Owned by the designer. Every price, fare, wage and reward in the game comes from this table; files that hold the numbers (data or code) apply them. The playtester checks the game against it.

## Money sources

| Source | Amount | Repeatable? | Time or effort | Where defined |
|---|---|---|---|---|

## Money sinks

| Sink | Amount | Needed or optional | Where defined |
|---|---|---|---|

## Quest reward tiers

| Tier | Reward | For a quest that ... |
|---|---|---|

## Targets

- Income per hour of play, early and later: <to be set>
- Time to afford key purchases: <to be set>
- No-money recovery: a player with nothing can always earn the cheapest needed fare or meal.
- No loops that create money from nothing (buy low, sell high at the same place; repeatable rewards without cost).

## Coins

Source: `docs/design/03-numbers-and-coins.md` (approved). Status: D1 done; the `coin` field and the purse arrived with E2; the 29 silver rewards are set in `economy.json` (2026-12-02, W3 designer part, one batch by Marcio's choice) and land with the engineer's payment sites and the writer's texts in one commit. No amount changes value; income and time targets are measured in copper value whatever the coins.

- Rates: 1 zilverstuk (zs) = 10 koperstukken (ks); 1 goudstuk (gs) = 100 ks. In `economy.json`: `coins.zilverstuk` 10, `coins.goudstuk` 100 (section `other`).
- Coin-type rule: an amount with no `coin` is copper. Sinks and parameters (prices, fares, surcharges, fees, fines, deposits, budgets, quotes, thresholds) and all wages (`careers.*_pay`) stay copper; repeatable rewards stay copper. Percent parameters and `wallet.maximum` have no coin type.
- One-time rewards that are a whole number of silver coins are silver (10 = 1 zs, 20 = 2, 30 = 3, 40 = 4, 110 = 11, 120 = 12); starting wallet 300 = 3 gs. Exception: if one text compares a silver reward with a copper amount, the reward stays copper and the reason goes in its `note` (D1 check at W3). Amounts in tables are written with their coin (*3 zs*, *8 ks*).
- Payment: the purse pays by the spec 4.3 rule and gives change (*wisselgeld*); the bank (*wisselkantoor*, Waterdeep first) exchanges without a fee, so no `bank.*` ID exists. The bank is never needed for the no-money recovery. `owned_mount.buy_price` stays 155 ks (copper, approved).
- D1 list, final after the rule-5 check (values unchanged; 29 of 29 are silver, none kept copper: every reward is printed by a text with no copper amount to compare with). To silver (29, all one-time quests, now `coin: zilver` with the count in silver coins, e.g. 110 ks = 11 zs): `adbar:entry`, `adbar_kitchen:request`, `adbar_halls:door`, `quest.archive_editing`, `civic_receipt:intake`, `coastal_dispatch.omleiding.reward` (12 zs), `quest.delivery_correction`, `exhibition_loan:permission`, `exhibition_loan:register`, `housing:update`, `housing:access`, `approaches:brother`, `lower_city:notice`, `luskan_apprentice:check`, `neighbourhood_lesson:activity`, `northern_everyday:threshold`, `ordinary:paw`, `rauvin_access:notice`, `reopening_residents:proof`, `routebook:copies`, `study:room`, `stable_hire:offer`, `waiting_time_study:read`, `foundation.contract.reward` (11 zs), `lesson:dossier`, `river_ferry:notice`, `marches:decision`, `marches:felbarr_truth`, `marches:mara_closure`. To gold (1): `new_character.starting_wallet` (3 gs, done). Rule-5 notes: linked quests print the reward alone in `linked_quest.json` `perform_print_5`; `stable_hire:offer` and `foundation.contract.reward` print a copper fare in the same line or text without comparing it to the reward (the writer writes the forms so the two read apart). Repeatable and non-whole-ten rewards stay copper, so most small jobs still pay copper. Everything else copper.
- New IDs: `dock_cart.quote.haast` 21 ks, `dock_cart.budget` 18 ks (with `quote.afhalen` 12 and `quote.bezorgen` 17: afhalen and bezorgen <= budget < haast, all below 100; changing one changes texts, remainders and answers together).
