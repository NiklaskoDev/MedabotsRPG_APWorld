# 005 — hotfix: pre-release notice in the release notes is out of date

Status: implemented
Version: no own bump; ships inside 0.2.0 (already approved). The main session bumps `archipelago.json` and writes the
`CHANGELOG.md` line itself — the coder touches neither.
Gate (fix only · no API/format change · no migration or new dependency · ≤ 3 source files · no critical decision): holds
(one constant in one source file; the CLI, its outputs and the notes layout stay the same)

Symptom: release notes from `tools/release_notes.py` for every pre-release (any `0.x` version or any tag with a suffix)
end with a notice claiming the memory layout and check locations "have not been verified against a real ROM yet" and
that a seed "requires `allow_unverified_build: true`". Both are false since the calibration (CHANGELOG `[Unreleased]`:
all locations, the memory map and the goal are verified; seeds no longer need that option). Present since 0.1.0-rc.
Repro: `python tools/release_notes.py --tag v0.1.0 --notes-out <file>` (with a matching manifest/changelog section),
read the paragraph before **Install:**.
Cause: `tools/release_notes.py:27-31` — `PRERELEASE_NOTICE` still holds the text written for the first pre-release and
was not updated after the calibration (confirmed by: code reading).
Fix: `tools/release_notes.py:27-31` — replace the string of `PRERELEASE_NOTICE` with exactly the text below; nothing
else in the file changes (not the docstring, not `prepare_release`).

New value (keep the constant's parenthesised multi-line string style, line length ≤ 120):

```python
PRERELEASE_NOTICE = (
    "> **Pre-release.** Generation, the patcher and the client are implemented and tested, and the game data (memory "
    "addresses, check locations, the story goal) has been confirmed in BizHawk. A full multiworld play-test is still "
    "to come."
)
```

Rendered: `> **Pre-release.** Generation, the patcher and the client are implemented and tested, and the game data
(memory addresses, check locations, the story goal) has been confirmed in BizHawk. A full multiworld play-test is still
to come.` (wording follows `README.md:9-11`; the "11 checks" count is left out on purpose so the notice does not go
stale with every new check).

Regression test: `tools/tests/test_release_notes.py`, class `TestPrepareRelease` — add
`test_the_prerelease_notice_is_current`: `prepare_release("v0.2.0", MANIFEST, CHANGELOG).notes` contains
`"Pre-release"` and does not contain `"allow_unverified_build"` nor `"not been verified"`. Fails before the fix (the old
notice holds both phrases), passes after.

Affected — changed symbols, their direct callers/readers, shared data they write:
| Part | Covered by |
|---|---|
| `release_notes.PRERELEASE_NOTICE` | `tools/tests/test_release_notes.py::TestPrepareRelease::test_the_prerelease_notice_is_current` (new) |
| `release_notes.prepare_release` (only reader, line 97) | `tools/tests/test_release_notes.py`: `test_a_release_below_1_0_is_a_prerelease_with_notice`, `test_a_stable_release_has_no_notice`, `test_a_suffix_makes_any_version_a_prerelease` (existing, unchanged) |
| `release_notes.main` → `--notes-out` file | `tools/tests/test_release_notes.py::test_success_prints_workflow_outputs_and_writes_notes` (existing) |
| `.github/workflows/release.yml:57` (writes `release_notes.md`, passed to the GitHub release at :82) and `tag.yml:75` (notes to `/dev/null`) | covered by the tests above; no workflow change. manual: on the 0.2.0 release page, the last paragraph before **Install:** shows the new text |

Not affected: the other `allow_unverified_build` / "not been verified" texts in `worlds/medabots_rpg/__init__.py:135`,
`options.py:244`, `rom.py:161` and their tests belong to the still-existing option and stay as they are.

Decisions for the programmer: none
Follow-ups: none
