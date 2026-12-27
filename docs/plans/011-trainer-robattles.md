# 011 — Trainer Robattles as checks (plan 010, stage 4)

Status: approved (2026-12-27; D1 b, D2 a, D3 a)
Type: feature
Version impact: minor (`0.6.0`). The new rows change the data hash, so seeds and patches of 0.5.0 are refused (pre-1.0,
so minor, marked **BREAKING** in the changelog). This plan bumps no version and releases nothing; that needs the
programmer's word.

## Goal
With `trainer_robattles` on, winning eight trainer Robattles becomes a check: 4 always reachable, 1 missable and 3
after the ending. Only a win counts. A loss is a game over, as in vanilla. The option stays off by default.
Out of scope: the other 57 clean fights (see D1), changing the random part a won Robattle gives (it stays), any client,
patch-format or slot-data change. IDs from 20209 stay free.

## Facts (measured 2026-12-26, all four original ROMs, identical)
- 200 scripts are pure Robattles (opcode `33`, no reward opcode). 65 set their own event after the last fight, have
  exactly one map object, and no other script writes that event.
- 183 is out: it sets its event value 1 on the first talk, before the fight.
- M5 answered: a win sets the event after the fight. A loss is a game over and the event stays 0 (tested for 63, 324
  and 407). The random part a won Robattle gives is not a script reward and stays.
- 407: the land part of map 42 is reached only by water (the water taxi in chapter 2, the Periscope from chapter 8), so
  it is missable like 20020. Plan 010 calls it persistent; that is wrong.
- 2026-12-27 (found while preparing V2; no change to the design): the three warehouse fights (289, 290, 291) are
  against Rubberobos. After each win the battle engine also gives one Rubberobo Medal (item 0x32), every time, besides
  the random part (measured on the original Metabee USA for all three and on Rokusho USA for 289). The five other
  fights give only the random part. The scripts have no item opcode, so there is nothing to blank and the medal
  stays, exactly like the random part. It is an ordinary collectible that Rubberobo fights give elsewhere too, and
  one is sold in the Medabot Island arcade (script 495).
- Step events are set up when the map is entered. This matters only for test recipes that clear flags by hand: re-enter
  the map after clearing.
- No scripted reward means no `neutralize`. `rom.collect_rewrites` already skips rows without one, and so does
  `analyze_rom.location_scripts` (`neutralized_scripts()` returns `[]`).

## Reuse
- `locations.json` rows with `detect` `event` / `event_value`, `missable`, `requires: "Story Complete"`. The category
  `battle` and its `CATEGORY_OPTIONS` entry (`trainer_robattles`) already exist.
- `progress_type`, `select_locations`, the gate count in `__init__.generate_early` (it already skips after-goal spots).
  No change is needed there.
- Test patterns: `TestOnlyGifts` (one category alone), `MISSABLE_IDS` / `AFTER_ENDING_IDS` in `test/support.py`, and
  the detection tests in `test_effects.py`.
- Nothing new. The only rule change is in `data_loader.validate`.

## Code layout
- `worlds/medabots_rpg/data/locations.json` — 8 rows (below), in their own block after 20062 and before the shop block.
  Add to `_comment`: rows of category `battle` have no `neutralize` (a trainer Robattle has no scripted reward, and the
  random part of a won Robattle stays); 20201-20208 are trainer Robattles.
- `worlds/medabots_rpg/data_loader.py` — `validate`: the neutralize rule (Step 2).
- `worlds/medabots_rpg/options.py` — new `TrainerRobattles` docstring (Step 3). The presets do not change.
- Tests: `test/support.py`, `test/test_data.py`, `test/test_effects.py`, `test/test_generation.py`, `test/test_rom.py`.
- Docs: listed in Step 5.

## Data
Every row has category `battle`, status `verified`, no `neutralize` and no `region` (the map's area is right: chapter 0
for Riverview, chapter 2 for Mt. Odori). Detection is `event` = `{"type": "event", "flag": <script>}`. `value 1` is
`{"type": "event_value", "flag": <script>, "value": 1}`.

| ID | Name | Script | Map | (x,y) | Chapters | Detect | Extra key |
|---|---|---|---|---|---|---|---|
| 20201 | Riverview - School Ground Left Classroom Robattle | 63 | Riverview Public School - Ground Left Classroom | (5,3) | 0-9 | value 1 | none |
| 20202 | Mt. Odori - Left Side Robattle 1 | 324 | Mt. Odori - Left side | (14,19), step | 2-9 | event | none |
| 20203 | Mt. Odori - Left Side Robattle 2 | 326 | Mt. Odori - Left side | (13,24), step | 2-9 | event | none |
| 20204 | Mt. Odori - Left Side Robattle 3 | 328 | Mt. Odori - Left side | (5,23), step | 2-9 | event | none |
| 20205 | Riverview - Docks Warehouse Robattle 1 | 289 | Docks Warehouse | (1,5) | after ending | event | `"requires": "Story Complete"` |
| 20206 | Riverview - Docks Warehouse Robattle 2 | 290 | Docks Warehouse | (5,3) | after ending | event | `"requires": "Story Complete"` |
| 20207 | Riverview - Docks Warehouse Robattle 3 | 291 | Docks Warehouse | (8,1) | after ending | event | `"requires": "Story Complete"` |
| 20208 | Mt. Odori - Up From Old Woman House Robattle | 407 | Mt. Odori - Up from old woman house | (5,1) | 2-9 | value 1 | `"missable": true` |

407 is numbered last so that D1 (a) or D2 (b) leave no gap. Every row gets a `_note` with: who/where, chapters, how
it is detected (done bit after the won fight, or value 1 with no done bit), "a loss is a game over and leaves the event
at 0", "no scripted reward, the random part stays", and the reason for missable or after the ending (20205-20207: the
warehouse sailor, like 20015; 20208: water only, like 20020). Example:

```json
{"id": 20201, "name": "Riverview - School Ground Left Classroom Robattle", "map": "Riverview Public School - Ground Left Classroom", "category": "battle", "status": "verified",
 "_note": "...",
 "script": 63, "detect": {"type": "event_value", "flag": 63, "value": 1}},
```

Effect: 56 verified rows (medal 5, chest 34, boss 4, minigame 2, npc_gift 3, battle 8). 17 are missable and 17 are after
the ending. The default options are unchanged (46 checks, because the option stays off). With the option on and
otherwise default options there are 54. With the story goal, 4 new spots can hold an important item (5 with
`include_missable_locations`).

## Steps
1. Add the rows and the `_comment` text to `locations.json`.
2. `data_loader.py`: add a module constant `CATEGORY_WITHOUT_REWARD = "battle"`. In the location loop of `validate`:
   - a row of that category with `neutralize` → `location {name!r}: a trainer Robattle has no scripted reward, so it must not have 'neutralize'`;
   - a verified row of any other category without `neutralize` → `location {name!r} is verified but has no 'neutralize' entry`.
   Today the second rule is only a test (`test_verified_locations_detect_and_neutralize`). D3 decides whether it moves
   into the loader.
3. `options.py`, `TrainerRobattles` docstring (rendered on the options page):
   "Winning Robattles against some ordinary trainers becomes a check: a classmate in Riverview Public School, three
   trainers on Mt. Odori's left side, one up from the old woman's house (missable, reached only by water) and three in
   the Docks Warehouse (only after the ending). Only a win counts; losing is a game over, as always. The random medapart
   a won Robattle gives stays as it is. Other trainers are not checks."
4. Tests (below).
5. Docs and CHANGELOG:
   - `CHANGELOG.md` `[Unreleased]`: Added (**BREAKING**, data hash: 8 trainer Robattle checks behind
     `trainer_robattles`, 56 in all, 46 with the default options; 17 missable, 17 after the ending; a loss is a game
     over; the random part stays; a YAML or the Chaos preset with the option on now gets these checks). Changed: a
     verified row of category `battle` has no `neutralize`.
   - `README.md` (line 11 and the "Check locations" Status row), `worlds/medabots_rpg/docs/en_Medabots RPG.md`
     (Locations paragraph: the eight fights, win only, game over on a loss, the random part stays, 407 missable, the
     warehouse three after the ending; Status: 56 / 17 / 17), `worlds/medabots_rpg/docs/setup_en.md` troubleshooting
     row "no locations" (it still says gifts have no checks; list the categories that have checks now).
   - `docs/DESIGN.md` Locations (trainer Robattles: no `neutralize`; counts 17/17/56) and G2/G5 (counts; "verified
     entries complete" includes the neutralize rule).
   - `docs/CALIBRATION.md`: the done-criteria line and Step 2.2 (a `battle` row has no `neutralize`; detection after
     the won fight, a loss is a game over), and the counts in "Where things stand".
   - `docs/CALIBRATION_NOTES.md`: new "Seventh pass: stage 4 of plan 010" (the facts above, the V1 table of the 8
     scripts, then V2/V3); update "What is left" item 2 (67 rows, 56 verified).
   - `docs/PLAYTEST.md`: rewrite point 7 (six categories with checks, trainer Robattles 8, opt-in). Add LC-19:
     `trainer_robattles` on; win 20201-20204 in natural play, lose one fight once (game over, nothing sent), and enter
     map 34 without fighting (nothing sent); after the ending win 20205-20207; 20208 in chapter 2 if a save is at hand;
     each sent once, the random part still arrives. Extend LC-14 by 20208.
   - `docs/plans/010-more-checks.md`: under "Stage 4", one line pointing to this plan.
6. V2 (BizHawk): on the patched ROM of each of the four versions (build of this branch), first confirm
   that `analyze_rom.py --scripts 63,289,290,291,324,326,328,407` gives the same result on the patched and the
   original ROM (the patch does not touch these scripts). Then start each of the 8 scripts by number, with its event
   cleared first (and the map re-entered for the step triggers 324, 326 and 328). A win sets the detected flag or value
   and gives the random part. Lose one fight per detection kind (63 and 324): game over, event 0.
7. V3 (client connected, Metabee USA): LC-19 by hand. Results into CALIBRATION_NOTES and
   PLAYTEST_RESULTS.
8. Run `tools/dev.sh test`, `tools/dev.sh lint` and `tools/dev.sh build`.

## Tests
- `support.py`: `MISSABLE_IDS` adds 20208 (17). `AFTER_ENDING_IDS` adds 20205-20207 (17). New
  `TRAINER_ROBATTLE_IDS = frozenset(range(20201, 20209))`.
- `test_data.py`:
  - per category adds `"battle": 8`; missable count 17; update the docstrings of the missable and after-ending tests;
  - pin 20201 and 20208 by name in `test_permanent_ids_do_not_change`;
  - new `test_trainer_robattles_are_detected_by_their_own_event_and_blank_nothing`: exact `detect` per row (value 1
    for 63 and 407, event for the rest), `script` equals the flag, `neutralize is None`, category `battle`, and the
    battle IDs are exactly `TRAINER_ROBATTLE_IDS`;
  - `test_verified_locations_detect_and_neutralize`: battle rows must have no `neutralize`, every other verified row
    must have one;
  - `test_an_event_detection_names_the_script_that_sets_the_flag`: for a battle row compare with `loc.script` (today
    it would fail on `loc.neutralize["scripts"]` with `None`);
  - validation cases (if D3 = a): a verified non-battle row without `neutralize` is rejected; a battle row with
    `neutralize` is rejected; a verified battle row without one loads (the shipped data).
- `test_effects.py`: 63 at done bit only → nothing; value 1 → 20201. 324 done → 20202. 407 value 1 → 20208.
- `test_rom.py`: `collect_rewrites` over the shipped data contains none of 63, 289-291, 324, 326, 328, 407. A
  location without `neutralize` adds no rewrite.
- `test_generation.py`:
  - `TestMissableSpotsHoldFiller`: `(17, 17)`;
  - `TestSpotsAfterTheEnding.test_with_the_default_options_…`: subtract `TRAINER_ROBATTLE_IDS` from both expected sets
    (the option is off by default);
  - new `TestOnlyTrainerRobattles(AccessibilityMixin, MedabotsTestBase)`, options `{**NO_LOCATIONS, "trainer_robattles": True}`:
    eight spots by name; by default exactly 20205-20208 excluded; fills and is beatable for seeds 1-3; with
    `include_missable_locations` 20208 is open, 20205-20207 still excluded, and it fills; with
    `goal: collect_medaparts, goal_part_count: 8` the warehouse three are open, the goal is lowered to 7 (missable
    closed), and it fills and is beatable;
  - new `TestChaosPreset`: 56 locations, all open, `pool.goal_part_count == 55` (0.5.0: 48 and 47; the Spreader takes
    one slot);
  - `TestDefaults.test_one_item_per_location` keeps 46, which pins the unchanged default.
  - `TestEveryCategorySelectionFills` and `TestGateSizes` already loop over `CATEGORY_OPTIONS`. They now run real fills
    for battle-only selections, with missable spots closed and open.

## Decisions for the programmer
- **D1 Scope.** (a) Only the 4 always-reachable fights (20201-20204): 52 checks, nothing missable or after the ending.
  (b) All 8 (adds the warehouse three after the ending and 407 as missable): 56 checks. (c) Also the measured-but-not-won
  chapter-limited fights (79, 100, 111, 452-454, 462, 477, 974, 975, 1584, 1731, 1800). Each would need its way
  walked, its region rule and missable or after-ending status, so it needs another measured amendment, and most would
  be filler-only. **Recommended: b.**
- **D2 407.** (a) Row 20208, `missable` (as 20020 and 20061 on the same water-only access). (b) Leave it out and keep
  ID 20208 unused. **Recommended: a.**
- **D3 Data rule (data format).** A verified row without `neutralize` is allowed only in category `battle`, and a
  `battle` row must have none. (a) Enforce both in `data_loader.validate` (load error, part of G2) and test them.
  (b) Enforce them in tests on the shipped data only, so the loader stays as lenient as today. **Recommended: a.** A
  forgotten `neutralize` would otherwise ship a check that also hands out its vanilla reward.

## Risks / follow-ups
- Every 0.5.0 seed and patch is refused (data hash), also for players who leave the option off.
- A YAML of 0.5.0 that set `trainer_robattles: true` (the Chaos preset does) gets 8 more checks. Chaos's medapart goal
  of 80 is lowered to 55 instead of 47.
- A loss is a game over, so a player loses progress since the last save. This is vanilla behaviour, documented in the
  option and the game page.
- V3 covers Metabee USA only; the other versions rest on V2 and on the scripts being identical in all four ROMs.
- `TestEveryCategorySelectionFills` gets somewhat slower (more real fills).
