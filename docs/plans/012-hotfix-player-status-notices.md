# 012 — hotfix: outdated status notices for players

Status: implemented
Version: no own bump; ships with the next release. Wording only: no file of `DATA_FILES` (`data_loader.py:39`) changes
and the game page is not part of `content_hash` (`data_loader.py:820`), so seeds and patches of 0.6.0 stay compatible.
Gate (fix only · no API/format change · no migration or new dependency · ≤ 3 source files · no critical decision): holds
(three text edits; the CLI, its outputs and the notes layout stay the same; the edit of the published v0.6.0 release
page was approved by the programmer in the current conversation and is no release: no tag, no version, no assets)

Symptom: since 0.6.0 (and before), three player-facing notices contradict the project's state.
1. `worlds/medabots_rpg/docs/en_Medabots RPG.md:3-4`: "not yet played through in a full multiworld, and it has only a
   few checks so far" — its own Status section (:91-96) says 56 checks and a passed first multiworld play-test.
2. `tools/release_notes.py:27-31` `PRERELEASE_NOTICE`: "A full multiworld play-test is still to come." — on the
   published v0.6.0 release page too.
3. `CHANGELOG.md:5-6` intro: "but it has few checks so far".
Repro: read the three places; `python tools/release_notes.py --tag v0.6.0 --notes-out <file>`, paragraph before
**Install:**.
Cause: the texts were written before the ninth run (`docs/PLAYTEST_RESULTS.md:9-17`: three games on one server, all
four ROM versions, passed) and before 0.5.0/0.6.0 added checks, and were not updated (confirmed by: code reading).
What is still untested, as the new texts say: `docs/PLAYTEST_RESULTS.md:85-90` "Still open" — D5 is fixed since plan
010 (`docs/PLAYTEST.md:52`), what remains is play by people on separate machines (both Medabots slots were played by an
agent on one local server). No check count in the new texts, so they do not go stale. `README.md:9-12` is correct and
stays.

Fix (replace exactly; nothing else in these files changes):
- `worlds/medabots_rpg/docs/en_Medabots RPG.md:3-4` →
  ```
  > **Pre-release.** The world has been checked in the real game and has passed a first multiworld play-test, but it has
  > not yet been played by several people on their own machines (see [Status](#status)).
  ```
- `tools/release_notes.py:27-31` → (same parenthesised style)
  ```python
  PRERELEASE_NOTICE = (
      "> **Pre-release.** Generation, the patcher and the client are implemented and tested, and the game data (memory "
      "addresses, check locations, the story goal) has been confirmed in BizHawk. A first multiworld play-test (three "
      "games on one server, all four ROM versions) has passed, but the world has not yet been played by several people "
      "on their own machines."
  )
  ```
  Rendered: `> **Pre-release.** Generation, the patcher and the client are implemented and tested, and the game data
  (memory addresses, check locations, the story goal) has been confirmed in BizHawk. A first multiworld play-test (three
  games on one server, all four ROM versions) has passed, but the world has not yet been played by several people on
  their own machines.`
- `CHANGELOG.md:6` (line 5 stays) →
  ```
  a first multiworld play-test, but it has not yet been played by several people on their own machines.
  ```
- `CHANGELOG.md` under `## [Unreleased]` (written by the coder):
  ```
  ### Fixed

  - The pre-release notices on the game page, in the release notes and at the top of this changelog no longer say that
    a multiworld play-test is still to come or that there are only a few checks; they name what is still untested: play
    by several people on their own machines.
  ```

Regression test: `tools/tests/test_release_notes.py::TestPrepareRelease::test_the_prerelease_notice_is_current` — add
`assertNotIn("still to come", notes)` and `assertIn("several people on their own machines", notes)`. Fails before the
fix (old notice ends "is still to come."), passes after. No test reads the game page or the CHANGELOG intro (searched
`worlds/medabots_rpg/test/` and `tools/tests/`), so those two are manual checks; no new test for prose.

Affected — changed symbols, their direct callers/readers, shared data they write:
| Part | Covered by |
|---|---|
| `release_notes.PRERELEASE_NOTICE` | `test_release_notes.py::TestPrepareRelease::test_the_prerelease_notice_is_current` (extended) |
| `release_notes.prepare_release` (only reader, :97) | `test_a_release_below_1_0_is_a_prerelease_with_notice`, `test_a_stable_release_has_no_notice`, `test_a_suffix_makes_any_version_a_prerelease` (existing) |
| `release_notes.main` → `--notes-out` file; `release.yml:57`/`:82`, `tag.yml:75` | `test_success_prints_workflow_outputs_and_writes_notes` (existing); no workflow change |
| `en_Medabots RPG.md` (game info page, packed into the apworld by `tools/dev.sh build`) | manual: lines 3-4 read as above, the `#status` link works; build passes |
| `CHANGELOG.md` intro; `changelog_section` reads only version sections | manual: lines 5-6 read as above; `test_release_notes.py` (existing) |
| Published v0.6.0 release page | manual, see release page step |

Searched, nothing outdated: `setup_en.md`, `archipelago.json`, `options.py` docstrings, `.github/` (workflows only,
"Pre-release" there is the GitHub flag), `docs/DEVELOPMENT.md`, `client.py:108` (warning only for unverified builds).
No other test pins the old texts.

Release page step (main session, after the review approves): read the v0.6.0 release body, replace only the notice
paragraph (the line starting `> **Pre-release.**`) with the new rendered `PRERELEASE_NOTICE`, write it back. Then check:
the diff of old and new body is exactly that paragraph and everything else is byte-identical (line endings included),
the release is still marked pre-release, tag, title and assets (names, sizes, download counts) are unchanged.

Decisions for the programmer: none
Follow-ups: the release pages of 0.2.0 to 0.5.0 keep the old notice (true for 0.2.0, already outdated for
0.3.0 to 0.5.0, which came out after the ninth run; not part of this approval).
`en_Medabots RPG.md:39`, `:42` and `:95` are longer than 120 characters (not reformatted in a hotfix).
