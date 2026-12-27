# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Versions below `1.0.0` are **pre-releases**: the world works and has passed
a first multiworld play-test, but it has not yet been played by several people on their own machines.

## [Unreleased]

### Fixed

- The pre-release notices on the game page, in the release notes and at the top of this changelog no longer say that
  a multiworld play-test is still to come or that there are only a few checks; they name what is still untested: play
  by several people on their own machines.

## [0.6.0] - 2026-12-27

### Added

- **BREAKING** (the data hash changes: seeds and patches of an earlier version are refused, generate and patch again,
  also if you leave the option off): 8 trainer Robattle checks behind `trainer_robattles`, so the world has 56 checks
  (46 with the default options): a classmate in Riverview Public School, three trainers on Mt. Odori's left side, one up
  from the old woman's house (missable, reached only by water) and three in the Docks Warehouse (only after the ending).
  17 checks are now missable and 17 exist only after the ending. Only a win counts; a loss is a game over, as in the
  game, and sends nothing. The usual spoils of a won Robattle stay as they are: a random medapart, and a Rubberobo Medal
  after each warehouse fight. A YAML or the Chaos preset with the option on now gets these checks (the Chaos medapart
  goal of 80 is lowered to 55 instead of 47). The fights were won on the patched ROMs of
  all four versions, and with the client on Metabee USA.

### Changed

- A verified location row of category `battle` has no `neutralize` entry (a trainer Robattle has no scripted reward),
  and every other verified row must have one: the data check rejects both mistakes.

## [0.5.0] - 2026-12-26

### Added

- **BREAKING** (seeds and patches of an earlier version are refused, generate and patch again): 15 new checks, so the
  world has 48 (46 with the default options): medal 5, chest 34, boss 4, mini-game 2, gift 3. Three boss rewards (the
  Big Cave Maze fight with Gillgirl in Fort Fiyun, the castle cellar and the deep cellar, the last two in the new area
  "Castle Finale"), Kannie's two boxes on Mt. Odori and Nae's Medabot gift in the Research Center (the first gift
  checks), the Mt. Odori right side medal, and eight spots that exist only after the ending: the four Docks Warehouse
  pickups, a fourth Kodine Kingdom water maze pickup, the Ball Room medal (the Fiyun Stone trade stays as it is) and the
  two pickups of the Ninja House. 16 checks are missable (Kannie's boxes, Nae's gift and the right side medal are new)
  and 14 exist only after the ending, so with the story goal they only hold filler. The Medabots and parts those gifts
  gave are replaced by your items. Nae's second offer in chapter 8 gives nothing, because the gift is one check. All
  scripts were run on the patched ROMs of all four versions, and every spot was collected with the client on Metabee
  USA; the other three versions were not tried live.
- A `neutralize` entry in `locations.json` may list `by_version` scripts, which the patch blanks on one game version
  only (Nae's gift: one giver is empty in Metabee, another in Rokusho). `tools/analyze_rom.py` checks each ROM against
  its own version's scripts.

### Changed

- **BREAKING** (data hash): the new checks change the world's data.

### Fixed

- The battle logic's part gates no longer count spots after the ending as places for their parts. With a medal or
  medapart goal those spots are open, but they need the story's ending, which needs every gate, so the gates could ask
  for parts that were not found in time and a seed could fail to fill.

## [0.4.0] - 2026-12-26

### Added

- **BREAKING** (seeds and patches of an earlier version are refused, generate and patch again): 9 new checks, so the
  world has 33 (31 with the default options). The Rubberobo base entrance chests (two parts), the Kodine Kingdom flower
  garden (a Medabot) and water maze (three parts), the Castle's deep cellar medal, and two money chests of the base's
  medal room ($100 and $50). Three are missable (the castle medal, chapter 8 only, and the two medal room chests,
  chapter 5 only), and five exist only after the ending, so with the story goal they only hold filler (with a medal or
  medapart goal they are real checks, like the Ninja Park prize). In all, 12 checks are missable and 6 are after the
  ending. The $100 chest also blanks the step scene that takes the $100 back, so the player does not lose their own
  money. Their scripts and map objects are the same in all four ROMs (only the castle medal differs). Every
  script was started on the patched ROMs of all four versions, and every spot was collected by hand with the client
  connected on Metabee USA.

## [0.3.0] - 2026-12-26

### Added

- **BREAKING** (seeds and patches of an earlier version are refused, generate and patch again): 13 new checks, so the
  world has 24. Riverview - Old Factory Medal, Mt. Odori - Right Side Pickup ($1, only until the ferry scene of
  chapter 2 is over, so missable), Odoro Marsh - Lower Floor Pickup ($10), the Fort Fiyun factory and maze pickups
  (a Medabot and two parts) and seven pickups in the Castle's deep cellar (a part, a Medabot and five money boxes).
  Their scripts and map objects are the same in all four ROMs (only the Old Factory medal differs).
- **BREAKING:** two new story areas without maps, Fort Fiyun Return and Castle Finale, between the Kodine Kingdom and
  the Ninja Park (13 areas). The pickups that exist only from chapter 7 or 8 on belong to them (new optional
  `region` of a location row), so they cannot hold what an earlier area needs. With Battle Logic, the share of
  medaparts an area asks for is a little smaller than before, because the share grows with the area's position.
- `tools/analyze_rom.py` reads the map objects (position, chapters, step trigger) and reports, for chosen scripts or all
  scripts a location blanks, what they give, who else sets their flag and what they test before the reward
  (`--scripts`, `--locations`). `rom_versions.json` holds the object table offset of each version.

### Fixed

- **Missable checks are marked as missable.** The Broken Parts salvage, the arcade prize, the right locker trade and the
  Rubberobo medal room and Fort Fiyun chests (eight checks) exist only in some chapters, but any of them could hold a
  progression item, which is lost for good if the chapter is left. They now hold only filler unless **Include Missable
  Locations** is on. The Spreader the right locker trade needs is always in the pool, also while that spot only holds
  filler, so a YAML with only default options generates; battle gates count only the spots that can hold parts.
- The secret scan now also runs on every push, and Dependabot no longer proposes updates for development packages
  that must match Archipelago's versions.
- A generation test that sometimes failed at random now gives the same result on every run.
- The development requirements pin docutils to the version Archipelago's WebHost uses; the old minimum could not
  run the option description test, and Dependabot no longer proposes newer versions of it.

## [0.2.0] - 2026-12-26

The first version that can be played on a real ROM: every memory address and location is confirmed in BizHawk, and the
story was played through to the credits on Medabots: Metabee Version (USA).

**BREAKING:** seeds and patches made with an earlier version are refused. Generate and patch them again, and check your
YAML for the two renamed locations below.

### Added

- **Verified memory map**: event flags, medapart counts, the medal case, money, the safe-to-deliver and in-battle
  states. Medals are delivered as complete medal records built like the game builds them, from the medal table in the
  player's ROM.
- **Verified locations**: Nae's medal room, the Odoro Marsh broken parts room, the right locker trade on Medabot
  Island, a Rubberobo medal room chest and all four Fort Fiyun chests. Locations can be detected by an event's done
  flag or its value, and new location status `absent` marks spots that turned out not to exist.
- **Verified** Squidguts, the Medabot Island arcade prize and the Ninja Park hide-and-seek prize, so every existing
  location is verified. The calibrated addresses were also checked on Rokusho (Europe).
- **Verified story goal**: the ending's event 147, set only by the three ending scripts once the staff roll has played
  and Ikki is home. New `goal_status` in `regions.json`; the world counts as verified only once the goal is. A new
  detection type `byte_at_least` reads one byte of a table.
- **Ambush trap**: forces a random Robattle through the game's encounter step counter. An optional table can name the
  value that switches it on.
- State entries in `memory_map.json` may list several conditions that must all hold.
- `tools/analyze_rom.py` lists every reward script by number, with what it gives and the flags it sets.
- AI coding guideline (`CLAUDE.md`, `AGENTS.md`, `docs/ai/`, `docs/plans/`, `.claude/agents/`), a secret scan and
  dependency review workflow, Dependabot for GitHub Actions and the development requirements, and a PR template.
- **Battle Logic counts only medaparts that fit Ikki's first Tinpet.** A part only fits a Tinpet of its own gender and
  his first one is male (found in the play-test). New item group *Usable Medaparts*; parts of the other gender stay in
  the pool but no longer open areas. The genders (`bot_genders` in `game_tables.json`) are read from a ROM by
  `tools/analyze_rom.py`, which works out the part table's record order on its own; they are now filled in from all
  four English ROMs (94 male and 26 female models), so 376 of the 480 parts count. This changes the data, so seeds and
  patches made before it are refused: generate and patch them again.
- **An Ambush waits for random encounters.** Received in a town or indoors, it is now armed only once the player is on
  a map with random encounters (new optional memory-map entry `encounter_area`), instead of being lost on the next map
  load.
- **Traps count only real Robattles.** The B menu's Medabots and Medaparts screens share two sub-scenes with a
  Robattle, so closing them counted as a battle ending and could use up a harsh Ambush's second fight. A battle now
  counts once a sub-scene only a Robattle uses was seen (new optional memory-map entry `battle_scene`).

### Changed

- The identity block and every blank-memory check use `0x00`, how all four ROMs pad their free space. Before, every
  real ROM would have been refused.
- Script rewrites name the event script and the reward opcodes (`{"scripts": [...], "opcodes": [...]}`) and blank
  those instructions with the game's no-op, instead of a byte offset that differs between Metabee and Rokusho. The
  patch format is now 2.
- Items are only delivered in the field with no event running, never in a battle, a menu or at the title screen.
- The story order in `regions.json` is confirmed against the game's chapters.
- The generation gate uses the same rule as the patcher (memory map, goal and every location verified). The shipped data
  passes it, so seeds no longer need `allow_unverified_build`.
- Money pouches add $10, $50 and $200 instead of $2, $10 and $50 (the game keeps money in cents), in line with the
  game's own chests and prizes.
- *Rubberobo Base - Medal Room Medal* is now *Rubberobo Base - Medal Room Chest* (the room holds money).
- The patch format is now 3 (it lists the bug fixes it repairs).
- *Ninja Park - Hide & Seek House Tour Prize* is now *Ninja Park - Warehouse Rubberobo Chase Reward*: the hide-and-seek
  tour is the contest in the Ninja House, while this prize is for chasing the Rubberobos out of the warehouse. The ID
  stays 20013; YAMLs that name the old location must use the new name.

### Fixed

- Choosing **New Game** made the client report every check and the story goal. The game fills its RAM, the event flags
  included, with `0xFF` as soon as New Game is chosen, and the client read the flags on every tick. They are now read
  only while the game is in the field and the flag table is not all `0xFF`. New required memory-map state `in_field`.
- After connecting to the wrong server once (the "different multiworld" error), the client stayed stopped even when you
  connected to the right one, until it was restarted. A stop now lasts only for the connection that caused it.
- The game page promised that loading an older save gives everything back; parts and medals come back, money received
  since does not. It now says so.
- `tools/dev.sh` did not find a virtualenv made by a Windows Python (programs in `Scripts\`), so it would have created
  it again on every run in Git Bash.
- `tools/analyze_rom.py` decoded the battle table's pointers as battle records.
- **The right locker trade on Medabot Island needs a Spreader.** Its partner only trades for a Spreader (Churlybear
  head) and takes it (found in the play-test), but logic treated the check as open, so a seed could hide progression
  behind grinding random battles for one. The location now requires `Head: Spreader (Churlybear)`, which is always in
  the item pool when chests are shuffled and counts as progression. Items a location requires are now always placed in
  the pool. This changes the data, so seeds and patches made before it are refused: generate and patch them again.
- **The Ninja Park prize waits for a finished tour.** The ending's script 157 marks the prize's event done, so the check
  was sent on waking up after the ending (found in the play-test). It is now sent only once the hide-and-seek tour is
  finished, whatever the result (new detection type `all`, here events 2018 and 1971). The park exists only after the
  ending, so the location now requires Story Complete and holds only filler when that is the goal. This changes the
  data, so seeds and patches made before it are refused: generate and patch them again.
- **The Ninja Park warehouse job can be started.** In the English releases the Rubberobo in front of the warehouse
  names an empty event script, so the scene that sends him inside never plays and the Ninja Park prize could not be
  reached (found in the play-test). The patch now points him at the missing scene (script 1964), and examining him
  starts it. Patching stops if the ROM does not hold the expected bytes exactly once. This changes the data, so seeds
  and patches made before it are refused: generate and patch them again.
- The notes of a pre-release no longer say that the game data is unverified and needs `allow_unverified_build`.

### Removed

- The two lockers and medal room that hold no reward and all shop purchases (buying records nothing) are `absent`;
  their IDs stay reserved. The Shop Purchases option currently adds nothing.

### Known limitations

- The medals Nae offers after her first one, later in the story, are lost: taking one gives neither a medal nor a check.
- Rokusho and the European versions had shorter tests than Metabee (USA). Their Ninja Park repair was checked by the
  patched bytes, not played.

## [0.1.0] - 2026-11-02

First pre-release. Everything that does not depend on the game's memory layout is implemented and tested; everything
that does is data that still has to be confirmed on a real ROM (see `docs/CALIBRATION.md`).

### Added

- **Archipelago world** for *Medabots: Metabee / Rokusho* (GBA, all four English ROM versions), named `Medabots RPG`.
- **YAML options** in six groups with WebHost presets (Casual, Standard, Chaos): goal (story complete, collect medals,
  collect medaparts), location categories (medals, chests, gifts, boss rewards, mini-games, shops, trainer Robattles,
  missable locations), item pool weights, version-exclusive items, battle logic, traps (percentage, per-trap weights,
  strength), received-item messages, and an explicit opt-in for unverified builds.
- **Items**: all 480 medaparts and 30 medals with permanent IDs, money pouches as filler, and four traps (Money Drain,
  Rusty Armor, Medal Nap, Ambush).
- **Logic**: a chain of eleven story areas with *cleared* events, plus optional battle logic that gates areas behind a
  share of the medaparts, capped so a gate can never make a seed unbeatable.
- **Safety nets**: generation refuses unverified data unless opted in; patching refuses unsupported, already-patched or
  mismatched ROMs and only overwrites script bytes it recognises; the client delivers only in a safe game state with
  guarded writes, is idempotent (loading an older save repairs itself) and refuses a ROM that belongs to another seed or
  another version of the world.
- **BizHawk client** built on Archipelago's connection logic, which supports `ws://`, `wss://`, bare `host:port`
  (with automatic fallback to `wss://`) and `archipelago://` links.
- **Developer tools**: `tools/analyze_rom.py` (ROM version, tables, battles, event scripts, free space),
  `tools/ramdiff.py` and `tools/lua/dump_ram.lua` (finding flags and memory tables), `tools/dev.sh`.
- **Documentation**: design, development and calibration guides, the game page and a setup guide.
- **GitHub Actions**: CI on Archipelago 0.6.8 (Python 3.11 to 3.13) with a non-blocking check against Archipelago's
  development branch; a manually run **Tag a release** workflow that derives the tag from `world_version`, checks the
  changelog, lint and tests, pushes an annotated tag and publishes the release; and a **Release** workflow that builds
  the `.apworld` and creates the GitHub release (also usable for an existing tag).

### Known limitations

- Check locations are *candidates* inferred from documented map names, and every memory address is unknown. A seed can
  only be generated with `allow_unverified_build: true`, and the game cannot be played from it until calibration.
- Enemy shuffling, starting-Medabot choice, DeathLink and collection-milestone checks are designed for but not
  implemented.
