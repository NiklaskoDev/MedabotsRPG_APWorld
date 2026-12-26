# 007 — hotfix: flaky spreader test

Status: implemented
Version: none. Test-only change, so no version bump and no release (`docs/ai/versioning.md`: "Docs/CI/test-only changes need no release").
Gate (fix only · no API/format change · no migration or new dependency · ≤ 3 source files · no critical decision): holds. 0 source files change; only `worlds/medabots_rpg/test/test_generation.py` does.

Symptom: `worlds/medabots_rpg/test/test_generation.py` `TestExcludedLocationsRequireNothing.test_an_excluded_trade_reserves_no_spreader`
sometimes fails in CI with `'Head: Spreader (Churlybear)' unexpectedly found in [...]` (2026-12-26, Python 3.13; a rerun of the
same commit passed).
Repro: in that test, call `self.world_setup(seed=200)` instead of `self.world_setup()`. It fails. Seeds 385, 546, 633 and 640 fail the
same way (8 of seeds 0 to 999).
Cause: `test_generation.py:449`. `assertNotIn(SPREADER, self.world.pool.item_names)` checks the whole pool. Besides the reserved
items, `build_item_pool` (`items.py:161`) picks parts from all eligible parts at random with `rng.sample`, and the Spreader is an
eligible part, so it can turn up in the 9-item pool by chance even when nothing reserves it. The world itself is right:
`__init__.py:103-106` builds `required_items` only from open locations, and for seeds 0 to 999 `required_items` was always empty.
(Confirmed by: measured run over seeds 0 to 999, plus code reading of `__init__.py:98-115` and `items.py:121-167`.)
Fix: `test_generation.py:442-449`. Stop checking the random pool. Check what the world reserves instead: `required_items`
(already asserted) and the `required=` argument that `generate_early` passes to `build_item_pool` (`__init__.py:114-115`), the
only way a reserved item gets into the pool (`items.py:163`, `names = [*required] + ...`). Neither value depends on the seed.

Chosen form, and why: spy on `build_item_pool` with `mock.patch.object(module, "build_item_pool", wraps=...)` and assert that the
Spreader is not in its `required` argument. This is true for every seed, not just for a seed that happens to pass: the reservation
is worked out before the RNG is used, and the spy sees it directly. It still fails if the world reserves the Spreader in either way
it could: through `required_items` (first assertion) or by passing it to `build_item_pool` (second assertion). Rejected
alternatives: fixing a seed that passes (for example `seed=0`). That pins a lucky draw: a later change to the pool or the RNG order
can make it fail again, and a passing result would not mean the world is right. Dropping the pool assertion and keeping only
`required_items`. That misses a change that reserves the Spreader without going through `required_items`.

Exact new code. Replace the whole method `test_an_excluded_trade_reserves_no_spreader` (lines 442-449) with this. No new imports
(`sys`, `mock`, `LocationProgressType`, `MedabotsRPGWorld`, `SPREADER`, `SPREADER_LOCATION` are already imported or defined):

```python
    def test_an_excluded_trade_reserves_no_spreader(self):
        """Checks what the world reserves, not the pool: the pool is drawn at random and may hold a Spreader by chance."""
        module = sys.modules[MedabotsRPGWorld.__module__]
        only_the_trade = lambda loc, options: (  # noqa: E731
            LocationProgressType.EXCLUDED if loc.name == SPREADER_LOCATION else LocationProgressType.DEFAULT)
        with mock.patch.object(module, "progress_type", side_effect=only_the_trade), \
                mock.patch.object(module, "build_item_pool", wraps=module.build_item_pool) as build_pool:
            self.world_setup()
        self.assertEqual(self.world.required_items, frozenset())
        build_pool.assert_called_once()
        self.assertNotIn(SPREADER, build_pool.call_args.kwargs["required"])
```

Regression test: the method above. Verification for coder and tester, all throwaway and not committed:
1. Old test fails for the stated cause: with the old body and `self.world_setup(seed=200)`, it fails with "unexpectedly found".
2. New test holds for every seed: temporarily wrap the body of the new test in `for seed in range(1000):` with
   `with self.subTest(seed=seed):` and `self.world_setup(seed=seed)` (patches inside the loop). All pass, in under a minute. Revert.
3. New test still catches the defect. Each mutation separately, reverted afterwards: (a) in `__init__.py:104` change
   `for loc in open_locations` to `for loc in self.active_locations`. The test must fail. (b) in `__init__.py:115` change
   `required=sorted(self.required_items)` to `required=sorted(self.required_items | {"Head: Spreader (Churlybear)"})`. The test
   must fail on the last assertion.
4. `tools/dev.sh test` and `tools/dev.sh lint` pass. `git diff` shows only `test_generation.py` and `CHANGELOG.md`.

Changelog: needed. `CLAUDE.md` §8 and `docs/ai/versioning.md` §Changelog say every change adds a line under `[Unreleased]`,
and plan 006 added one for a CI-only change. Add one bullet under the existing `### Fixed` in `## [Unreleased]`:
`- A generation test that sometimes failed at random now gives the same result on every run.`

Affected — changed symbols, their direct callers/readers, shared data they write:
| Part | Covered by |
|---|---|
| `test_generation.py` `TestExcludedLocationsRequireNothing.test_an_excluded_trade_reserves_no_spreader` (the only changed symbol; nothing else reads it) | itself, plus verification steps 1-3 above |
| `__init__.py` `generate_early` (`required_items`, `build_item_pool(required=...)`): read only, unchanged | `test_generation.py` `TestSpreaderTrade`, `TestSpreaderTradeWithoutBattleLogic`, `TestNoChestsNoSpreader`, `TestRequiredItemWithNoRoom`; `test_items.py` `test_required_items_*` |

Decisions for the programmer: none
Follow-ups: none. All other absence assertions in `worlds/medabots_rpg/test` were checked and none depends on a random draw:
`test_items.py:117-118` (eligible medal list, no RNG), `:127`, `:139`, `:163` (trap count with `trap_percentage=0`, or with every trap
weighted 0 or unsupported, so always 0), `:133`, `:146` (all filler set to one trap type, so always the same set), `:178` (gate
thresholds, no RNG); `test_generation.py:202` (log text); `test_client.py:318`, `test_data.py:64`, `test_options.py:29` (no pool).
