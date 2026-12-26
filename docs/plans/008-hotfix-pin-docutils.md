# 008 — hotfix: pin docutils

Status: implemented (content approved by the programmer 2026-12-26)
Version: none. Development requirements and repository configuration only; nothing in the `.apworld` changes, no
release (`docs/ai/versioning.md`: docs/CI/test-only changes need no release).
Gate (fix only · no API/format change · no migration or new dependency · ≤ 3 source files · no critical decision):
holds. Two configuration files change (`requirements-dev.txt`, `.github/dependabot.yml`), plus `CHANGELOG.md` and a
correction note in plan 006. docutils is an existing dependency; the new pin lies inside the range allowed today.

Symptom: `requirements-dev.txt:21` allows `docutils>=0.20`, and Dependabot (allow list in `.github/dependabot.yml:15-18`,
plan 006) proposed `>=0.23.2`.
Repro: with Archipelago 0.6.8 in `.ap-core`, install `docutils==0.21.2` (or `0.20`) into `.venv` and run
`tools/dev.sh test -k TestRenderedDescriptions`. It fails with `passed string "html" as "writer" parameter`.
Cause: `requirements-dev.txt:18-21` and `.github/dependabot.yml:8-18`. docutils is read only by
`worlds/medabots_rpg/test/test_options.py:61-83` (`TestRenderedDescriptions`), which checks that option descriptions
render as Archipelago's WebHost renders them. The WebHost uses the version in Archipelago's
`WebHostLib/requirements.txt`, which pins `docutils==0.22.4` (0.6.8 and main, read 2026-12-26). So docutils must match
Archipelago like the other pinned lines; plan 006 wrongly classed it as one of the project's own tools, and the
minimum 0.20 cannot run the test at all. (Confirmed by: measured run of that test on Archipelago 0.6.8: 0.20 and 0.21.2
fail with the error above; 0.22.4 and 0.23.2 pass with identical HTML for all 21 options.)
Fix:
- `requirements-dev.txt:18-21` — pin docutils to 0.22.4 with a comment naming `WebHostLib/requirements.txt`.
- `.github/dependabot.yml:8-10,18` — drop docutils from `allow`, make the comment name the WebHost pin.
- `CHANGELOG.md:14` — one line under the existing `### Fixed` in `## [Unreleased]`.
- `docs/plans/006-dependabot-and-secret-scan-triggers.md:3` — a correction note below the Status line.
Regression test: none, see below; manual verification instead.

## Exact changes

Branch: `hotfix/pin-docutils` (exists). Change only the files below.

1. `requirements-dev.txt`: replace lines 18-21
   ```
   # Test and lint tooling (docutils renders option descriptions exactly like the WebHost does)
   pytest>=9.2.0
   ruff>=0.17.8
   docutils>=0.20
   ```
   with
   ```
   # Test and lint tooling
   pytest>=9.2.0
   ruff>=0.17.8
   # Renders option descriptions like the WebHost does, so it must match Archipelago's WebHostLib/requirements.txt
   docutils==0.22.4
   ```
   Lines 1-17 stay as they are.

2. `.github/dependabot.yml`: replace lines 8-10 (the comment above the `pip` entry)
   ```yaml
     # Development requirements (requirements-dev.txt). Only the project's own tools get version
     # updates; every other line must match Archipelago's requirements.txt (setuptools: its
     # ModuleUpdate.py) and is changed by hand when the minimum Archipelago version moves.
   ```
   with
   ```yaml
     # Development requirements (requirements-dev.txt). Only the project's own tools (pytest, ruff) get
     # version updates. Every other line must match Archipelago's pins (requirements.txt; docutils:
     # WebHostLib/requirements.txt; setuptools: ModuleUpdate.py) and is changed by hand when the
     # minimum Archipelago version moves.
   ```
   and delete line 18 (`      - dependency-name: docutils`). `allow` keeps exactly `pytest` and `ruff`; the
   `github-actions` entry and the `groups` block stay unchanged.

3. `CHANGELOG.md`: append this bullet under the existing `### Fixed` of `## [Unreleased]`, after line 14 (required by
   `CLAUDE.md` §8, as plans 006 and 007 did):
   ```
   - The development requirements pin docutils to the version Archipelago's WebHost uses; the old minimum could not
     run the option description test, and Dependabot no longer proposes newer versions of it.
   ```

4. `docs/plans/006-dependabot-and-secret-scan-triggers.md`: insert after line 3 (the Status line), keeping the rest of
   the plan as the historical record:
   ```
   Correction (plan 008): docutils is not one of the project's own tools. It must match Archipelago's
   `WebHostLib/requirements.txt`, so it was pinned and removed from the `allow` list; only pytest and ruff remain.
   ```

5. Run `tools/dev.sh lint` and `tools/dev.sh test` (the changed requirements hash makes `tools/dev.sh` reinstall, which
   moves an existing `.venv` to docutils 0.22.4). Commit as `fix: pin docutils to Archipelago's WebHost version
   (plan 008)`.

Checked, no change needed:
- `CLAUDE.md:19` "Dependabot's pip updates are limited to the project's own tools" stays true (allow list = pytest,
  ruff). No edit, so no approval needed.
- `CHANGELOG.md:12-13` (plan 006 line) stays true: it says packages that must match Archipelago get no proposals.
- `docs/DEVELOPMENT.md` names neither docutils, Dependabot nor the requirements file (line 60 only says descriptions
  are rendered as reStructuredText).

## Regression test: none, and why
- The behaviour that matters is already pinned by `TestRenderedDescriptions`: it fails on the old minimum and passes
  on the pin (measured). What changes here is only which version gets installed.
- Comparing the pin with `.ap-core/WebHostLib/requirements.txt` would run in the `main` CI job too; a future WebHost
  bump there would turn that job red without anything in this project being wrong. It would also need the
  repository root from inside the world tests, which run from a copy in `.ap-core`.

Manual verification (coder, then tester; throwaway, nothing committed). Use the venv's pip
(`.venv/Scripts/pip.exe` on Windows, `.venv/bin/pip` elsewhere) with `AP_REF` at 0.6.8 (default):
1. After the change, `tools/dev.sh test -k TestRenderedDescriptions` → passes, and `pip show docutils` → 0.22.4.
2. `pip install docutils==0.21.2`, then `tools/dev.sh test -k TestRenderedDescriptions` → fails with
   `passed string "html" as "writer" parameter` (the requirements hash is unchanged, so `tools/dev.sh` does not
   reinstall).
3. `pip install docutils==0.22.4` to restore; step 1 passes again.
4. `python -c "import yaml; yaml.safe_load(open('.github/dependabot.yml'))"` → no exception.
5. `git diff --stat` shows only the four files above.

Affected — changed symbols, their direct callers/readers, shared data they write:
| Part | Covered by |
|---|---|
| `requirements-dev.txt` docutils line, read by `tools/dev.sh` `ensure_venv` | `tools/dev.sh test` (reinstalls); step 1 |
| `requirements-dev.txt` as `cache-dependency-path` in `ci.yml`, `tag.yml`, `release.yml` | the PR's CI run green |
| `test_options.py` `TestRenderedDescriptions` (only reader of docutils) | itself; manual steps 1-3 |
| `.github/dependabot.yml` `pip` entry, read by GitHub | step 4; manual after merge, see below |
| `CHANGELOG.md`, plan 006 note | manual: read the text |

Manual after merge (programmer): Insights > Dependency graph > Dependabot > `pip` > "Check for updates" lists only
pytest and ruff, and GitHub shows no config error for `.github/dependabot.yml`.

Decisions for the programmer: none
Follow-ups:
- When the minimum Archipelago version in `archipelago.json` moves, the docutils pin must follow
  `WebHostLib/requirements.txt` by hand, like the other pinned lines; nothing reminds you (same risk as plan 006).
