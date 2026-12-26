# 004 — Repair the Ninja Park warehouse, so location 20013 can be reached

Status: implemented (fix/ninja-park-warehouse), BizHawk check passed; approved (2026-12-26: all three decisions as recommended: (a) `bug_fixes` section, (a) always, (a) rename to "Ninja Park - Warehouse Rubberobo Chase Reward")
Type: fix
Version impact: none. This is a fix under `[Unreleased]`, and the world stays `0.1.0` (no bump or tag without the
programmer's word). `rom_versions.json` changes, and `locations.json` too if decision 3 is (a) or (b). Either way
`content_hash` changes, so the client blocks existing seeds on connect (`client.py` `_check_slot_data`) and the
patcher refuses existing patches (`rom.py` `_load_meta` refuses them first because of the format bump to 3, and
`verify_rom` would refuse them because of the data hash). The play-test seed has to be generated again.

## Goal
Fixes D4 (`docs/PLAYTEST_RESULTS.md`, eighth run). In the English releases nothing starts script 1964, so the Rubberobo
in front of the Ninja Park warehouse never leaves and location 20013 cannot be reached. When it applies a patch, the
patcher now points that Rubberobo's object record at script 1964 (`03 06 AB 47 …` → `03 06 AC 47 …`). Examining him
then starts the missing scene and the warehouse opens. If the ROM does not hold the expected bytes exactly once, the
patch stops with a clear message.
Out of scope:
- The souvenir shop location 20109 (stays `absent`).
- The Plate Beam door (shortcut 1 of the eighth run): not a defect, the part's owner is a random encounter there.
- The story and region order (`regions.json`).
- All other game bugs. The mechanism is generic, but this plan adds only the one fix.
- Releasing, version bump, tag.
- Changing 20013's category (`minigame`, switched on by `shuffle_minigame_prizes`), even if it is renamed.

## Reuse
- Patch pipeline in `rom.py`: the meta file written by `write_patch` and read by `_load_meta`, the
  `MedabotsRPGPatchExtension` procedure steps, and the `RomError` messages ("This ROM differs from the one the world
  was built for, so the patch was stopped before it could damage the game."). The fix follows the script rewrites
  exactly: `collect_rewrites` → meta `rewrites` → `apply_script_rewrites`. Here that becomes `collect_bug_fixes` → meta
  `bug_fixes` → `apply_bug_fixes`.
- Data: `rom_versions.json` already holds byte patterns that locate data in all four ROMs (`signatures`, parsed in
  `data_loader._parse_rom`, where the loop skips `_comment` strings with `isinstance(sig, dict)`). The fix patterns go
  next to them in a new section of the same file. There is no new data file, so `DATA_FILES` stays the same.
- `content_hash` already covers `rom_versions.json`, so old seeds and patches are refused without new code.
- Tests: `test_rom.apply_patch`, `support.build_rom`, `support.raw_data`, `TestValidation.assertRejected`/`load`
  (test_data.py), and `test_generation.test_patch_file_is_written`.
- New: the dataclass `BugFix` and the field `RomInfo.bug_fixes`. Nothing existing can describe "replace these bytes
  where they occur once". A `Signature` only finds patterns. A script rewrite only blanks opcodes inside a script, and
  an object record is not a script.
- Naming: the word "repair" is already taken in `effects.py` (repairing the inventory after an older save is loaded).
  So the code says "bug fix" everywhere.

## Code layout
- `worlds/medabots_rpg/data/rom_versions.json`: the new `bug_fixes` section, plus one sentence in the top `_comment`.
- `worlds/medabots_rpg/data_loader.py`: `BugFix`, `RomInfo.bug_fixes`, parsing in `_parse_rom`, the helper `_hex`,
  and checks in `validate`.
- `worlds/medabots_rpg/rom.py`: `collect_bug_fixes`, meta key `bug_fixes`, `PATCH_FORMAT = 3`, the procedure step
  `apply_bug_fixes`, and the module docstring.
- `worlds/medabots_rpg/data/locations.json`: the 20013 `_note`, plus `name` if decision 3 is (a) or (b).
- `worlds/medabots_rpg/test/support.py`: `build_rom` writes the original record of every shipped bug fix.
- `worlds/medabots_rpg/test/test_rom.py`, `test_data.py`, `test_generation.py`: the tests below.
- `CHANGELOG.md`, `docs/DESIGN.md`, `docs/CALIBRATION_NOTES.md`, `docs/PLAYTEST.md`, `docs/PLAYTEST_RESULTS.md`,
  `worlds/medabots_rpg/docs/en_Medabots RPG.md`: the docs.
- No change: `client.py`, `effects.py`, `locations.py`, `regions.py`, `items.py`, `__init__.py` (`write_patch` keeps
  its signature), `rom_scripts.py`, `rom_info.py`, `tools/`.

## Data
`rom_versions.json`, a new top-level key after `signatures`. It is built like `signatures`: a `_comment` string plus
one object per fix.

```json
"bug_fixes": {
  "_comment": "Bugs of the English releases that every patch repairs. 'find' must occur exactly once in the ROM, otherwise patching stops; 'replace' has the same length and is written in its place.",
  "ninja_park_warehouse": {
    "_note": "Object record of the Rubberobo at (3,6) in map 173 (Ninja Park - Main Area): x, y, u16 0x4000 | script 1963, u16 graphics, u16 chapter mask 0x0200 (chapter 9). Script 1963 only ends, and no object record names script 1964 (the Rubberobo runs into the warehouse, events 1963 and 1964 done), so the warehouse job (location 20013) cannot be reached (play-test D4). Naming script 1964 lets him start it when examined. Found once in each ROM: Metabee EU 0x482C34, Metabee US 0x483180, Rokusho EU 0x482C54, Rokusho US 0x4831A0.",
    "find": "0306AB4710100002",
    "replace": "0306AC4710100002"
  }
}
```

Add this sentence to the end of the top-level `_comment`: "'bug_fixes' are byte patterns the patch replaces to
repair bugs of the English releases (measured in all four ROMs)."

Decision 1 sets this format (recommended: (a)). Decision 2 sets whether the fix always applies (recommended: always).
With option 2(b), see the variant under Interfaces.

`locations.json`, entry 20013: append to `_note`: " Only reachable with the warehouse bug fix ('ninja_park_warehouse'
in rom_versions.json): in the English releases nothing starts script 1964, so the Rubberobo never leaves the warehouse
door." If decision 3 is (a), change `name` to `"Ninja Park - Warehouse Rubberobo Chase Reward"`. Also replace "the
tour"/"Starting the tour" in the `_note` with "the job"/"Starting the job", because "Hide & Seek House Tour" is the
contest inside the Ninja House. `id`, `detect`, `requires`, `neutralize`, `status` (`verified`) and `category` stay the
same.

## Interfaces
`data_loader.py`
- New, placed after `Signature`:
  ```python
  @dataclass(frozen=True)
  class BugFix:
      """Bytes the patch replaces to repair a bug of the English releases; ``pattern`` must occur exactly once."""
      pattern: bytes
      replacement: bytes
  ```
- `RomInfo.bug_fixes: Mapping[str, BugFix]`, the last field, with no default (only `_parse_rom` builds `RomInfo`).
- `_hex(value: Any, what: str) -> bytes`: `bytes.fromhex(value)`. On `TypeError`/`ValueError` it raises
  `DataError(f"{what}: expected a hex string, got {value!r}")`. Place it next to `_int`. Only the bug fixes use it;
  `signatures` stays as it is.
- `_parse_rom`: `bug_fixes = {name: BugFix(_hex(fix.get("find"), f"bug_fixes.{name}.find"),
  _hex(fix.get("replace"), f"bug_fixes.{name}.replace")) for name, fix in raw.get("bug_fixes", {}).items() if
  isinstance(fix, dict)}`, then pass it to `RomInfo`.
- `validate`, in the "ROM versions" block, for each `name, fix` in `data.rom.bug_fixes.items()`:
  - `not fix.pattern or len(fix.pattern) != len(fix.replacement)` →
    `f"bug fix {name!r}: 'find' and 'replace' must be non-empty and of the same length"`
  - otherwise, `fix.pattern == fix.replacement` → `f"bug fix {name!r}: 'replace' changes nothing"`

`rom.py`
- `PATCH_FORMAT = 3`. The meta gains a required key.
- `collect_bug_fixes(info: RomInfo) -> list[dict[str, str]]`:
  `[{"name": name, "find": fix.pattern.hex().upper(), "replace": fix.replacement.hex().upper()} for name, fix in
  info.bug_fixes.items()]`. Docstring: "Every bug fix of the data; each patch repairs all of them."
- `write_patch`: meta gets `"bug_fixes": collect_bug_fixes(data.rom)` after `"rewrites"`.
- `MedabotsRPGPatchExtension.apply_bug_fixes(caller, rom: bytes, meta_file: str) -> bytes`:
  - `meta = _load_meta(caller, meta_file)`, `patched = bytearray(rom)`.
  - For each entry: `pattern, replacement = bytes.fromhex(entry["find"]), bytes.fromhex(entry["replace"])`,
    `first = patched.find(pattern)`.
    - `first < 0` → `RomError(f"The bytes that bug fix {entry['name']!r} repairs were not found. This ROM differs from
      the one the world was built for, so the patch was stopped before it could damage the game. Use a clean,
      unmodified ROM.")`
    - `patched.find(pattern, first + 1) >= 0` → `RomError(f"The bytes that bug fix {entry['name']!r} repairs occur more
      than once. This ROM differs from the one the world was built for, so the patch was stopped before it could damage
      the game.")`
    - otherwise `patched[first:first + len(pattern)] = replacement`.
  - Return `bytes(patched)`.
  - A ROM that already holds the replacement (fixed by another tool) is refused through the "not found" message. This
    matches the existing rule that only clean ROMs are patched.
- `procedure`: insert `("apply_bug_fixes", [META_FILE])` between `apply_script_rewrites` and `apply_tokens`.
- Module docstring: add step 3 "``apply_bug_fixes``: repair bugs of the English releases by replacing byte patterns
  that must occur exactly once (for example the Ninja Park warehouse)". The identity block becomes step 4.

Variant, only if decision 2 is (b), "only when 20013 is active": `LocationDef.bug_fixes: tuple[str, ...] = ()`, read
from a new location key `"bug_fixes": ["ninja_park_warehouse"]` on 20013. `validate` rejects a name that is not in
`data.rom.bug_fixes` (`f"location {loc.name!r} names unknown bug fix {name!r}"`).
`collect_bug_fixes(info, locations)` keeps only the names that active locations list, ordered as in
`info.bug_fixes`. `write_patch` passes `locations`. The tests below then also need "no 20013 → record unchanged".

## Steps
1. Branch `fix/ninja-park-warehouse` from `claude/gallant-mayer-8bc6s9`. The working tree holds the uncommitted
   eighth-run record (`docs/PLAYTEST_RESULTS.md`, D4). If it is still uncommitted, stop and ask the programmer to
   commit it first. Do not commit or discard it yourself.
2. `data_loader.py`: `BugFix`, `_hex`, `RomInfo.bug_fixes`, `_parse_rom`, `validate`.
3. `rom_versions.json`: the `bug_fixes` section and the `_comment` sentence.
4. `rom.py`: `PATCH_FORMAT`, `collect_bug_fixes`, `write_patch` meta, `apply_bug_fixes`, `procedure`, docstring.
5. `test/support.py`: `build_rom` (see Tests). Then run the existing suite, which must pass apart from
   `test_only_the_identity_block_changes`, which step 7 replaces.
6. `locations.json`: the 20013 `_note`, plus the name per decision 3.
7. Tests below. Run `tools/dev.sh test` and `tools/dev.sh lint` until both pass.
8. Docs below.
9. The programmer or tester does the BizHawk check (Verification) and records it in `PLAYTEST_RESULTS.md` under D4.

## Tests
`support.py`
- New constant `BUG_FIX_AREA = 0x1000`, with the docstring "Where ``build_rom`` puts the original bytes of every
  shipped bug fix, 16 bytes apart". It is below the script bank, so it also fits the small ROMs `test_scripts` builds.
- `build_rom(..., bug_fixes: bool = True)`: when the flag is true, write
  `get_world_data().rom.bug_fixes[name].pattern` at `BUG_FIX_AREA + 16 * i` for each `i, name` in order. Add one
  docstring sentence: "It also holds the original bytes of every shipped bug fix (at ``BUG_FIX_AREA``), as the real
  ROMs do, unless ``bug_fixes`` is false." Import `get_world_data` from `..data_loader`.

`test_rom.py`
- Replace `TestApplyingPatches.test_only_the_identity_block_changes` with
  `test_only_the_identity_block_and_the_bug_fix_change`. Outside the identity block, the only changed offset is
  `BUG_FIX_AREA + 2`. The identity assertions stay as they are.
- New `class TestBugFixes(unittest.TestCase)`, docstring "Bugs of the English releases are repaired by replacing bytes
  that occur exactly once.":
  - `test_the_shipped_warehouse_fix_points_the_rubberobo_at_script_1964`: `SHIPPED.rom.bug_fixes["ninja_park_warehouse"]`
    has `pattern == bytes.fromhex("0306AB4710100002")` and `replacement == bytes.fromhex("0306AC4710100002")`.
    `int.from_bytes(replacement[2:4], "little") == 0x4000 | 1964` and the pattern's u16 is `0x4000 | 1963`. Only index
    2 differs.
  - `test_the_warehouse_rubberobo_is_repaired`: `apply_patch(build_rom())`. Bytes `BUG_FIX_AREA:+8` equal the
    replacement.
  - `test_every_supported_version_is_repaired`: the same for every `SHIPPED.rom.versions` header.
  - `test_repair_and_reward_rewrites_together`: `apply_patch(TestScriptRewrites().rom_with_rewards(), locations=[...])`
    as in `test_matching_instructions_are_blanked_with_no_ops`. Both the no-ops and the repaired record are present.
    Copy the two helpers into a small mixin or module function rather than instantiating the other test class (the
    coder decides).
  - `test_missing_bytes_stop_the_patch`: `apply_patch(build_rom(bug_fixes=False))` → `RomError` matching
    `"bug fix 'ninja_park_warehouse' repairs were not found.*stopped before it could damage"`.
  - `test_bytes_found_twice_stop_the_patch`: copy the pattern again at `BUG_FIX_AREA + 0x100` → `RomError` matching
    `"occur more than once"`.
  - `test_an_already_repaired_rom_is_refused`: the replacement instead of the pattern at `BUG_FIX_AREA` → `RomError`
    matching `"not found"`.
  - `test_data_without_bug_fixes_leaves_the_rom_alone`: data built with `raw["rom_versions"].pop("bug_fixes")`
    (`load_world_data(DictDataSource(raw))` with `verified_data`'s changes; simplest is a `dataclasses.replace(VERIFIED,
    rom=dataclasses.replace(VERIFIED.rom, bug_fixes={}))` used as both build and installed data). Patching
    `build_rom(bug_fixes=False)` works, and only the identity block changes.
  - `test_collect_bug_fixes_lists_hex`: `collect_bug_fixes(SHIPPED.rom) == [{"name": "ninja_park_warehouse", "find":
    "0306AB4710100002", "replace": "0306AC4710100002"}]`.
- `test_already_patched_rom_is_refused` stays as it is. The identity block check in `verify_rom` still fires first.

`test_data.py`, `TestValidation`:
- `test_bug_fix_lengths_must_match`: `raw["rom_versions"]["bug_fixes"]["ninja_park_warehouse"]["replace"] = "0306AC47"`
  → rejected, `"bug fix 'ninja_park_warehouse': 'find' and 'replace' must be non-empty and of the same length"`. The
  same with `"find": ""`.
- `test_bug_fix_must_change_something`: `replace` equal to `find` → rejected, `"'replace' changes nothing"`.
- `test_bug_fix_needs_hex`: `"find": "zz"` → rejected, `"bug_fixes.ninja_park_warehouse.find: expected a hex string"`.
- `test_data_without_bug_fixes_loads`: `raw["rom_versions"].pop("bug_fixes")` → loads, `rom.bug_fixes == {}`.

`test_data.py`, `TestShippedData.test_the_ninja_park_prize_waits_for_a_finished_tour`: only if decision 3 renames.
The location is looked up by id, so it needs no change. Check that no test looks it up by the old name.

`test_generation.py`
- `test_patch_file_is_written`: also `meta["format"] == 3` and `[fix["name"] for fix in meta["bug_fixes"]] ==
  ["ninja_park_warehouse"]`.
- If decision 3 renames: `NINJA` becomes the new name.
  `test_ids_are_stable`/`location_name_to_id` checks stay green, because the id is unchanged.
- New `test_the_renamed_location_keeps_its_id` (only with a rename): `self.world.location_name_to_id[NINJA] == 20013`.

## Docs
- `CHANGELOG.md` `[Unreleased]`:
  - `### Fixed`: "- **The Ninja Park warehouse job can be started.** In the English releases the Rubberobo in front of
    the warehouse names an empty event script, so the scene that sends him inside never plays and the Ninja Park prize
    could not be reached (found in the play-test). The patch now points him at the missing scene (script 1964), and
    examining him starts it. Patching stops if the ROM does not hold the expected bytes exactly once. This changes the
    data, so seeds and patches made before it are refused: generate and patch them again."
  - `### Changed`: "- The patch format is now 3 (it lists the bug fixes it repairs)." With a rename: "- *Ninja Park -
    Hide & Seek House Tour Prize* is now *<new name>*: the hide-and-seek tour is the contest in the Ninja House, while
    this prize is for chasing the Rubberobos out of the warehouse. The ID stays 20013; YAMLs that name the old location
    must use the new name."
- `docs/DESIGN.md`: at the end of §2's calibration paragraph add: "The patch also repairs bugs of the English releases
  that would block a location (the Ninja Park warehouse), by replacing short byte patterns that must occur exactly once
  in the ROM." Add to the G11 row: "Bug fixes replace a byte pattern only where it occurs exactly once." §6 "The patch
  contains no game data": add "apart from the few bytes each bug fix searches for and writes".
- `docs/CALIBRATION_NOTES.md`: in the 20013 row, Status gets "; needs the warehouse bug fix (D4)". Add a bullet to the
  notes section after "Squidguts, the arcade and Ninja Park": "**Ninja Park warehouse (D4).**" Under it go the measured
  facts from the Data `_note`: the record layout, the four offsets, scripts 1963 (only `06`) and 1964 (byte-identical in
  all four ROMs, addressing the Rubberobo as object 1963), the US pointer table at `0x4839E0 + (m-152)*4`, and that
  savestates keep the old object list until the map is loaded again.
- `docs/PLAYTEST.md`: LC-9 What to do: "After the ending (chapter 9), examine the Rubberobo in front of the warehouse
  (map 173, from (3,7)), do the warehouse job and finish it." Specific points: add "The Rubberobo stays gone after
  leaving the map and after reloading a save." With a rename, the LC-9 title and DG-11 say "warehouse job" instead of
  "hide and seek".
- `docs/PLAYTEST_RESULTS.md` D4: append "Fixed by plan 004: …" with the Verification result.
- `worlds/medabots_rpg/docs/en_Medabots RPG.md`, Locations paragraph, after "…only holds filler.": "To start the job,
  examine the Rubberobo in front of the warehouse; the patch repairs a bug of the English releases that left him
  standing there for good."

## Verification (BizHawk 2.9.1, frozen Archipelago 0.6.8)
1. Generate a new play-test seed with `shuffle_minigame_prizes: true` (old seeds are refused) and start a fresh server.
2. Static check, all four ROMs (can be done without the emulator): apply the patch to a clean copy of each of the four
   ROMs. Patching succeeds. At the measured offset (Metabee EU 0x482C34, Metabee US 0x483180, Rokusho EU 0x482C54,
   Rokusho US 0x4831A0) the bytes now read `03 06 AC 47 10 10 00 02`. A byte diff against the clean ROM shows only that
   byte, the reward no-ops and the identity block.
3. Metabee USA: load a chapter-9 savestate from before the warehouse scene (the eighth run). Leave map 173 and enter it
   again, because a savestate keeps the old object list. The Rubberobo stands at (3,6) and does nothing until examined
   from (3,7). Then the scene plays, events 1963 and 1964 are done, he is gone, and the warehouse door scene (1965)
   starts.
4. Play the job through to the prize without starting any script. 20013 is sent once, with no prize money and no
   Repair Spring (part table read before and after).
5. Leave map 173 and come back: no Rubberobo at (3,6), and nothing is sent again. Save in game, reset BizHawk, load the
   save and enter map 173: still gone, and the scene does not start again.
6. The other three ROMs: repeat step 3 where a chapter-9 save exists. Otherwise record them as checked statically only
   (step 2). Do not play to chapter 9 just for this without asking.
7. If step 3, 4 or 5 fails, stop and report. Do not edit flags or try other bytes.

## Decisions for the programmer
1. **How the fix is described and carried** (a data-format change and patch format 3).
   (a) A generic `bug_fixes` section in `rom_versions.json` (find/replace hex, exactly one match). `write_patch` lists
   it in the patch meta, and a new procedure step `apply_bug_fixes` applies it.
   (b) Per-version offsets plus the expected bytes in each `versions` entry (for example `warehouse_object_offset`).
   This is stricter about the position, but it needs four measured numbers and a new field for every future fix.
   (c) A constant in `rom.py`. `content_hash` would stay the same, so existing seeds would keep working. But
   Archipelago stores the procedure list inside each patch file, so patches made before this would still apply and
   silently produce an unrepaired ROM, and the game data would live outside the JSON files.
   **Recommend (a)**: it reuses the meta→step pattern of the script rewrites, makes the hash refuse old patches, and
   needs no per-version numbers. The 8-byte record is unique in all four ROMs.
2. **When the fix applies.** (a) Always, in every patch. (b) Only when location 20013 is active
   (`shuffle_minigame_prizes`), through the variant under Interfaces. **Recommend (a)**: the bug also blocks the
   vanilla job and its prize when the location is off. The change only enables content the game meant to have. There is
   no new link between locations and ROM fixes, so it is one code path to test.
3. **The location's name.** In the game's words the "Hide & Seek House Tour" is the contest inside the Ninja House
   (map "Ninja Park - Ninja House Entrance Hall"). 20013 is the warehouse job.
   (a) Rename to "Ninja Park - Warehouse Rubberobo Chase Reward".
   (b) Rename to a name of your choice.
   (c) Keep the name.
   What renaming affects:
   - The ID stays 20013, so detection, the server's checked locations, the client and slot data are unchanged.
   - `location_name_to_id` changes, and with it the game's datapackage checksum. Clients and trackers fetch the new one.
     An old multiworld keeps its own datapackage, but old seeds are refused anyway.
   - YAMLs that name the old location in `exclude_locations`, `priority_locations` or `start_location_hints` fail to
     generate (unknown location). The groups "Ninja Park" and "Mini-game prizes" still work.
   - `content_hash` changes in any case because of decision 1, so a rename breaks nothing extra now. Later it would
     cost another hash change.
   - The code changes are `test_generation.NINJA` and the docs (CHANGELOG, CALIBRATION_NOTES, PLAYTEST). There is a
     precedent in `[Unreleased]`: "Rubberobo Base - Medal Room Medal" became "… Chest".
   **Recommend (a)**: the name then matches what the player does, and now is the cheapest moment. The category stays
   `minigame` (out of scope).

## Risks / follow-ups
- Only these were tested on the repaired ROM: the scene starts on examining, and the door scene follows. The prize,
  the Rubberobo staying gone (the object now has id 1964, while script 1964 addresses object 1963 and marks both events
  done) and save/reload are Verification steps 4 and 5. If the Rubberobo comes back, the fix needs more than one byte.
  Stop and re-plan in that case.
- Players must know to examine the Rubberobo. The Japanese release reportedly starts the scene some other way, and
  this repair is not proven to match it. The game page sentence covers this.
- Rokusho and both European ROMs are checked only statically unless a chapter-9 save exists.
- Every existing seed and patch is refused (data hash and patch format). Generate the play-test seed again.
- The 8-byte record is matched by content, not by its place in map 173's object list (the pointer table was measured
  only for Metabee USA). A ROM where these bytes are unique but belong to something else is not a supported ROM and
  would already fail the header check.
