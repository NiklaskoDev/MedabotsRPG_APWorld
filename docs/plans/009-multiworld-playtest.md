# 009 — The multiworld play-test before 1.0.0

Status: approved (2026-12-26, with the recommended choices for P1 to P3, D4, D5 and D7)
Type: test run (play-test, no product code)
Version impact: none. The world stays `0.2.0`; only `docs/PLAYTEST.md` and `docs/PLAYTEST_RESULTS.md` change. No
CHANGELOG entry (the eight earlier runs added none); a fix found here gets its own plan and entry. `1.0.0` is not part
of this plan and is never released without the programmer's word.

## Goal
Close every P0 and P1 case of [PLAYTEST.md](../PLAYTEST.md) that no run has cleanly passed, and play the first real
multiworld: two Medabots clients and A Hat in Time connected at once, items and progression crossing games in both
directions, release, collect, hints and two goals. Afterwards only exit-criteria paperwork and Step 6 remain.

Out of scope: playing the story to the end again (GL-1 and GL-2 passed in run 8), new features, any code change.

## Coverage (latest state per case; later runs override earlier ones)

| ID | Pri | Latest state | Closed in |
|---|---|---|---|
| GP-5 | P0 | Partial (run 1): music unchecked; Metabee EU, Rokusho US/EU only to the intro, with a client | S3, S4 |
| CN-3 | P0 | Not run | S4 |
| SV-8 | P0 | With-save variant only on Metabee USA (run 2) | S4 |
| TR-8 | P0 | Partial: waited in the B menu (run 1) and a Robattle (run 2); dialogue, chest, cutscene, shop never | S2 |
| LC-4 | P0 | Pass **with a cheat** (run 5, win forced via `0x03005349`); the case asks for a real win | S2 |
| CV-1 | P0 | DG-7, TR-3, two locations not done on Rokusho EU; its passed parts date from `0.1.0` | S3 |
| NG-1 | P0 | Not run | S5 |
| DG-11 | P1 | Not run (arcade, warehouse job) | S2, S5 |
| TR-2, TR-4, TR-6 | P1 | Not run | S2 |
| TR-9 | P1 | Retest of the `battle_scene` fix not run | S2 |
| LC-10 | P1 | Partial (runs 5, 7). Rosewood medal room is done; only shop purchases are missing, see below | S5 |
| LC-11 | P1 | First half passed (run 4); the second half only seen with a trap for the console stand-in | S2, S3 |
| CV-2 | P1 | Pass without a location (run 1) | S4 (D4) |
| IT-7 | P2 | Partial (run 1); not needed for the exit criteria, folded into Seed V at no cost | S4 |

GP-5's music point depends on D7. LC-10 done: Rosewood medal room (run 7), left locker and island shop (run 5),
ant-tunnel shop (run 7). Missing: a purchase in the Medashop (3 floors), the Medamall (2 floors), the Medaropolis area 3
shop, Kodine and the Ninja Park.

Passed only with a shortcut, and why that does not matter:

* DG-6 and DG-13 (run 2): a trainer Robattle started by script number, ended with the armor hold. The client gates on
  main mode and sub-scene, which a script-started battle sets the same way. Re-observed once at Squidguts in S3 anyway.
* LC-5 (run 5): the Spreader came from `/send`. Plan 002 made the trade require it; S2 now gets it from another game.
* LC-9: the best result was played with script 1964 started by hand (run 8); the patched build was checked without it
  (one result). The fix changes only the Rubberobo's record byte, not the result branches.
* GL-1 (run 8): Plate Beam came from `/send`. Not a world matter: a random Kappalord drops it at the door.
* SV-9 (run 2) is partial, but "checks already made are not sent twice" was shown by LC-1's save and reload. No action.
* GL-5 is for repeats only; GL-1 passed. No action.

New entries needed in PLAYTEST.md: a section *12. Multiworld* (MW-1 to MW-7, S0 step 1). CN-3 needs no change.

## Who plays what, and how natural (D1, decided)

* **Bee** (Metabee USA) and **Roku** (Rokusho Europe): the agent, each EmuHawk with its own copy of the BizHawk folder
  (own config and SaveRAM) and its own copy of the kit. The programmer's BizHawk is not touched.
* **Random encounters stay on** in every session: TR-3/4/6/9, DG-7 and NG-1 need them, and a player has them.
* Bee: Auto fights with the armor cheat are allowed and logged per fight; the client reads neither battle stats nor the
  cheat's bytes. LC-4 is a real win: no cheat on the result byte; retries from a savestate before the game are allowed
  and logged.
* Roku: real Auto fights where practical (chapters 0 to 2 are the game's easiest), the armor cheat only after a loss,
  logged per fight. Being agent-played, Roku shows nothing about how the game feels to a person, so a no-cheat rule buys
  little; real fights still show the natural battle flow, including a lost battle's soft reset with the client on.
  Roku starts from New Game: the kit walked the intro on Rokusho EU before, its later routes are Metabee USA's and are
  checked on the way.
* **Hat** (A Hat in Time): the programmer, by hand, only chapter 1. The server console (agent) stays the stand-in for
  injected traps and probes.

## Third game (D6, decided)

**A Hat in Time** with the setting below: no act randomizer, normal logic, no DLC, no Death Wish, Death Link off,
no traps, chapter 1 (Mafia Town) as the free start, hats as single items. The programmer's older player file is not
reused: it has Death Link (Medabots has none) and random acts would make the chain unpredictable. Hat's own goal is not
needed (MW-7 uses Bee's and Roku's goals). **Fallback** if AHIT cannot be set up: APQuest (bundled, about 20 seconds a
game) with Sword in Bee's arcade, Key in Bee's locker, Bee's Spreader in *Bottom Right Room Left Chest* and Bee's medals
in *Top Left Room Chest* and *Right Room Enemy Drop* (that version generated ten times with all placements).

## Seeds

Generate each from a folder holding only its YAMLs, with the release asset installed (S0 step 4):
`ArchipelagoGenerate --multi <N> --player_files_path <folder> --plando "bosses,items" --spoiler 3`.
`--multi` is needed because host.yaml says 2 players; `--plando` on the command line leaves host.yaml untouched.

**Seed M** (3 slots). The chain, each step needed by a rule (AHIT `Locations.py` `required_hats`, enforced by `Rules.py`
`can_use_hat`, which with `HatItems` on means owning that hat item; Medabots `locations.json` 20006 `requires`):

1. Bee wins the arcade (20004) → Hat receives **Brewing Hat**.
2. Hat breaks *Mafia Town - Blue Vault Brewing Crate* (`required_hats=[BREWING]`) → Bee receives its **Spreader**.
3. Bee trades at the right locker (20006, requires the Spreader) → Hat receives **Ice Hat**.
4. Hat opens *Mafia Town - Ice Hat Cage* (`required_hats=[ICE]`) → Bee's first goal medal.
5. Bee's second goal medal lies in *Mafia Town - Docks Chest* (no rule); Hat leaves it closed for `!release`
   (S2 step 9).

All three Hat locations and *Welcome to Mafia Town - Umbrella* are in act 1's reach (`Regions.py`: "Mafia Town Area"
is entered from "Welcome to Mafia Town", which has no rule; chapter 1 costs 0 Time Pieces as the starting chapter).
Bee's and Roku's goals are short on purpose: the ending is proven, the multiworld part needs only goals that reach the
server and trigger release. Roku's three goal medals sit in its own Fort Fiyun chests, out of reach in this run. A
collect also takes a player's items from its own world (`collect_player`), so Roku's goal completes with its `!collect`
in S2 step 9, and not before.

```yaml
name: Bee
game: Medabots RPG
Medabots RPG:
  goal: collect_medals
  goal_medal_count: 2
  medal_weight: 0              # the pool then holds exactly the two goal medals
  shuffle_minigame_prizes: true
  battle_logic: "off"          # the plando chain is Bee's only progression; IT-8 tested Battle Logic
  trap_percentage: 30
  trap_strength: harsh         # TR-2, TR-4, TR-9
  receive_item_messages: all
  plando_items:
    - items: {"Head: Spreader (Churlybear)": 1}
      locations: ["Mafia Town - Blue Vault Brewing Crate"]
      world: Hat
      force: true
    - items: {Medals: true}
      locations: ["Mafia Town - Ice Hat Cage", "Mafia Town - Docks Chest"]
      world: Hat
      force: true
    - items: {Medaparts: true}
      count: 1
      locations:                   # LC-11: an item for Bee found in Roku's game
        - "Research Center - Nae's Medal Room Medal"
        - "Odoro Marsh - Squidguts Battle Reward"
      world: Roku
      force: true
```

```yaml
name: Roku
game: Medabots RPG
Medabots RPG:
  goal: collect_medals
  goal_medal_count: 3
  medal_weight: 0
  shuffle_minigame_prizes: true
  battle_logic: standard
  trap_percentage: 30
  trap_strength: normal
  receive_item_messages: all
  plando_items:
    - items: {"Head: Spreader (Churlybear)": 1}
      locations: ["Welcome to Mafia Town - Umbrella"]      # LC-11: an item for Roku found in another game
      world: Hat
      force: true
    - items: {Medals: true}
      locations:
        - "Fort Fiyun - Four Chest Room Chest 2"
        - "Fort Fiyun - Four Chest Room Chest 3"
        - "Fort Fiyun - Four Chest Room Chest 4"
      force: true
```

```yaml
name: Hat
game: A Hat in Time
A Hat in Time:
  EndGoal: finale
  ActRandomizer: "false"
  LogicDifficulty: normal
  StartingChapter: 1
  LowestChapterCost: 2
  HighestChapterCost: 15
  HatItems: true               # hats are single items instead of yarn, so the plando can name them
  UmbrellaLogic: false
  StartWithCompassBadge: true
  EnableDLC1: false
  EnableDLC2: false
  EnableDeathWish: false
  TrapChance: 0
  death_link: false
  plando_items:
    - items: {Brewing Hat: 1}
      locations: ["Medabot Island - Arcade Prize"]
      world: Bee
      force: true
    - items: {Ice Hat: 1}
      locations: ["Medabot Island - Surprise Site Right Locker"]   # needs the Spreader from Hat
      world: Bee
      force: true
```

Item counts: with `HatItems` the pool has no yarn and one each of the five hat items (`Items.py` `create_itempool`),
so both plandoed hats come from the pool; the only precollected item is the Compass Badge; the Spreader is always in
each Medabots pool while chests are on; `medal_weight: 0` leaves exactly the goal medals (`items.py`
`build_item_pool`).

Dry run (2026-12-26, Archipelago 0.6.8 from source with the v0.2.0 release asset, in a temporary folder): Seed V and
eight Seed M generations succeeded, each with every placement. The first Seed M was then played through on a local
server with simulated clients, in the order of S2: each item came once, Roku's goal was reached by its `!collect`,
Bee's by Hat's `!release`. By then nothing was left for Bee's automatic collect; its automatic release had items.

Accept the seed only if the spoiler shows all ten placements (two hats in Bee; Bee's Spreader and two medals in Hat;
Roku's Spreader in Hat; Roku's three medals in Fort Fiyun; one part for Bee in Roku's LC-1 or LC-3), Hat's chapter 1
cost 0 and no act shuffle. Otherwise take the next `--seed`.

**Seed V** (other versions, 3 slots, fresh server for SV-8):

```yaml
name: MetaEU                   # second file name: RokuUS, third file name: RokuEU
game: Medabots RPG
Medabots RPG:
  goal: story_complete
  shuffle_minigame_prizes: true
  battle_logic: standard
  include_version_exclusives: true   # IT-7
  trap_percentage: 30
  trap_strength: normal
  receive_item_messages: all
```

**Servers.** Seed M runs on a local server the agent starts and types into, reached by Hat's client on the same PC or
the home network (P3): `ArchipelagoServer --port 38281 --release_mode auto-enabled --collect_mode auto-enabled
--hint_cost 0 <seed zip>`. `auto-enabled` keeps the default automatic release and collect on goal and also allows the
commands by hand; hint cost is core behaviour, so 0 keeps the hint case about names and display. Seed V runs locally for
S4 steps 1 to 3, then a copy on the programmer's encrypted server for CN-3 (S4 step 4). The agent never enters a
password or handles a certificate or key.

## Rules for every session

* Start a Medabots slot either from New Game or from a kit savestate **loaded into the newly patched ROM before its
  client connects**. Read and record which of the 11 location flags and event 147 the state already holds, and the
  Spreader count: those checks are sent on connect (seen again on 2026-12-26: ten set locations were sent) and are no
  evidence. A state is valid for a case only if that case's flag is still clear. Medals in RAM do not count for a
  collection goal (the client counts received items).
* After Bee's goal its remaining locations are released, so any later savestate is then valid (nothing left to send).
* Each probe: note the four RAM-watch values from PLAYTEST.md *Setup*, the server line and the client log line.
* Never `/send` a medal to Bee before its goal, and to Roku only IT-3's one before S2 step 9: they count for the goals.
* Stop: a **P0 defect** stops the run and goes to the hotfix path (`docs/ai/hotfix.md`); after a fix that changes data,
  regenerate and repatch both seeds and restart the affected session. A P1 defect is recorded and the run goes on unless
  it blocks. An environment failure (ports, client, AHIT mod) gets two attempts, then stop and ask the programmer.

## Steps

### S0 Preparation (no play)
1. Add PLAYTEST.md section *12. Multiworld* with these cases (priorities: decision D5).

   | ID | Pri | Case | Expected |
   |---|---|---|---|
   | MW-1 | P1 | Two Medabots clients (two EmuHawks) and the other game online at once | Own slot each, no cross-talk |
   | MW-2 | P0 | An item found in Medabots for the other game | Arrives in the other game once |
   | MW-3 | P0 | An item for Medabots found in the other game | Arrives once, `Received … from <player>` |
   | MW-4 | P0 | Progression crossing games both ways | Each side waits until the other sends, then goes on |
   | MW-5 | P1 | Release and collect: automatic on goal, and by hand | Each item once; later play re-sends nothing |
   | MW-6 | P1 | `!hint` from a Medabots client and from the other game | Item and location names right in both |
   | MW-7 | P0 | Two goals reached | *Goal Complete* once per slot, also after a restart or reload |

2. Agent: back up host.yaml and the listings with hashes of `custom_worlds` and of the files Archipelago writes in its
   user folder; make the two BizHawk folder copies. Programmer: back up AHIT's save files, switch AHIT to the `tcplink`
   beta, subscribe to the Archipelago workshop mod and turn on the developer console (AHIT setup guide).
3. `git diff --stat v0.2.0..HEAD -- worlds/` may list only `worlds/medabots_rpg/test/`; anything else: stop and ask.
4. Download `medabots_rpg.apworld` from the v0.2.0 GitHub release, check its `archipelago.json` says `0.2.0`, install it
   into `custom_worlds` (no other Medabots copy there). The Launcher must list *BizHawk Client* and the AHIT client.
5. Generate Seeds M and V, check the spoiler rules above, patch Bee → Metabee USA, Roku → Rokusho EU,
   MetaEU → Metabee EU, RokuUS → Rokusho US, RokuEU → Rokusho EU.

### S1 Start and smoke (Roku's delivery in play is still unproven)
Start: Seed M server fresh; Roku's ROM played offline from New Game for 10 minutes first (GP-5 on Rokusho EU: text by
screenshots; music per D7), then saved in game.
1. Start order as tested on 2026-12-26: EmuHawk A (Bee, from the chosen start state, S2 step 1), its client; EmuHawk B
   (Roku), its client. Starting both emulators first and then the clients one after the other also works: the second
   client times out on 43055 once and pairs with 43056 by itself. Record the ports. Then the programmer starts AHIT's
   client, connects as Hat and creates a new save file.
2. `/send Bee "Money Pouch (Small)"`, then `/send Roku "Money Pouch (Small)"` with Roku walking in the field: each
   wallet rises once, the other not.
3. Pass (MW-1): three slots joined, each client its own slot, no cross-talk.

### S2 Bee: traps, the cross-game chain, goals (agent on Bee; the programmer on Hat)
Start: the latest kit savestate before the arcade win and the locker trade (event 494 below value 2, event 606 at 0,
no Spreader owned), or New Game with the kit's routes if none qualifies. Roku stays connected in the field.
1. Record the start state per the rules. Connect Bee.
2. MW-6: Hat `ap_say !hint Brewing Hat`, Bee `!hint Head: Spreader (Churlybear)`, Roku `!hint` one Roku item the spoiler
   puts in Bee's or Hat's world. Each hint names the right item, finder and location in every client.
3. Hat takes *Welcome to Mafia Town - Umbrella*: Roku's Spreader arrives in Roku's game once and not in Bee's (LC-11).
4. On an encounter map (`0x03006409` = 1), TR-9 first (the changed code), then TR-4, then TR-2 ($ before and after in
   the field, then once with the B menu open). TR-8: a Money Drain held in NPC dialogue, in a chest's text, in a
   cutscene and in a shop menu, and an Ambush received in a cutscene: each waits and applies once.
5. On the way through Medabot Island, TR-6: an Ambush right before a scripted scene on an encounter map; record when
   it fires and whether the scene still plays.
6. Arcade: DG-11 (a pouch sent during the game waits, arrives once). LC-4: a loss sends nothing, then a real win sends
   "Medabot Island - Arcade Prize" once and Hat receives the Brewing Hat (MW-2).
7. Bee talks to the trade partner (script 606) with no Spreader: she only asks, nothing sent (MW-4, Medabots waits).
8. Hat breaks the Blue Vault Brewing Crate: the Spreader arrives in Bee's game (MW-3). Bee trades: LC-5 as in
   PLAYTEST, and Hat receives the Ice Hat (MW-4, the other game waited). The Spreader comes back within seconds.
   **Pause here until S3 is done.** A collect takes every item of that player out of the other games at once: Roku's
   would leave nothing for S3 step 4, and Bee's (automatic on its goal) would mark Roku's locations as checked.
9. MW-5 by hand, in this order so that each step still has items to move:
   * Roku `!collect`: its items left in Bee's, Hat's and its own world arrive in Roku's game once. Its three medals are
     among them, so Roku's goal completes (MW-7) and its automatic release follows.
   * Hat opens the Ice Hat Cage: Bee's first medal, no goal yet.
   * Hat `ap_say !release` with the Docks Chest still closed: Bee's second medal arrives and completes Bee's goal, also
     if Bee is in a menu (MW-7). Bee's automatic release and collect follow (MW-5).
   Nothing arrives twice in any game. The programmer is done here.
10. Restart Bee's and Roku's clients and reload a savestate from before each goal: still one *Goal Complete* per slot.

Record: server log in full, the three client logs, the RAM values per probe, every fight with or without the cheat.
Pass: every case named above passes. Stop: as in the rules; if the chain stalls (an item does not arrive), do not
unblock it with `/send` before the cause is recorded.

### S3 Roku: play on Rokusho Europe (agent; alongside or after S2 steps 1 to 8, before step 9)
Start: S1's save. Connected throughout. Fights as in *Who plays what*.
1. Re-observe on `0.2.0` with one `/send` each: DG-1, DG-4, IT-1, IT-3, IT-5, TR-1.
2. Play the story to Odoro Marsh as in runs 3 and 4 (route notes in PLAYTEST_RESULTS.md). On the way: DG-7 (a pouch
   during a random Robattle), TR-3 (`/send Roku "Ambush Trap"` on an encounter map), DG-6 (a pouch during Squidguts).
3. The first locations reached (normally LC-1, LC-3, LC-2) with PLAYTEST's location checks, at least two and as far as
   the one that holds Bee's item.
4. LC-11's second half: that item arrives only in Bee's game. (The way to Roku was S2 step 3.)

Pass: CV-1 complete on Rokusho EU, DG-6 re-observed, LC-11 complete.

### S4 Other versions (agent, one EmuHawk at a time)
Start: Seed V on a fresh local server. For each of MetaEU (Metabee EU), RokuUS (Rokusho US), RokuEU (Rokusho EU):
1. GP-5 rest: 10 minutes from New Game without a client; then make the first in-game save the game offers (the kit's
   save helper failed on a first save in run 2; then by hand with the kit's button commands).
2. SV-8 with a save: connect, title, New Game over the save, the confirmation prompt, the first ten minutes. No check
   and no goal sent.
3. MetaEU and RokuUS only, CV-2: IT-1, IT-3, IT-5 by `/send`, IT-7 with a part of the other version, and one location
   per D4.
4. CN-3: the programmer hosts a copy of Seed V on the encrypted server (P1, P2). The agent connects RokuUS's client with
   `wss://<host>:<port>`: it joins, encrypted, and sends the location from step 3 to that server; the programmer types
   `/send RokuUS "Money Pouch (Small)"` there and it arrives once.

Pass: SV-8 on all three, CV-2 on two, CN-3.

### S5 Bee long play (agent; after S2 step 9, so every savestate is valid)
1. NG-1 from a chapter-4 Medaropolis savestate: at least 60 minutes connected with encounters on, a `/send` about once
   a minute (parts, medals, pouches, traps in turn); buy one item in each Medashop floor, both Medamall floors and the
   area 3 shop (LC-10). Then save in game, close BizHawk, reopen, load: no crash, softlock or lost item.
2. From the `kodine` savestate buy in the Kodine shop; from a state after the ending buy in the Ninja Park souvenir shop
   and play the warehouse job with a pouch sent during it (DG-11). Nothing is sent by any purchase.

### S6 Restore and record
1. Remove the apworld from `custom_worlds`, restore host.yaml, compare the listings with S0 step 2; delete the BizHawk
   folder copies once their logs are saved. The programmer restores AHIT's beta setting and save files if wanted.
2. Write the ninth run at the top of PLAYTEST_RESULTS.md in the earlier runs' form: build (release asset `v0.2.0`),
   seeds, one table per session (ID, result, observed), the shortcuts, defects (D5 onward), "Still open", and "How
   the setup was changed and restored". In PLAYTEST.md update the status line (nine runs, first multiworld) and the
   findings table; the case tables keep their empty Result column as before.

## Explicitly not tested
How the game feels to a person (both Medabots slots are agent-played); DeathLink (Medabots has none, AHIT's is off);
Rusty Armor and Medal Nap in seeds, shopsanity and trainer Robattles (no locations), enemy shuffle and the starting
Medabot (do not exist); the full story again; AHIT's own goal; players on separate machines over the internet (only
CN-3); more than one other game, item links, `!remaining`, trackers; other Archipelago or BizHawk versions; Japanese
ROMs; Battle Logic difficulty; the open-text-box gap of DG-2 (accepted); music by ear if D7 is a.

## Exit criteria that remain after this plan passes
* Exit criterion 3 of PLAYTEST.md: write the accepted deviations into CALIBRATION_NOTES.md and, where a player notices,
  the game page; the wallet cap and what the game's text says after a removed reward are not on the game page yet.
* The open design decision from runs 5 and 7: Nae's second and third medals are lost (LC-1 finding).
* A recorded decision for every P1 that did not pass.
* Then Step 6 of CALIBRATION.md (`1.0.0`, changelog, pre-release notices), only on the programmer's word.

## Decisions

Made (2026-12-26, the programmer): **D1** the agent plays both Medabots slots, the programmer the third game. **D3**
the programmer's own server with a public certificate for CN-3 (archipelago.gg dropped). **D6** A Hat in Time, APQuest
as fallback. **D2** follows from D1: the agent runs S3 alongside S2 steps 1 to 8 or after them; steps 9 and 10 wait.

Open, for the programmer:
- **P1 Encrypted server.** Host name and port, running Archipelago 0.6.8's MultiServer with `--cert`/`--cert_key`. It
  does not need the apworld (the seed file carries the data; checked in the dry run). No server password, or the
  programmer types it into the client.
  Recommendation: as described.
- **P2 Who runs Seed V there.** a) the programmer uploads the seed zip (the agent hands over its path), starts the
  server and types the one `/send` of S4 step 4; b) the agent gets console access there. Recommendation: a.
- **P3 Where AHIT runs.** a) the same PC as both BizHawks, connecting to `localhost:38281`; b) another PC at home,
  connecting to this PC's LAN address (the programmer allows port 38281 through the firewall). Recommendation: a if the
  PC runs all three smoothly (EmuHawk's *Run in background* is on, the kit drives inputs through Lua, not the keyboard);
  otherwise b.
- **D4 CV-2's location.** a) start LC-1's script 236 or LC-2's script 384 with the kit from an early state (tests the
  version's patched bytes, as run 5 did for LC-6 to LC-9; the risk on these versions is the patch offsets, not the
  story); b) play to LC-1 naturally on both versions. Recommendation: a, recorded as a shortcut.
- **D5 Priorities of MW-1 to MW-7** as in S0 step 1 (MW-2, 3, 4, 7 are P0: they are what a multiworld is; two
  emulators on one PC is an unusual setup, so MW-1 is P1). Recommendation: as listed.
- **D7 GP-5's music.** a) accept it by GP-3's byte diff (the patch touches no audio data); b) the programmer listens to
  a minute of each patched version. Recommendation: a (the agent cannot listen).

## Risks / follow-ups
- Roku's delivery while walking was not yet seen with two emulators (Roku sat at the title); S1 step 2 checks it first.
- The kit's savestates come from older seeds; a wrong start state makes a natural case worthless, hence the start rules.
- That the three Hat locations can be reached during *Welcome to Mafia Town* is read from AHIT's logic, not seen in
  the game; if one cannot, the programmer takes it in the next Mafia Town act (the same "Mafia Town Area").
- The kit's routes past the intro are untested on Rokusho EU; a route that does not replay is walked step by step.
- The dry run used the source release; the installed program has more worlds, so a given `--seed` may differ. The
  acceptance rules in *Seeds* decide, not the number.
