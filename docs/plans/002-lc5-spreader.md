# 002 — LC-5 (right locker trade) needs a Spreader

Status: implemented (fix/lc5-spreader); approved (2026-12-25; all five decisions as recommended: (a), generic guarantee, load-time check, OptionError, merge after 001)
Type: fix
Version impact: none. A logic fix under `[Unreleased]`; the world stays `0.1.0` (no bump or tag without the
programmer's word). `locations.json` changes, so `content_hash` changes: seeds and patches made before it are
refused by the new client.

## Goal
Logic stops treating location 20006 "Medabot Island - Surprise Site Right Locker" as open when Medabot Island is
reached. The trade NPC (script 606) only trades when the player owns `Head: Spreader (Churlybear)` (model 13, slot 0)
and takes it, so the location needs that item, and the item is guaranteed to be in the pool.
Out of scope: modelling random-battle loot, any client change, other trades.

## Options compared
| | Option | Effect | Verdict |
|---|---|---|---|
| a | `requires: "Head: Spreader (Churlybear)"` on 20006, plus: items a location always needs are put in the pool and are progression | Correct logic; the Spreader becomes a real key item. Needs a pool guarantee (parts are sampled at random, `items.py` 147, so the Spreader is otherwise in the pool only by chance; with `part_weight: 0` never) and forced progression (a `useful` item is never collected by AP's state, so the location would be unreachable with Battle Logic off) | **Recommended** |
| b | `LocationProgressType.EXCLUDED` for 20006 (new flag, or misuse `missable`) | Only filler there; logic still lies about access, the player may grind for a pouch. `missable` has the wrong meaning | Fallback only |
| b' | `status: "absent"` (remove the check) | Deletes a verified location (critical, CLAUDE.md §2) | No |
| c | Rule on Odoro access / "can win random battles" | Logic would still expect grinding for a random head drop; AP convention avoids that | No |

Interactions of (a):
- **Per player, not per robot.** Items are per AP slot (`Has` checks the slot's own items). Churlybear is in neither
  `version_exclusive` list nor `pool_exclusions` (`data/items.json` 4-13), so it is pool-eligible in Metabee and
  Rokusho alike. A Bee and a Roku slot each get their own Spreader.
- **Self-lock.** AP's fill places progression items only where they are reachable without them, so the Spreader cannot
  land on 20006 under `accessibility: full`. Under `minimal` AP may place it there when the goal does not need it;
  standard AP behaviour, it only loses that location.
- **Start inventory / from pool.** `start_inventory` precollects an extra copy (pool copy stays; harmless).
  `start_inventory_from_pool` moves the pool copy to precollected; logic still holds. AP never replaces progression
  items with filler; item links keep progression.
- **Battle Logic / gender.** Model 13 is male (not in plan 001's female list), so the Spreader is a *Usable Medapart*
  and counts for gates like any other part. Gates count AP-state items, not in-game ownership, so the trade consuming
  it does not change logic.
- **Consumption and the client.** No client change. The client re-asserts ownership of every received part every
  `REPAIR_INTERVAL_SECONDS` (5 s, `client.py` 41; `effects.plan_step` with `repair`), so an AP-received Spreader comes
  back after the trade; event 606 value 1 prevents a second trade. A Spreader won in battle is simply consumed.
- **Collect Medaparts goal.** The Spreader is one extra part in the pool; the goal count is unaffected.

## Reuse
- `locations.json` already supports `requires` (grammar in `data_loader.rule_problems`), loaded into
  `LocationDef.requires`, validated (`data_loader.validate` 654-658) and compiled in `regions.py` 43. No schema change.
- Pool reservation follows the existing goal-item reservation in `items.build_item_pool`.
- New helper `data_loader.items_always_required(expr)`: nothing walks rule expressions for names today. It sits next
  to `rule_problems` (the grammar's owner) so `validate` can use it without an import cycle (`rules.py` imports
  `data_loader`).

## Code layout
- `worlds/medabots_rpg/data/locations.json` — 20006: add `requires`, fix `_note`.
- `worlds/medabots_rpg/data_loader.py` — `items_always_required(expr)`; validation of decision 3 (if yes).
- `worlds/medabots_rpg/items.py` — `build_item_pool(..., required=())`, `item_classification(..., required=frozenset())`.
- `worlds/medabots_rpg/__init__.py` — `required_items` in `generate_early`; pass to pool and `create_item`; `OptionError`.
- `worlds/medabots_rpg/test/test_items.py`, `test_generation.py`, `test_data.py` — new tests; two existing tests adjusted.
- `CHANGELOG.md`, `docs/DESIGN.md`, `docs/CALIBRATION_NOTES.md`, `docs/PLAYTEST.md` — docs.

## Data
`locations.json`, entry 20006:
- add `"requires": "Head: Spreader (Churlybear)"` (after `"status"`).
- `_note` → "A locker trade: she gives Head Shutter (Gorem) only to a player who owns a Spreader (Churlybear head) and
  takes the Spreader; without one she only asks (play-test, fifth run). The vanilla part is replaced; the client gives a
  Spreader received from Archipelago back on its next ownership repair."

## Interfaces
- `data_loader.items_always_required(expr: Any) -> set[str]`: names every way of satisfying `expr` needs. `None` →
  empty; `str` → `{expr}`; `{"has": n, ...}` → `{n}`; `{"all": [...]}` → union of children; `{"any": ...}` and
  `{"group": ...}` → empty (no single item is forced). Malformed forms → empty (`rule_problems` reports them).
- `items.build_item_pool(data, options, slots, filler_only_slots, rng, required: Sequence[str] = ())`: `required` names
  go into `item_names` first; `free_slots -= len(required)` before the goal reservation; required items are removed
  from the `parts` / `medals` candidate lists so they are not drawn twice. Caller guarantees
  `len(required) <= slots - filler_only_slots`.
- `items.item_classification(item, options, required: frozenset[str] = frozenset())`: first check
  `if item.name in required: return ItemClassification.progression`.
- `MedabotsRPGWorld.required_items: frozenset[str] = frozenset()` as class-level default (AP's generic tests call
  `create_item` without `generate_early`).
- `generate_early`, after `excluded` is computed:
  `self.required_items = frozenset(name for loc in self.active_locations for name in items_always_required(loc.requires) if name in self.data.item_by_name)`
  (drops story events such as "Riverview Cleared"). If `len(self.required_items) > len(self.active_locations) - excluded`:
  `raise OptionError(f"Medabots RPG ({self.player_name}): {', '.join(sorted(self.required_items))} must be placed, but the other locations only take filler.")`.
  Pass `required=sorted(self.required_items)` (sorted for determinism) to `build_item_pool`.
- Review follow-up: excluded (filler-only) locations are skipped when computing `required_items`, so an excluded 20006 reserves no Spreader.
- `create_item`: pass `self.required_items` to `item_classification`.

## Steps
1. `data_loader.py`: add `items_always_required` below `rule_problems`.
2. Decision 3 = yes: in `validate`, inside the existing `for loc in data.locations:` rule loop, for each name in
   `items_always_required(loc.requires)` that is in `data.item_by_name`: if the item is `version_exclusive`, or a part
   whose `data["bot"]` is in `pool_exclusions["bots"]`, or a medal whose name is in `pool_exclusions["medals"]`, append
   `f"location {loc.name!r} requires {name!r}, which is never in the item pool"`.
3. `items.py`: `required` parameters as above.
4. `__init__.py`: import `items_always_required` from `.data_loader`; `required_items` default, computation,
   `OptionError`, both call sites.
5. `locations.json`: `requires` and `_note` for 20006.
6. Tests below; adjust the two existing tests.
7. `tools/dev.sh test` and `tools/dev.sh lint` green.
8. Docs below.

## Tests
`test_items.py`
- `TestRuleCompilation.test_items_always_required`: `None` → `set()`; `"Head: Spreader (Churlybear)"` → that name;
  `{"has": "Medal: Cat", "count": 2}` → `{"Medal: Cat"}`; `{"all": ["A", {"any": ["B", "C"]}, {"group": "Medaparts"}]}`
  → `{"A"}`.
- `TestPool.test_required_items_are_always_in_the_pool`: `required=["Head: Spreader (Churlybear)"]`,
  `part_weight=0, medal_weight=0, money_weight=100, trap_percentage=100`, 20 slots → Spreader exactly once, 20 items.
- `TestPool.test_required_items_are_not_drawn_twice`: 300 slots, `part_weight=100`, same `required` → Spreader count 1.
- `TestPool.test_required_items_come_before_a_collection_goal`: 6 slots, `goal="collect_medals"`,
  `goal_medal_count=20`, one required part → `goal_medal_count == 5`, Spreader present.
- `TestPartGenders` (or a new small class): Spreader with `make_options(battle_logic="off")` → `useful` without
  `required`, `progression` with `frozenset({spreader.name})`.
  (`TestPool.build` helper needs a `required=()` pass-through.)

`test_generation.py`
- New `TestSpreaderTrade(MedabotsTestBase)`, default options:
  - `test_the_trade_needs_a_spreader`: `collect_all_but(["Head: Spreader (Churlybear)"])` →
    `can_reach_location("Medabot Island - Surprise Site Right Locker")` False; `collect_by_name` it → True.
  - `test_the_spreader_is_in_the_pool_and_progression`: `item_names(self).count(...) == 1`; classification progression.
  - `test_the_spreader_never_locks_itself`: for `seed in range(10)`: `world_setup(seed=seed)`, then the item placed at
    20006 is not the Spreader (needs fill; use the same call as `test_generation_is_deterministic` and check
    `self.multiworld.get_location(name, self.player).item`).
- New `TestSpreaderTradeWithoutBattleLogic`: `battle_logic: "off"`, `part_weight: 0`, `money_weight: 100` → generates
  (AP suite runs), Spreader in pool and progression.
- New `TestNoChestsNoSpreader`: `shuffle_chests_and_pickups: False` → `world.required_items == frozenset()`.
- Adjust `TestTrapsEverywhere.test_all_filler_became_traps`: all items except `Head: Spreader (Churlybear)` end in
  "Trap".
- Adjust `TestImpossibleCollectionGoalIsLowered.test_goal_fits_the_pool`: `goal_medal_count` 9 → 8.

`test_data.py`
- `test_the_right_locker_trade_needs_a_spreader`: shipped 20006 `requires == "Head: Spreader (Churlybear)"`; that item
  has `data["model"] == 13` and `data["slot"] == 0`.
- Decision 3 = yes: `test_a_location_cannot_require_an_item_that_is_never_in_the_pool`: `raw_data()`, set location 0's
  `requires` to the Face Lantern head (name via `part_item_name(tables, bots.index("Face Lantern"), 0)` or the literal
  from `items.json`/`game_tables.json`) → `DataError` containing "never in the item pool". Follow the style of the
  existing `requires = "No Such Item"` test (line 228).

## Docs
- `CHANGELOG.md` `[Unreleased]` → `### Fixed`, append:
  "- **The right locker trade on Medabot Island needs a Spreader.** Its partner only trades for a Spreader (Churlybear
  head) and takes it (found in the play-test), but logic treated the check as open, so a seed could hide progression
  behind grinding random battles for one. The location now requires `Head: Spreader (Churlybear)`, which is always in
  the item pool when chests are shuffled and counts as progression. Items a location requires are now always placed in
  the pool. This changes the data, so seeds and patches made before it are refused: generate and patch them again."
- `docs/DESIGN.md` §3 Locations, after line 53: "A location may `require` items (a rule expression); every item a
  location always needs is put in the pool as progression. The Medabot Island right locker trade needs a Spreader."
  §3 pool paragraph (line 64-67): add "Items a location requires are reserved before the goal's items."
- `docs/CALIBRATION_NOTES.md` line 75: "the received part (the hand-in stays)" → "the received part (needs a Spreader,
  which is taken)".
- `docs/PLAYTEST.md` line 246, LC-5: action "With a Spreader (Churlybear head) from the server, do the part trade.";
  expected adds "the Spreader is taken and comes back within a few seconds (ownership repair)".
- `docs/PLAYTEST_RESULTS.md`: not in this branch (see risks); after merge add "Fixed by plan 002" to the fifth-run
  finding.

## Decisions for the programmer
1. Which option? — (a) require the Spreader and guarantee it; (b) exclude 20006 from progression; (b') remove the
   location; (c) Odoro / random-battle rule. — Recommend (a).
2. Guarantee mechanism — (i) generic: every item a location always needs is reserved in the pool and progression;
   (ii) special-case the Spreader by name. — Recommend (i): same size, nothing hard-coded, reuses `requires`.
3. Validate that required items are pool-eligible (not version-exclusive, not in `pool_exclusions`)? — yes (small,
   backs invariant G2) / no (only one entry today). — Recommend yes.
4. No room for a required item (every other location filler-only via `exclude_locations`) — (i) `OptionError`;
   (ii) silently drop the requirement or exclude 20006. — Recommend (i): explicit, practically unreachable.
5. Merge order with plan 001 (both change `content_hash`) — (i) 001 first, then 002, regenerate the play-test seed
   once; (ii) independent. — Recommend (i).

## Risks / follow-ups
- Every existing seed and patch is refused after this (data hash). Regenerate before the next play-test (with 001 if
  decision 5 = i).
- Merge overlap with `fix/record-part-genders` (plan 001): both touch `test/test_generation.py` (different classes),
  `CHANGELOG.md` `[Unreleased]`, `docs/DESIGN.md` (001: 88-89; here: 53, 64-67), `docs/CALIBRATION_NOTES.md` (001: 194;
  here: 75), `docs/PLAYTEST.md` (001: 44; here: 246). `CHANGELOG.md`, `docs/DESIGN.md` and `docs/PLAYTEST_RESULTS.md`
  are modified-but-uncommitted in the main checkout: expect textual conflicts; leave `PLAYTEST_RESULTS.md` alone in
  this branch until those edits are committed.
- LC-5 rerun should confirm the AP Spreader reappears within ~5 s after the trade. If not, logic is still right (gates
  count AP items); only the in-game part list is one short.
- `accessibility: minimal` may self-lock the Spreader on 20006 (standard AP behaviour).
