# 003 — The Ninja Park prize: only a finished tour, and only filler when the story is the goal

Status: implemented (fix/ninja-park-check); approved (2026-12-25: all four decisions as recommended: generic `all`, a1 filler only, keep `verified`, order (i))
Type: fix
Version impact: none. A fix under `[Unreleased]`; the world stays `0.1.0` (no bump or tag without the programmer's
word). `locations.json` changes, so `content_hash` changes: the client blocks old seeds on connect (`client.py`
`_check_slot_data`) and the patcher refuses old patches (`rom.py` `verify_rom`). Plans 001 and 002 do the same, so the
play-test seed is regenerated once for all three.

## Goal
Fixes D3 (`docs/PLAYTEST_RESULTS.md`, seventh run). Location 20013 "Ninja Park - Hide & Seek House Tour Prize" is sent
only once a tour is finished, not when the ending's script 157 marks event 1971 done. With the Story Complete goal the
location can only hold filler, because the park exists only after the ending. With the collection goals it can still
hold anything, and logic says outright that it comes after the ending.
Out of scope:
- Location 20001 (event 230, Nae's medal), which story scripts 132, 157, 208, 227, 229 also mark done. A player who
  skips it gets the check later in the story; leave that as it is.
- Reordering the region chain (Fort Fiyun and Castle revisits, the real place of the ending).
- The LC-1 lost-medals finding, the souvenir shop (20109, absent) and any client plumbing change.

## Reuse
- Detection: `effects.Snapshot.detected` and `data_loader.detect_problems` already handle `event`, `event_value`,
  `flag`, `byte_at_least`. The plan adds one combining type, `all`, which reuses them for each part. It is the smallest
  extension that can express "2018 and 1971 done" without a special-purpose type, and `goal_detect` can use it too
  without extra code.
- Filler only: `locations.progress_type` → `LocationProgressType.EXCLUDED` already feeds `filler_only_slots` in
  `items.build_item_pool` (via `__init__.generate_early`) and `regions.create_regions`. Nothing new is needed there.
- "After the ending": `locations.json` `requires` (validated by `rule_problems`, which already accepts the goal event
  name, `data_loader.validate`; compiled in `regions.py`). The goal event is the last area's `clear_event`
  (`_parse_areas`), placed in the Ninja Park region.
- `data_loader.items_always_required(expr)` from plan 002 (branch `fix/lc5-spreader`) decides whether a location always
  needs the goal event. The plan assumes 002 is merged first (decision 4).
- Tests: `TestCalibratedShapes.set_event` / `field_memory` (test_effects.py), `TestValidation.assertRejected`
  (test_data.py), the `distribute_items_restrictive` pattern of 002's `test_the_spreader_never_locks_itself`
  (test_generation.py).
- New: the field `LocationDef.after_goal` (bool, derived at load). `progress_type(location, options)` has no access to the
  goal event's name, and changing its signature would break 002's mocks (`lambda loc, options: ...` in
  `TestRequiredItemWithNoRoom`, `TestExcludedLocationsRequireNothing`).

## Code layout
- `worlds/medabots_rpg/effects.py` — `Snapshot.detected`: the `all` type.
- `worlds/medabots_rpg/data_loader.py` — `detect_problems`: validates `all`; `LocationDef.after_goal`; `_build_locations`
  fills it in.
- `worlds/medabots_rpg/locations.py` — `progress_type`: EXCLUDED for `after_goal` with the story goal.
- `worlds/medabots_rpg/data/locations.json` — 20013 `detect`, `requires`, `_note`; top-level `_comment`.
- `worlds/medabots_rpg/test/test_effects.py`, `test_data.py`, `test_generation.py` — tests below.
- `CHANGELOG.md`, `docs/DESIGN.md`, `docs/CALIBRATION_NOTES.md`, `docs/PLAYTEST.md`, `docs/PLAYTEST_RESULTS.md`,
  `worlds/medabots_rpg/docs/en_Medabots RPG.md` — docs.
- No change: `client.py` (it hands every location's `detect` to `effects`; `game_flags` is already read whole),
  `regions.py`, `items.py`, `__init__.py`, `regions.json`, `tools/`.

## Data
`locations.json`, entry 20013 (with decision 1 = `all` and decision 2 = a1):
- `"detect": {"type": "all", "of": [{"type": "event", "flag": 2018}, {"type": "event", "flag": 1971}]}`
- add `"requires": "Story Complete"` after `"status"`.
- `_note` → "Handed out outside the house (script 1971): $5 to $200 by result, plus Repair Spring (Spitfire) for the
  best one. Starting the tour (script 2018) clears event 1971 and then sets 2018; the ending's script 157 marks 1971
  done but not 2018, so only both done mean a finished tour. Every object of the park's main map exists in chapter 9
  only, after the ending, hence the requirement."
- `status` stays `verified` (decision 3).

`_comment`: after the `event_value` example add `{\"type\": \"all\", \"of\": [...]} = every listed detection holds`; at
the end add "'requires' is a rule expression (see rules.py). A location that always requires the goal event ('Story
Complete') exists only after the ending and holds only filler when Story Complete is the goal."

## Interfaces
- `Snapshot.detected(detect)`: new branch before `return False`:
  `if kind == "all": return all(self.detected(part) for part in detect["of"])`.
- `detect_problems(detect, memory_map, where)`: new branch for `kind == "all"`:
  - `of = detect.get("of")`; if it is not a non-empty `list` whose entries are all `Mapping` →
    `[f"{where}: an 'all' detection needs a non-empty list 'of' of detections"]`.
  - otherwise return the problems of every part:
    `[p for i, part in enumerate(of, 1) for p in detect_problems(part, memory_map, f"{where}, part {i}")]`.
  - extend the docstring by "or ``all`` (every detection in ``of`` holds)".
- `LocationDef.after_goal: bool = False`, placed after `missable`, docstring: "Always requires the goal event: the spot
  exists only after the ending, so with the story goal it may only hold filler."
- `_build_locations`: `after_goal=areas[-1].clear_event in items_always_required(entry.get("requires"))` (the last
  area's `clear_event` is the goal event, `_parse_areas`).
- `progress_type(location, options)`, signature unchanged. First check:
  `if location.after_goal and options.goal.value == options.goal.option_story_complete: return LocationProgressType.EXCLUDED`,
  then the existing missable rule. Update its docstring: "Missable locations, and with the story goal those after it,
  may only hold filler …".

How it fits the logic (no change needed beyond the data):
- Ninja Park is the last area, and its "Clear Ninja Park" event location holds the goal event itself. So
  `Has("Story Complete")` holds exactly when Ninja Park is reachable (Kodine Cleared plus the largest Battle Logic
  gate). The new `requires` adds no restriction today. It states the truth, drives `after_goal`, and stays right if the
  chain is ever reordered.
- Story goal: the location still exists (it is reachable once the goal is, so `accessibility: full` is satisfied) and
  is EXCLUDED, so `generate_early` counts it in `filler_only_slots`. Gates: `part_gate_thresholds` only counts earlier
  areas' locations, so Ninja Park's own location changes no cap. The usable parts in the pool may drop by one (one more
  pouch), so thresholds can move by about one part.
- Collection goals: DEFAULT; it may hold goal items. Logic puts it after the story event, which those goals also reach
  in the chain. 002's `required_items` ignores it: "Story Complete" is not in `item_by_name`.

## Steps
1. Branch per decision 4 (recommended: `fix/ninja-park-check` from `claude/gallant-mayer-8bc6s9` after 001 and 002 are
   merged).
2. `effects.py`: the `all` branch in `Snapshot.detected`.
3. `data_loader.py`: `all` in `detect_problems`; `LocationDef.after_goal`; `_build_locations`.
4. `locations.py`: `progress_type`.
5. `locations.json`: 20013 and `_comment` as under Data.
6. Tests below; run `tools/dev.sh test` and `tools/dev.sh lint` until both pass.
7. Docs below.
8. BizHawk check (Verification) by the programmer or tester; record it in `PLAYTEST_RESULTS.md`.

## Tests
`test_effects.py`, `TestCalibratedShapes` (`shaped_data` keeps shipped `detect` entries, so 20013 uses the real one):
- `test_the_ninja_park_prize_needs_a_finished_tour`: `wanted = {20013}`, `field_memory()`.
  - `set_event(1971)` only (the state script 157 leaves) → `set()`.
  - `set_event(1971, done=False)`, `set_event(2018)` (tour under way) → `set()`.
  - `set_event(1971)` with 2018 done (tour finished) → `{20013}`.
  - a neighbour in the same byte: `set_event(1970)` and `set_event(2019)` without 1971/2018 → `set()`. 1970 shares
    1971's byte and 2019 shares 2018's.
- `test_all_detection_needs_every_part`: direct `Snapshot.detected` on
  `{"type": "all", "of": [{"type": "event", "flag": 1608}, {"type": "event_value", "flag": 606, "value": 1}]}` → False
  with neither, False with one, True with both.
- Sent only once: already covered by `test_client.test_a_new_location_is_reported_exactly_once` (the client subtracts
  `locations_checked`); no new client test.

`test_data.py`:
- `TestShippedData.test_the_ninja_park_prize_waits_for_a_finished_tour`: 20013's `detect` equals the dict under Data,
  `requires == "Story Complete"`, `after_goal` True; every other location has `after_goal` False.
- `TestValidation`:
  - `test_all_detection_needs_parts`: location 0 `detect = {"type": "all", "of": []}` → rejected, "an 'all' detection
    needs a non-empty list"; the same for `"of": "x"` and for no `of`.
  - `test_all_detection_checks_each_part`: `{"type": "all", "of": [{"type": "event", "flag": 1}, {"type": "event",
    "flag": 5000}]}` → rejected, "part 2: an 'event' detection needs an event 'flag'".
  - `test_after_goal_follows_the_requirement`: location 0 `requires = {"all": ["Story Complete", "Riverview Cleared"]}`
    → loads, `after_goal` True; `{"any": ["Story Complete", "Riverview Cleared"]}` → False.

`test_generation.py` (`NINJA = "Ninja Park - Hide & Seek House Tour Prize"`):
- `TestLocationProgressTypes.test_after_the_goal_only_filler_with_the_story_goal`:
  `after = dataclasses.replace(locations[0], after_goal=True)`. `make_options()` → EXCLUDED; `goal="collect_medals"` and
  `goal="collect_medaparts"` → DEFAULT; `make_options(include_missable_locations=True)` with
  `replace(..., after_goal=True, missable=True)` → still EXCLUDED.
- New `TestNinjaParkWithStoryGoal(MedabotsTestBase)`, `options = {**MedabotsTestBase.options, **ALL_LOCATIONS}`:
  - `test_the_prize_exists_but_only_holds_filler`: the location exists with `progress_type` EXCLUDED; for
    `seed in range(3)`: `world_setup(seed=seed)`, `distribute_items_restrictive(self.multiworld)`, placed item is not
    `advancement` and not `useful`.
  - `test_the_pool_has_filler_for_it`: money pouches plus traps in `self.world.pool.item_names` ≥ the number of the
    world's EXCLUDED locations (≥ 1).
- `TestCollectMedalsGoal` and `TestCollectPartsGoal` (both use `ALL_LOCATIONS`), one test each:
  `test_the_ninja_park_prize_may_hold_anything`: the location exists with `progress_type` DEFAULT.
- The AP standard suite of every class keeps covering beatability and reachability for each goal.

## Docs
- `CHANGELOG.md` `[Unreleased]` → `### Fixed`: "- **The Ninja Park prize waits for a finished tour.** The ending's
  script 157 marks the prize's event done, so the check was sent on waking up after the ending (found in the
  play-test). It is now sent only once the hide-and-seek tour is finished, whatever the result (new detection type
  `all`, here events 2018 and 1971). The park exists only after the ending, so the location now requires Story Complete
  and holds only filler when that is the goal. This changes the data, so seeds and patches made before it are refused:
  generate and patch them again."
- `docs/DESIGN.md` §3 Locations, after "Locations flagged `missable` …": "A location that always requires the goal
  event exists only after the ending (the Ninja Park prize) and holds only filler when Story Complete is the goal." §4
  G5 row: "Missable spots, and spots after the story goal, never hold progression."
- `docs/CALIBRATION_NOTES.md` 20013 row: Script "1971 (Main Area; tour started by 2018)", Detect "events 2018 and 1971
  (a finished tour)", Status "verified; the ending's script 157 also marks 1971 done, hence 2018 as well (D3)".
- `docs/PLAYTEST.md` LC-9: What to do "After the ending (chapter 9), start the tour and finish it."; Specific points
  "Nothing sent on waking up in Ikki's room after the ending or when the tour starts; sent once at the end whatever the
  result; neither money nor Repair Spring received." DG-11: "Ninja Park hide and seek (after the ending)".
- `docs/PLAYTEST_RESULTS.md` D3: append "Fixed by plan 003: …" with the Verification result (only once that file's
  uncommitted edits are committed, see decision 4).
- `worlds/medabots_rpg/docs/en_Medabots RPG.md` Locations paragraph: "The Ninja Park prize only exists after the
  ending; with Story Complete it only holds filler."

## Verification (BizHawk, Metabee USA, kit `metabeecal`)
1. Regenerate the play-test seed with `shuffle_minigame_prizes: true` (old seeds are refused). Patch it, start a fresh
   server, then load savestate `kodine` into the new ROM.
2. Start script 157: chapter 9, event 1971 done, 2018 not done → nothing sent.
3. Same state, start script 2018 → 1971 cleared, 2018 done, nothing sent. Then start script 1971 → `Ninja Park - Hide &
   Seek House Tour Prize` sent once, no money, no Repair Spring. If 2018 cannot run outside the park, stop and ask
   rather than editing flags.
4. Spoiler of a Story Complete seed: 20013 holds a money pouch or a trap.
5. The full LC-9 pass (natural tour after a played ending) stays open in the play-test.

## Decisions for the programmer
1. Detection format for "2018 and 1971 done" (a data-format change). (a) a generic `{"type": "all", "of": [...]}`
   that combines existing types; (b) an optional extra key on `event`, e.g. `{"type": "event", "flag": 1971,
   "after": 2018}`; (c) a special type `event_pair`. **Recommend (a)**: one recursive branch in two functions, reuses
   every existing type, works for `goal_detect` as well.
2. 20013 with the story goal. (a1) `requires: "Story Complete"` on 20013, from which `after_goal` is derived, and
   EXCLUDED (filler only) with the story goal; (a2) the same EXCLUDED rule driven by a new explicit JSON key
   `after_goal: true` (like `missable`), `requires` optional; (b) do not create the location with the story goal (the
   location filter in `select_locations` needs the goal; the patch then keeps the vanilla prize and the pool shrinks by
   one; `TestEveryLocationCategory` expectations change); (c) no change, only docs: another player's progression can
   be locked behind this player's post-goal content. **Recommend (a1)**: no new key, logic and filler-only cannot
   disagree, the location ID stays active for trackers and post-ending play, and it reuses the existing EXCLUDED path.
3. 20013's `status` after the detection change. (a) keep `verified`: both events come from the ROM scripts in all
   four versions, Verification steps 2 and 3 confirm it in BizHawk, and the natural LC-9 stays a play-test item;
   (b) back to `candidate` until LC-9 passes in natural play. That makes the whole world unverified, and every seed
   then needs `allow_unverified_build`. **Recommend (a)**, provided Verification step 3 passes.
4. Branch and order. Plan 001 (`fix/record-part-genders`, uncommitted, holds D3's text in `PLAYTEST_RESULTS.md`) and
   002 (`fix/lc5-spreader`, 00755de, not merged) touch the same files: `data_loader.py`, `locations.json`,
   `__init__.py`, `test_data.py`, `test_generation.py`, `CHANGELOG.md`, `DESIGN.md`, `CALIBRATION_NOTES.md`,
   `PLAYTEST.md`. 003 uses 002's `items_always_required`. (i) commit 001 with the play-test records, merge 001 then
   002 into `claude/gallant-mayer-8bc6s9`, branch `fix/ninja-park-check` from it, regenerate the play-test seed once
   after 003; (ii) branch from `fix/lc5-spreader` now and leave `PLAYTEST_RESULTS.md` alone until 001's edits are
   committed; (iii) branch from main before 002. Then `after_goal` becomes `entry.get("requires") ==
   areas[-1].clear_event`, and 002 switches to its helper on merge. **Recommend (i).**

## Risks / follow-ups
- Every existing seed and patch is refused after this (data hash). Regenerate before the next play-test, together with
  001 and 002.
- Loading the `kodine` savestate into a newly patched ROM has not been tried. If BizHawk refuses it, the Verification
  needs a fresh route to Kodine Kingdom.
- Positive detection is confirmed only by starting the scripts (step 3), not by a natural tour. A natural tour that
  sets 2018 and 1971 in some other way than the ROM reading says would show up in LC-9.
- With the story goal the player still loses the vanilla prize ($5 to $200, Repair Spring) to a filler item. That is
  harmless, and with option (b) of decision 2 the vanilla prize would be kept.
