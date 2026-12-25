# 001 — Record the part genders read from the ROMs

Status: approved (2026-11-15: keep the null fallback, option a; close P1 after regenerating the play-test seed and running IT-8, option a)
Type: fix
Version impact: none on its own: it completes the *Usable Medaparts* entry already under `[Unreleased]` (world stays
`0.1.0`, no bump or tag without the programmer's word). It changes `game_tables.json`, so the data hash changes and
every seed and patch made before it is refused by the new client.

## Goal
Battle Logic counts only the parts that fit Ikki's first (male) Tinpet, using the real genders read from all four
English ROMs. The "genders are not in the world's data yet" warning goes away on the shipped data.
Out of scope: changing the item pool (female parts stay in it), a female starting Tinpet, `analyze_rom.py` itself.

## Reuse
- The list comes from `tools/analyze_rom.py` (`part_genders`), already run read-only on all four ROMs. The four reports
  (key `part_genders`, field `bot_genders`) are identical: 120 entries, 94 `"male"` / 26 `"female"`, table `0x3B825C`,
  model-major order, raw values {0: 376, 1: 104}. References agree: Metabee and Rokusho male, Aquacrown female.
  Source file to paste from:
  `genders_MetabeeUSA.json`.
  Female model IDs (for checking the paste): 1, 7, 8, 11, 20, 21, 22, 25, 49, 50, 51, 56, 57, 58, 69, 70, 71, 72, 75,
  76, 97, 101, 114, 115, 117, 118.
- Loader, validation, item groups, gates, warning and spoiler text already handle a filled `bot_genders`
  (`data_loader.py` 313, 433-440, 594-598; `__init__.py` 103-109, 176-177). No product code changes.
- Existing tests: `test_data.py::test_usable_parts_are_those_of_the_starting_tinpet_gender` and
  `::test_bot_genders_must_name_every_bot_with_a_known_gender`; `test_items.py::TestPartGenders`;
  `test_generation.py::TestBattleLogicCountsOnlyUsableParts` and `::test_spoiler_lists_the_part_requirements`;
  `test/support.py::gendered_data()`; `tools/tests/test_analyze_rom.py::TestPartGenders` (synthetic ROM, unaffected).

## Code layout
- `worlds/medabots_rpg/data/game_tables.json` — `bot_genders`: the 120-entry list; `_bot_genders_comment` reworded.
- `worlds/medabots_rpg/test/support.py` — `gendered_data()` replaced by `genderless_data()` (`bot_genders: null`).
- `worlds/medabots_rpg/test/test_data.py`, `test_items.py`, `test_generation.py` — use shipped data for the gendered
  cases, `genderless_data()` for the null fallback, pin the real list.
- `CHANGELOG.md`, `docs/CALIBRATION_NOTES.md`, `docs/DESIGN.md`, `docs/PLAYTEST.md` — say the genders are recorded.

## Data
`game_tables.json`, key `bot_genders`: `null` → JSON array of 120 strings in bot model order, one string per line
like the `bots` list above it (2-space indent). Copy it programmatically from the report (`json.load(...)
["part_genders"]["bot_genders"]`) rather than by hand. `starting_tinpet_gender` stays `"male"`.
New `_bot_genders_comment` text: "Gender of every bot model ID (all four of its parts share it), from byte 3 of the
ROM's 16-byte part records (part table at 0x3B825C, model-major), read with tools/analyze_rom.py; identical in all four
English ROMs. A Tinpet can only fit parts of its own gender; Ikki's first one is male. null makes every part count as
usable."
Effect: *Usable Medaparts* shrinks from 480 to 376 items; the item name groups (datapackage) change, item IDs do not.
`content_hash` changes.

## Interfaces
None changed. Slot data and patch format unchanged; only the `data_hash` value differs.

## Security and user data
None.

## UI
None. The game page (`worlds/medabots_rpg/docs/en_Medabots RPG.md` line 27-29) and `setup_en.md` line 89 already
describe the gender rule correctly; no edit.

## Steps
1. Write the 120-entry list into `bot_genders` and the new `_bot_genders_comment` (script that loads the report and
   rewrites only that key, keeping the file's formatting; check `git diff` touches only those two keys).
2. `test/support.py`: replace `gendered_data()` with `genderless_data()` (shipped data with
   `raw["game_tables"]["bot_genders"] = None`, docstring "the shipped data with the genders unknown, as before they were
   extracted"). Update imports in `test_data.py`, `test_items.py`, `test_generation.py`.
3. `test_data.py::test_usable_parts_are_those_of_the_starting_tinpet_gender`: loop over `(self.data, genderless_data())`;
   replace the `assertLess(..., 480)` line with `assertEqual(len(item_name_groups(self.data)["Usable Medaparts"]), 376)`
   and `assertEqual(len(item_name_groups(genderless_data())["Usable Medaparts"]), 480)`. Docstring: "Every part while
   the genders are unknown, else only those of the starting Tinpet's gender."
4. `test_data.py`: new `test_shipped_genders_match_the_rom_and_the_play_test` → `bot_genders` has `len(bots)` entries,
   `count("female") == 26`, and by name (`bots.index(...)`) Metabee and Rokusho are `"male"`, Aquacrown `"female"`.
5. `test_items.py::TestPartGenders`: `data = DATA` (the module's existing `get_world_data()` handle), no other change.
6. `test_generation.py::TestBattleLogicCountsOnlyUsableParts`: drop the `setUp` that patches `data` and
   `item_name_groups` (shipped data now has genders); keep both tests. Add
   `test_no_genders_warning` → `with self.assertNoLogs(level="WARNING"): self.world_setup(seed=self.multiworld.seed)`
   (use whatever re-setup call `test_generation_is_deterministic` uses).
7. `test_generation.py::test_spoiler_lists_the_part_requirements`: the new text "male medaparts (they fit Ikki's first
   Tinpet) needed to enter an area" no longer contains the old substring; assert
   `"male medaparts (they fit Ikki's first Tinpet) needed to enter an area"` instead.
8. Keep a null-fallback generation test: in `TestBattleLogicCountsOnlyUsableParts` or a new small class patched with
   `genderless_data()` (the same `mock.patch.object` pattern the old `setUp` used), assert
   `assertLogs(level="WARNING")` contains "genders are not in the world's data" and the spoiler says
   "medaparts needed to enter an area".
9. Run `tools/dev.sh test` and `tools/dev.sh lint`; both green.
10. Docs:
    - `CHANGELOG.md` `[Unreleased]` → `Added`, the *Battle Logic counts only medaparts that fit* bullet: replace "until
      they are filled in, every part counts and generation warns" with "they are now filled in from all four English
      ROMs (94 male and 26 female models), so 376 of the 480 parts count. This changes the data, so seeds and patches
      made before it are refused: generate and patch them again."
    - `docs/CALIBRATION_NOTES.md` line 194-195: replace "The genders themselves are still to be read ... every part
      counts)." with "The genders were then read with `tools/analyze_rom.py` from all four English ROMs: identical, 94
      male and 26 female models, part table at `0x3B825C` in model-major order, matching the references (Metabee and
      Rokusho male, Aquacrown female); they are in `bot_genders`." Add after it: "This changed `game_tables.json`:
      generate and patch seeds again."
    - `docs/DESIGN.md` line 88-89: "while `bot_genders` is unknown every part counts" → "of the 480 parts, 376 count;
      a `null` `bot_genders` would make every part count".
    - `docs/PLAYTEST.md` line 44 P1 status: replace "**Data still missing** ... paste `bot_genders` (CALIBRATION.md,
      Step 0)." with "Genders recorded from all four ROMs." Keep "Then run **IT-8**."
    - `docs/CALIBRATION.md` Step 0 point 4 and `docs/PLAYTEST_RESULTS.md` stay as they are (procedure / history).

## Tests
- Shipped data → `bot_genders` has 120 entries, 26 female; Metabee, Rokusho male; Aquacrown female.
- Shipped data → *Usable Medaparts* has 376 items; `genderless_data()` → 480.
- Standard Battle Logic on shipped data → no WARNING logged about genders; spoiler names male medaparts.
- `genderless_data()` → the warning is logged and the spoiler says "medaparts needed".
- Female parts do not open an area, male ones do; gates sized by usable parts (existing tests, now on shipped data).
- Female part is `useful` under Battle Logic, `progression` under Collect Medaparts (existing).
- Validation still rejects short or unknown gender lists (existing, unchanged).

## Decisions for the programmer
- Keep the `null` fallback (loader accepts `null`, warning, generic spoiler text) now that the data is filled? —
  (a) keep it, tested through `genderless_data()`; (b) make `bot_genders` required and delete the fallback and warning
  (data-format change, removes a path). — Recommend (a): no format change, and the CALIBRATION procedure still relies on it.
- Regenerate the play-test seeds now and run **IT-8** (PLAYTEST.md) before calling P1 closed? — (a) yes, after the
  merge; (b) close P1 on tests alone. — Recommend (a): old Seed A patches are refused by the new client anyway.

## Risks / follow-ups
- Every existing seed and `.apmedabots` patch (including the in-progress play-test Seed A) is refused after this
  (data-hash mismatch in `rom.py` 146 / `client.py` 149): regenerate and repatch before the next play-test session.
- Gate sizes shrink with 376 usable parts; the cap in `rules.py` still keeps them reachable, and IT-8 checks the
  spoiler numbers are no larger than the male parts in the pool.
- `test_generation.py::test_parts_are_progression_while_battle_logic_is_on` picks the first part (Noctobat, male); it
  passes, but would break if the first item were female. Leave as is unless the coder touches it.
