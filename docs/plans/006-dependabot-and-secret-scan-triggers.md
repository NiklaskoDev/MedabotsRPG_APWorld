# 006 — Dependabot scope and secret-scan push trigger

Status: implemented, GitHub checks pending (approved 2026-12-26: D1 A allow list, D2 A all branches with `workflow_dispatch`, D3 a CLAUDE.md)
Correction (plan 008): docutils is not one of the project's own tools. It must match Archipelago's
`WebHostLib/requirements.txt`, so it was pinned and removed from the `allow` list; only pytest and ruff remain.
Type: fix
Version impact: none — repository configuration only, nothing in the `.apworld` changes; no release.

## Goal
1. Dependabot stops proposing version updates for packages in `requirements-dev.txt` that must match Archipelago's
   own pins (the reason PRs 8, 9, 10 and 11 were closed). Updates for the project's own tools (pytest, ruff, docutils)
   and for GitHub Actions continue.
2. The secret scan in `.github/workflows/security.yml` runs on pushes. Today its push trigger lists only `main`, which
   this repository does not have, so it runs only on pull requests and weekly.

Out of scope: enabling the dependency graph (the programmer does that in the repository settings), renaming the
default branch, any other workflow (`ci.yml`, `tag.yml`, `release.yml`), changing pins in `requirements-dev.txt`,
turning Dependabot security updates on.

## Reuse
- `.github/dependabot.yml` — existing `pip` entry gets an `allow` (or `ignore`, see Decisions) block; the
  `minor-and-patch` group stays.
- `.github/workflows/security.yml` — only the `on.push` block changes; the trigger form copies `ci.yml`
  (`branches: ["**"]`), which already runs on push to all branches.
- No new files besides this plan, no new dependency.

## Code layout
- `.github/dependabot.yml` — limit the `pip` entry's version updates; rewrite its comment to say why.
- `.github/workflows/security.yml` — push trigger on all branches; keep the header comment accurate.
- `CHANGELOG.md` — one line under `## [Unreleased]`.
- `CLAUDE.md` *or* `docs/ai/versioning.md` — trigger description, depending on decision D3.

## Steps
Branch: `chore/dependabot-and-secret-scan` from the default branch.

1. `.github/dependabot.yml`, `pip` entry (recommended variant A; variant B only if D1 says so). Replace the comment
   above the entry and add the block between `schedule` and `groups`:
   ```yaml
   # Development requirements (requirements-dev.txt). Only the project's own tools get version
   # updates; every other line must match Archipelago's requirements.txt (setuptools: its
   # ModuleUpdate.py) and is changed by hand when the minimum Archipelago version moves.
   - package-ecosystem: pip
     directory: /
     schedule:
       interval: weekly
     allow:
       - dependency-name: pytest
       - dependency-name: ruff
       - dependency-name: docutils
     groups:
       minor-and-patch:
         update-types: [minor, patch]
   ```
   Variant B instead keeps the default scope and adds
   `ignore:` with one `- dependency-name: <name>` per Archipelago-matched line: colorama, websockets, PyYAML,
   jellyfish, jinja2, schema, bsdiff4, platformdirs, certifi, cymem, orjson, typing_extensions, pathspec, setuptools
   (no `versions`/`update-types` keys, so all versions of these are ignored).
   Leave the `github-actions` entry untouched.
2. `.github/workflows/security.yml`: change
   ```yaml
     push:
       branches: [main]
   ```
   to
   ```yaml
     push:
       branches: ["**"]
     workflow_dispatch: # a full scan by hand: push runs skip commits that arrive through a merge (D2)
   ```
   No `tags-ignore` needed: when only `branches` is given, tag pushes do not trigger the workflow. Change the header
   comment (line 3) to `# Secret scan on every branch push, every PR, weekly and by hand; dependency review on PRs.` Nothing else
   in the file changes (keep `fetch-depth: 0`, the `dependencies` job and its `if`).
3. `CHANGELOG.md`, under `## [Unreleased]`, add a `### Fixed` heading with:
   `- The secret scan now also runs on every push, and Dependabot no longer proposes updates for development packages
   that must match Archipelago's versions.`
   Reason: `docs/ai/versioning.md` requires a line for every change, and the 0.1.0 entry already lists the secret scan
   and Dependabot setup, so this keeps that history accurate.
4. Trigger documentation per D3 (recommended: CLAUDE.md). `docs/ai/versioning.md` §CI says
   `security.yml | push to main, every PR, weekly` (and `ci.yml | push to main, ...`), both wrong for this repo.
   `docs/DEVELOPMENT.md` does not describe the triggers of `ci.yml`/`security.yml` or Dependabot — no change there.
   - Option D3-a (recommended): in `CLAUDE.md` §Project "Deviations" append to the CI sentence:
     `` `ci.yml` and `security.yml` run on pushes to every branch (there is no `main`), and Dependabot's pip updates are
     limited to the project's own tools ``.
   - Option D3-b: edit the two rows in `docs/ai/versioning.md` §CI to `push to any branch, every PR, ...`.
5. Run `tools/dev.sh lint` and `tools/dev.sh test` (must stay green; nothing in Python changed). Commit as
   `chore: limit Dependabot pip updates and run secret scan on every push`, open a PR to the default branch.

## Tests
No unit tests: configuration only, nothing a pytest in `worlds/medabots_rpg/test/` could exercise. Verification:

Locally (before the PR):
- Both YAML files parse: `tools/dev.sh run` is for project scripts, so use the venv's Python directly, e.g.
  `python -c "import yaml,sys; [yaml.safe_load(open(f)) for f in sys.argv[1:]]" .github/dependabot.yml .github/workflows/security.yml`
  → no exception.
- Every name in `allow` (variant A) appears in the tooling section of `requirements-dev.txt`; with variant B every
  non-tool line of `requirements-dev.txt` appears in `ignore`.

On GitHub only:
- Opening the PR → the `Security` workflow runs twice for the PR branch (event `push` and `pull_request`); the
  `secrets` job log shows gitleaks called with `--log-opts=...` on the push run. This proves the push trigger.
- After merge → Actions shows a `Security` run with event `push` on the default branch, `secrets` job green.
- After merge → start `Security` by hand on the default branch: the `secrets` job scans the whole history (no
  `--log-opts`) and is green.
- Dependabot: Insights > Dependency graph > Dependabot > `pip` entry > "Check for updates". The update log should
  list only pytest, ruff and docutils as checked (variant A) or show the 14 names as ignored (variant B); no new PRs
  for the Archipelago-pinned packages. Also confirm GitHub shows no config error on `.github/dependabot.yml`
  (error banner in that tab and a failed "Dependabot" run in Actions otherwise).

## Decisions for the programmer
- **D1 — allow list or ignore list for the pip entry.**
  GitHub's options reference marks both `allow` and `ignore` as options that also shape security-update PRs
  (only `update-types` is documented as version-updates-only); `ignore` wins if a name is in both.
  - A: `allow` only pytest, ruff, docutils. A package added to `requirements-dev.txt` later is excluded by default, so
    it can never be bumped past Archipelago's pin by accident; a new *tool* must be added to the list or it gets no
    updates. Security-update PRs (if ever turned on) would also cover only these three.
  - B: `ignore` the 14 Archipelago-matched packages. New packages get updates by default, so a future
    Archipelago-matched addition must be remembered in the list or Dependabot proposes wrong bumps again.
    Security-update PRs would still cover new packages.
  - Effect today is the same for both: Dependabot security updates are off, and Dependabot alerts (once the
    dependency graph is on) are independent of `dependabot.yml`, so vulnerabilities in pinned packages are still
    reported. A security fix to a pinned package has to follow Archipelago anyway.
  - Recommendation: A — the failure mode is a missed tool update instead of a wrong PR, and the list is three lines.
- **D2 — push trigger for the secret scan.**
  gitleaks-action on `push` scans only the commits in the push payload (`first^..last`, `--first-parent --no-merges`;
  a single commit → `-1`; a push with no new commits, e.g. creating a branch at an existing commit, exits with
  "No commits to scan"). So push runs are cheap and incremental; the weekly scheduled run remains the full sweep.
  Gap: `--first-parent --no-merges` leaves out commits that reach a branch through a merge. This project often merges
  a fix branch locally and pushes only the result, so those commits would wait for the weekly run. `schedule` and
  `workflow_dispatch` runs scan the full history, so both options below also add `workflow_dispatch`.
  - A: `branches: ["**"]` (same as `ci.yml`). Every push scanned, any future branch name covered. Cost: a PR branch
    gets two runs per push (push + pull_request), as CI already does; free on a public repo.
  - B: list only the default branch by name. No duplicates, but the name must be edited on every rename — the exact
    failure that broke it now — and pushes to branches without a PR wait for the weekly run. (`$default-branch` only
    works in workflow templates, not in a repository's own workflow.)
  - Recommendation: A, with `workflow_dispatch`. GitHub push protection already blocks known secret types at
    push time; gitleaks on every push covers most of the rest at negligible cost, and the weekly or manual run covers merged commits.
- **D3 — where to record the triggers.** `docs/ai/versioning.md` is guideline-managed and describes the template's
  `main`-based triggers; this repo already records its CI deviations in `CLAUDE.md` §Project.
  - a: one sentence in the `CLAUDE.md` deviations line (step 4). Keeps `docs/ai/` identical to the guideline.
  - b: edit the `docs/ai/versioning.md` rows. Accurate in place, but differs from the guideline on the next update.
  - Recommendation: a. Note that `CLAUDE.md` is a protected file: the coder may only edit it with your approval of
    this plan.

## Risks / follow-ups
- Variant A: a new dev tool added later without an `allow` entry silently gets no Dependabot updates.
- When the minimum Archipelago version in `archipelago.json` moves, the pinned lines in `requirements-dev.txt` must be
  updated by hand from Archipelago's `requirements.txt` and `ModuleUpdate.py`; nothing reminds you.
- The `dependencies` job keeps failing on PRs until the dependency graph is enabled (programmer's task, unchanged).
- GitHub's docs state the security-update effect of `allow`/`ignore` only via the options marker, not in prose; it
  cannot be observed while security updates are off.
