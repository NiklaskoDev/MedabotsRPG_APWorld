# Calibration notes

The record [CALIBRATION.md](CALIBRATION.md) asks for: every address, flag and location that was confirmed, on which ROM,
and how. Calibration took place on 2026-11-02 with BizHawk 2.9.1 (mGBA core) and the four English ROMs.

**Method.** Addresses were first read out of the game's own code (Thumb disassembly of the routines named below), then
confirmed in the running game: a Lua script in BizHawk paused the game between commands, started event scripts and
read and wrote memory, so each finding was observed changing as predicted. Ranges are Metabee (USA) ROM offsets unless
stated otherwise; the code is identical in all four versions apart from shifted data.

## Step 0: the four ROMs

| ROM | event_scripts | script bank | medal table | identity block `0x7FF000` |
|---|---|---|---|---|
| Metabee (USA) | `0x76CC8C` | `0x764C8C` | `0x3B6138` | zero, usable |
| Metabee (Europe) | `0x76DEC0` | `0x765EC0` | `0x3B62D8` | zero, usable |
| Rokusho (USA) | `0x76CCB0` | `0x764CB0` | `0x3B6158` | zero, usable |
| Rokusho (Europe) | `0x76DEE4` | `0x765EE4` | `0x3B62F8` | zero, usable |

* All signatures are found and the script walk completes in all four ROMs.
* **Free space is `0x00`, not `0xFF`.** `0x7F4488`-`0x7FFFFF` is zero in every version, so the identity block stays
  at `0x7FF000`, but the patcher and the analyzer used to look for `0xFF` and would have refused every real ROM. Both
  now treat `0x00` as blank.
* **Scripts are numbered.** The game reaches its 2288 event scripts through an index (header `0x4000, 0x51E0`, a
  16-bit offset table at bank + `0x4000`, a 16 KiB bank-number table after it); the bank pointer lives at
  `0x03005590`. 689 scripts sit at different positions in Metabee and Rokusho and 79 differ in content, so script
  rewrites now name the script number and the reward opcodes instead of a byte offset. The patch was applied with the
  world's own patcher to all four ROMs: only the reward instructions and the identity block changed.

## Step 1: memory map (all confirmed on Metabee USA)

| Entry | Address | Found in | Confirmed by |
|---|---|---|---|
| `game_flags` | `0x030057E0`, 2048 bytes | flag API `0x0805311C` (clear), `0x08053154` (set), `0x08053194` (test), reached through the pointer at `0x030057D8` | script 148 set `0x0300582A` bit 7 (even event), script 1609 set `0x03005B04` bit 3 (odd event) |
| `parts_owned` | `0x03004C40`, 960 bytes, stride 2, slot major | `0x0804213C` (add, capped at 99), `0x08042114` (read) | Guardian (model 39, head) at `0x03004C8E`, Ace Hooves (model 39, legs) at `0x03004F5E` |
| `medals_owned` | `0x03000BE0`, 30 records of 64 bytes | add `0x08041D70`, has `0x08041D3C`, remove `0x08041FE4` | the client's record builder matches the game's Tortoise and Bat records byte for byte; the game's own give-medal routine recognises a client-written Bat as owned, and a Robattle with it shows "BAT" |
| `money` | `0x03002B70`, u32, max 99999 | `0x08047D4C` / `0x08047D58` / `0x08047D74` | chest 1609 raised it from 0 to 5000 |
| `safe_to_deliver` | `0x03006468` = 0 | script engine "running" byte (script state + `0xC88`) | 0 in 19 free-walking snapshots; 1 in all dialogue, intro, step-trigger and scripted-battle snapshots |
| `in_battle` | `0x03000440` != 0 | game-mode block | 1 in 9 battle snapshots, 0 everywhere else |

**Event flags.** Event `n` lives in byte `n >> 1` of `game_flags`, high nibble for even `n`. Bit 3 of the nibble is the
done flag (script opcode `0x13` sets it, `0x12` clears it); bits 0-2 are a small value (opcode `0x17`, and the
multi-way jump `0x2F` branches on the current script's own value). Map objects carry a 12-bit id that is both their
script number and their flag, and an object disappears once its flag is set. Reward scripts usually set their own flag.

**Medal records.** Byte 0 bit 7 marks a used slot (the low bits keep a slot number), byte 1 is the medal id, bytes 2-3
the experience to the next level ((level + 1) × 100), byte 5 the level, byte 8 a tier from the medal's level
thresholds, `0x0A`-`0x17` the name (A=1 … Z=26, padded with `0xFE`, normally typed on a naming screen), `0x20`-`0x27`
eight stats (`min(100, (level // 10 + 1) × base)`). A new medal starts half way between the best and the fourth-best
medal level. Bytes 1, 2 and 7 and the stat bases come from the 16-byte medal table entry. The client now writes exactly
this record; the party's byte 2 refers to a medal by id.

**Traps.** `force_encounter` is the random-encounter step counter (`0x0300640B`, script state + `0xC2B`): on maps with
encounters (script state + `0xC29` set) the check at `0x080438C4` adds one per step, rolls 1 in 32 from step 17 to 31
and always starts a Robattle above 31, then resets it. Writing 32 forced an encounter on the next step in Metabee (USA)
and Rokusho (Europe), so the Ambush trap works. The game has no armor scale or medal switch: armor lives in the battle
part records (see the second pass), so Rusty Armor and Medal Nap would need client code that edits those records during
a battle; `battle_armor_scale` and `battle_medal_disable` stay `null` and seeds drop those two traps.

**Delivery rule.** Delivery now also waits while `in_battle` is set, so a random-encounter battle (which runs no event
script) is never written to.

## Step 2: locations (Metabee USA)

Each verified location was run twice from the same savestate: on the original ROM (flag set, vanilla reward received)
and on a ROM patched by the world (flag set, no vanilla reward, script ends normally).

| ID | Location | Script | Detect | Removed reward | Status |
|---|---|---|---|---|---|
| 20001 | Nae's medal room | 236-241 (choose one of six) | event 230 | medal | verified |
| 20002 | Broken parts room | 384 | event 384 | item `0x04` | verified |
| 20003 | Squidguts | 368 | event 368 | 2 parts + medal | verified (run with its dialogue and battles blanked in a test copy, see below) |
| 20004 | Arcade prize | 495 (win the $1 game) | event 494 value 2 | item `0x32` | verified (win forced through the result byte) |
| 20005 | Surprise site left locker | none | | | absent: no reward on the map |
| 20006 | Surprise site right locker | 606 (a part trade) | event 606 value 1 | the received part (needs a Spreader, which is taken) | verified |
| 20007 | Rosewood medal room | 1317 | | | absent: a display, text only |
| 20008 | Rubberobo medal room | 1548 | event 1548 | money (2000) | verified; renamed "Medal Room Chest", the room holds money, not a medal |
| 20009-20012 | Fort Fiyun four chests | 1608-1611 | events 1608-1611 | a Medabot, 5000, 500, 500 money | verified |
| 20013 | Ninja warehouse chase reward | 1971 (Main Area; job started by 2018) | events 2018 and 1971 (a finished job) | $5 to $200, Repair Spring for the best result | verified; the ending's script 157 also marks 1971 done, hence 2018 as well (D3); needs the warehouse bug fix (D4) |
| 20101-20109 | Shop purchases | | | | absent: buying sets no flag |

Money note: script money is ten times the script operand, in cents (chests give 500 to 5000, $5 to $50). The money
pouches were resized to match, see the third pass.

## Starting scripts and warping from a Lua script

Useful for trying a reward without playing to it (all addresses Metabee USA, same in every version):

* **Start event script `n`:** write `n` to `0x0300646E` and `0x03006470` (u16), 0 to `0x0300646A` (u16, offset) and
  `0x03006469`, 0 to `0x03006494`, 1 to `0x03003815`, then 1 to `0x03006468`. The engine runs it from the next frame.
  Writing an offset to `0x0300646A` right after starts it in the middle.
* **Run your own bytes:** build a bank in free EWRAM (`0x02038600`: `00 40 02 40`; at +`0x4000`: `04 80 00 00` and
  then the script), point `0x03005590` at it, start script 0 as above, and restore the pointer once `0x03006468` is 0
  again.
* **Warp:** run `0B <map> 00 00 <x> <y> 06` that way (opcode `0x0C` is the same without the fade). The current map is
  `0x03005FDE`.
* **Robattle:** `33 <battle> 00 01 06`; a soft reset follows a lost battle.
* Useful opcodes: `06` end, `00` no-op, `01` text, `13`/`12` set/clear flag, `17` set flag value, `36` item, `38` part,
  `3A` money, `3C` medal, `3D` Medabot.

## What is left

1. **Rusty Armor and Medal Nap** need client code that edits the battle part records; no single address exists.
2. **More locations.** `analyze_rom.py` lists 180 reward scripts; the world uses 67 rows (56 verified, 11 absent). The
   fourth pass below added thirteen, the fifth nine, the sixth fifteen and the seventh eight trainer Robattles; plan 010
   (`docs/plans/010-more-checks.md`) lists the next ones.
3. **Step 5**, the two-player play-test, including a real playthrough to the ending.

The goal and the money pouches, listed here before, were done in the third pass.

## Second pass (same day): open items

* **State flags corrected.** `0x03000440` is *not* "in battle": it stays 1 after the first battle. The game's main mode
  `0x0300178C` is 1 in the field, 0 in Robattles and the B-button menu, 2 during scene switches and some menus, 3 at
  the title/boot screen. `safe_to_deliver` is now two conditions (script engine idle **and** mode 1); without the
  second one the client would have delivered at the title screen, where no script runs. `in_battle` is mode 0 **and**
  mode-0 sub-scene (`0x03002B8C`) in {3, 5, 6, 7, 8, 9}; the menu uses 1 and 2. Checked live with the world's own code
  while walking, in a chest dialogue, in and after a won Robattle, in the B menu, the Medawatch screen and at the real
  title screen. State entries may now be a list of conditions that must all hold.
* **The menu** opens with **B** (not Start) once `0x03006413` (script state + `0xC33`, set by opcode `0x5D`) is non-zero.
  It shows money as dollars and cents: the stored money is in cents, so the client's money pouches (200/1000/5000) were
  only $2/$10/$50 while chests give $5-$50 (resized in the third pass).
* **Story order** comes from the game's chapter byte (`0x03005FDF`, set by opcode `0x6B`; map objects carry a chapter
  mask): Riverview (0-1), Mt. Odori/Odoro Marsh (2), Medabot Island, Haunted House and a first Castle visit (3),
  Medaropolis and Rosewood (4), Rubberobo and a first Fort Fiyun visit (5), Kodine Kingdom (6), Fort Fiyun (7), the
  Castle finale with Mega-Emperor (event 916) and Babyblu (8), then chapter 9 (Babyblu rematch, most of Ninja Park),
  set by Ikki's-room trigger 157 after the chapter-8 return home. By first visit this matches `regions.json`.
* **Goal.** `goal_detect` is the chapter byte reaching 9 (byte `0x7FF` of `game_flags`, new detection type
  `byte_at_least`), with `goal_status: candidate`. Chapter 9 is set only by trigger 157 after the chapter-8 finale and
  holds only post-game content. The credits are scene 20 (reached from the battle-end code through scenes 25 and 12);
  the finale itself could not be played through out of context (its dialogue stalls in a synthetic save). The world
  counts as verified only once the goal is, and the generation gate now uses the same rule as the patcher.
  *Replaced in the third pass by event 147, and the staff roll turned out to be scene 22.*
* **Winning battles for tests.** Battle part records are 0x18 bytes, current armor at +0x11: own side from `0x030005D8`,
  enemies from `0x030008D8`, bots 0x100 apart. Keeping enemy armor at 1 and own at 255 wins any Robattle.
* **Analyzer bug fixed.** `battles_offset` is a table of pointers to the 40-byte records (which follow the encounter
  table); `analyze_rom.py` now follows them.
* **Squidguts, the arcade and Ninja Park.** Run from a savestate after warping (script opcode `0x0B`, then `0x56` to
  rebuild the map objects) and stepping on the trigger. Some dialogue stalls in a synthetic save, so Squidguts was run on
  copies of the original and the patched ROM with its dialogue and battle instructions blanked: rewards, then flag 368
  (original); flag 368, no rewards (patched). The arcade game's result is the byte `0x03005349` (1 won, 2 lost), tested
  by opcode `0x4F`; forcing a win gave item `0x32` and event 494 value 2, the patched ROM only the value.
* **Second version.** Rokusho (Europe), from a fresh new game: event flags (1609, 148), money, the item bag, part
  counts, a medal record, the menu, a Robattle (mode and sub-scenes), the title screen and a forced encounter all
  behave exactly as in Metabee (USA).
* **Ninja Park warehouse (D4).** The Rubberobo at (3,6) in map 173 has the 8-byte object record `03 06 AB 47 10 10 00 02`:
  x, y, u16 `0x4000 | script` (1963), u16 graphics, u16 chapter mask `0x0200` (chapter 9). It occurs once in each ROM:
  Metabee EU `0x482C34`, Metabee US `0x483180`, Rokusho EU `0x482C54`, Rokusho US `0x4831A0`. Script 1963 only ends
  (`06`). Script 1964 is byte-identical in all four ROMs and addresses the Rubberobo as object 1963; no object record
  names it. The US pointer table of the object lists is at `0x4839E0 + (m-152)*4`. Savestates keep the old object list
  until the map is loaded again. The patch's `bug_fixes` change the record to `03 06 AC 47 …` (script 1964).

## Third pass (same day): the ending and the money pouches

* **The ending.** The ending movie (opcode `0x79`, movies 8, 9 and 10) and the staff roll (main mode 2, scene 22) run in
  three scripts: 2070 and 2073 on the chapter-8 docks (map 188) and 1902 in the Fort Fiyun courtyard (map 170). After
  the movie each one warps Ikki home (map 16) and sets **event 147**. No other script sets event 147 and none clears it,
  in all four ROMs. In BizHawk (Metabee USA, on a copy with the text instructions blanked so the scenes run unattended)
  2070 and 2073 played the staff roll, warped home, ran script 132 and left event 147 done (`0x03005829` bit 3). On that
  copy 1902 never left its movie (Start, A and B did nothing), so it was only checked in the script: it reaches event
  147 the same way. Which of the three a playthrough reaches was not traced; the goal does not need to know.
* **Goal.** `goal_detect` is now `{"type": "event", "flag": 147}` with `goal_status: verified`. The chapter byte was the
  wrong choice: chapter 9 is set only when Ikki later walks over trigger 157 in his room, so a chapter goal would fire
  late, or never for a player who stops after the credits. With the goal verified the whole world counts as verified,
  and seeds generate without `allow_unverified_build`. `byte_at_least` stays available as a detection type.
* **Money in the scripts.** Opcode `0x3A` gives its operand x 10 cents: $1 to $60 from chests and gifts (most often $1
  and $50), $100 from two gifts (scripts 534 and 1549), and up to $200 from the Ninja Park prize (1971). Opcode `0x3B`
  takes money: $1 to $20 for small fees, $49.80 once (269), and $50, $80 and $100 a part at the three part sellers
  (195, 196, 197). The wallet holds $999.99. The Medashop menu prices were not read.
* **Money pouches** now add **$10, $50 and $200** (1000, 5000 and 20000 cents; they were $2, $10 and $50). With the
  weights 5:3:1 a pouch is worth about $44 on average, roughly one chest, and the large pouch matches the game's best
  money prize.

## Play-test findings

Found while starting the play-test ([PLAYTEST.md](PLAYTEST.md)); both were fixed in code and covered by tests, and both
still have to be confirmed in BizHawk (cases SV-8 and CN-8).

* **New Game wiped the flags and the client read them as progress (P0).** Choosing New Game fills the game's RAM with
  `0xFF`, the event flags included. It happens at the confirmation prompt, or already on the title menu when there is no
  save. The client read check and goal flags on every tick, so it reported all 11 checks and the goal at once (reproduced
  three times on Metabee USA and Rokusho USA; the Europe versions show the same RAM, the client was kept offline there).
  Continue was not affected. Check and goal flags are now read only while the main mode `0x0300178C` is 1, the field (new
  state `in_field`, required in a verified map), and never from a flag table made only of `0xFF`. Each condition stops the
  wipe on its own; both are kept. Delivery was already safe: its two conditions need the script engine byte to be 0 and
  the mode to be 1.
* **One wrong server stopped the client for good (P1).** Connecting a ROM to another seed's server correctly showed
  the "different multiworld" error, but the stop was only cleared when the ROM was validated again, so connecting to the
  right server afterwards joined and then neither detected nor delivered anything until the client was restarted. A stop
  now belongs to one connection: every `RoomInfo` clears it and the seed and the slot data are checked again.

These changed `memory_map.json`, so seeds and patches made before the fix carry a different data hash and are refused by
the fixed client: generate and patch them again.

**Second run (`v0.1.0-rc2`).** Both fixes confirmed: a New Game sent nothing on all four versions, and the client
resumed on the right server without a restart. LC-1 (Nae's medal room), the Robattle delivery cases, a received part
and medal used in a real Robattle, and checks made offline or during a server outage all passed. New findings:

* **Parts only fit a Tinpet of their own gender.** Ikki's first Tinpet is male. A received *Sacrifice Head
  (Aquacrown)*, a female part (♀ in the Medaparts list), is never offered in the build screen; Rokusho's *Antenna* is.
  The ROM's 16-byte part records keep the gender in byte 3. Battle Logic now counts only parts of the starting Tinpet's
  gender (item group *Usable Medaparts*); the item pool is unchanged. The genders were then read with `tools/analyze_rom.py` from
  all four English ROMs: identical, 94 male and 26 female models, part table at `0x3B825C` in model-major order,
  matching the references (Metabee and Rokusho male, Aquacrown female); they are in `bot_genders`. This changed
  `game_tables.json`: generate and patch seeds again.
* **An Ambush received away from random encounters was lost** (TR-5): the counter is armed with 32 at once and the game
  resets it to 0 on the next map load. An Ambush now waits, without a timeout, until the player is in the field on a map
  with encounters, and is taken back if the player leaves before it fires. The map test is the byte at script state +
  `0xC29` (`0x03006409`, new optional entry `encounter_area`), which the step check at `0x080438C4` tests; it was read
  from the code and confirmed live in the third run. A waiting Ambush lives in the client, so restarting the client
  before it fires loses it.
* **Main mode 3 is not only the title screen.** The TV show cutscene in Ikki's room runs in mode 3 as well. Nothing is
  delivered or detected there, which is right.
* **Nae's pedestals only describe their medals at first.** Taking one needs events 236-241 at value 1, which the game's
  scripts 216, 231, 232 and 234 set later in the story. The second run wrote that value to reach LC-1; the third run
  saw the story do it in chapter 2, after Nae and before Mt. Odori, so location 20001 rightly belongs to Riverview.
* The medals named "?" and "!" get an empty name from the client (it only spells A to Z) and the game shows them as "?"
  and "!".
* Archipelago's own client sends every check it remembers again when it reconnects in the same process, even to a fresh
  copy of the server. Test checks made offline with a fresh client process.

**Third run (`b518f89`, story played to chapter 2 with a walkthrough).** LC-1 passed in natural play, as did a chest
held open (DG-3), a real random Robattle (DG-7) and a forced one (TR-3). The Ambush waited in town and fired once in
the schoolyard, which confirms `encounter_area` (TR-5). One location check and no goal were sent in the whole run.

* **Plain "inspect" text boxes are not seen as busy.** A sign or a tool box shows its text with the script engine at 0
  in main mode 1, so the client delivered (a pouch and its message) with the box open. No harm was seen and such boxes
  touch none of the delivered tables, so this is accepted for now; a byte that marks an open text box would close it.
* **Two B-menu screens look like a Robattle.** The Medawatch Medabots screen showed sub-scene 3 and the Medaparts screen
  5, both values that `in_battle` lists for a Robattle. That only blocks delivery, which the menu does anyway, but
  closing those screens read as the end of a battle and could use up a harsh Ambush's second fight. Traps now count a
  battle only after a sub-scene that only a Robattle uses (6 to 9, new optional entry `battle_scene`, the same byte).
  Which values the other B-menu screens use was not read: TR-9.
* The playthrough stopped at Mt. Odori's water taxi (map 34): the sign there is plain text and starts no scene, and the
  scene that follows hangs on a value chain of objects 393, 397 and 399 (event 399 still 0). A walkthrough step, not a world defect; savestate
  `stop_water_taxi` is kept.

## Fourth pass: more locations

Plan 010, stage 1, raises the checks from 11 to 24. A reward script becomes a location only if the rules in
[CALIBRATION.md](CALIBRATION.md) step 2 hold (own done flag, one map object, no other setter or clearer, no purchase,
nothing tested before the reward) **and** someone has reached the spot in the game (walked to it, or its flag was done
in a natural playthrough). The chapter mask alone was wrong for most of the first candidates, see below.

* **Which parts scripts test (M2).** Read from the door scripts 868 and 870 and checked on all four ROMs, with identical
  results. `0x2E model slot jump` tests whether a part is owned, `0x39 model slot count` takes one, and `0x4C model slot
  jump` is the test of the field-tool spots; `0x4B item count jump` tests an item and `0x37` takes it. Tested by `0x4C`:
  Psycho Missile (Noctobat head, script 362), Heavyweighter (Dragonfly right arm, 363), Battle Rifle (Krosserdog left
  arm, 361), Slipper (Flatstick head, 867 and 869), Plate Beam (868 and 870), Scorpion Dog (1606), Blasto (1618) and
  Arma-Head (1620). Tested by `0x2E` and taken: Spreader (606), Missile Base (607), Sun-Beam (608), Stonecluster (1812)
  and the Wonder Angel, Mega-Emperor and Belzelga sets (1026; 1141 also tests Deathcrawler). A pickup that holds one of
  these parts is no location: removing it could lock a door or a trade. That drops scripts 303 (Mt. Odori, Psycho
  Missile), 358 (Odoro Marsh entrance, Battle Rifle), 405 (Heavyweighter) and 803 (Slipper); IDs 20019 and 20022 stay
  unused.
* **Dropped after walking there.**
  * Script 534 (the Medabot Island shop's $100, 20023) is a trade: it tests item `0x29` with `0x4B` and takes it with
    `0x37`, and the only script that gives that item is 526, whose object exists in chapter 9 only.
  * The four Docks Warehouse pickups (286, 284, 287, 285; 20015-20018) pass every static test, but map 32 is entered
    only through the door at (3,4) of map 31 (Riverview City Docks), where a sailor (object 283, chapters 0 to 8, no
    script sets his event) stands; he is gone in chapter 9 only. The three trainer Robattles in the warehouse (289, 290,
    291) are after the ending as well.
  * The Rubberobo base chest 1509 (20024) lies behind the sewage canal and needs the Periscope, which the player gets in
    chapter 8. It stays for stage 2, region Castle Finale.
  * The Mt. Odori chest 304 (20020) is reached by the ferry to the treasure island, a chapter 2 scene (299 and 301);
    afterwards only the Periscope gets there. It stays, as a missable spot.
  * Those spots move to a later stage as spots after the ending (or, for 1509, with the later region). IDs stay
    reserved.
* **Which spots can be missed (M6).** A map object exists only in the chapters its mask lists, and chapter 9 starts
  only after the ending. Script 207 takes four, three, two or one Broken Parts, so the pile 384 is one of four (343,
  367, 384, 385) and can be skipped. That makes nine rows `missable` (they only hold filler by default): 20002 (chapter
  2), 20004 (3 and 9), 20006 (3), 20008-20012 (5) and the new 20020. Before, none of the old ones was flagged, although
  the README promised it.
* **Object table (D8).** `rom_versions.json` now holds `object_table_offset`, the start of 190 pointers (one per map)
  to the lists of 8-byte map objects (x, y, a word with the step bit and the script number, graphics, chapter mask).
  Metabee USA `0x483780`, Metabee Europe `0x483234`, Rokusho USA `0x4837A0`, Rokusho Europe `0x483254`. The word's
  bits 13 and 14 are object flags (the Nae medals 236-241 carry `0x2000`), so the script number is the low 12 bits.
  Confirmed by `analyze_rom.py --locations --scripts ...` on all four ROMs: 190 lists with pointers inside the ROM,
  2177 objects of 2089 scripts and chapters 0 to 9 only, and the same objects in all four versions.
* **Regions.** The map of a spot is not always where the story puts it: the maps of Fort Fiyun and the Castle are
  entered in chapter 5 and 3, but some of their objects exist only from chapter 7 and 8 on. A location row can name a
  `region` (an area that comes later), and two areas without maps, **Fort Fiyun Return** and **Castle Finale**, sit
  between the Kodine Kingdom and the Ninja Park. The chain has 13 areas now, so the battle-logic gates of the earlier
  areas are a little smaller than before (the share grows with the area's position).
* **V1, static check on all four ROMs.** Every script parses, holds the expected reward opcode, sets its own flag, is
  set by no other script and cleared by none, tests nothing before its reward (`conditions` is empty) and has exactly
  one map object, the same one in every version. The only difference between versions is the Old Factory medal
  (Tortoise in Metabee, Snake in Rokusho). The ten late-game scripts set one more flag each in 2240-2245 (the opened
  box, no other script touches it), 349 and 2032 also set the event's value to 1. The same run finds every reward
  opcode of the verified rows (20001-20013) in their scripts.

| Script | ID | Reward | Object (map, x, y) | Chapters | Region | Metabee USA | Metabee EU | Rokusho USA | Rokusho EU |
|---|---|---|---|---|---|---|---|---|---|
| 267 | 20014 | medal (Tortoise / Snake) | Old Factory (7,7) | 1-9 | Riverview | pass | pass | pass | pass |
| 304 | 20020 | money $1 | Mt. Odori - Right side (18,17) | 2-9 | Mt. Odori and Odoro Marsh | pass | pass | pass | pass |
| 349 | 20021 | money $10 | Odoro Marsh - Down one floor (16,11) | 2-9 | Mt. Odori and Odoro Marsh | pass | pass | pass | pass |
| 1804 | 20026 | Medabot | Fort Fiyun - Factory (12,10) | 7-9 | Fort Fiyun Return | pass | pass | pass | pass |
| 2032 | 20027 | part Spydertrap (Spidar) | Fort Fiyun - Maze, map 184 (3,17) | 7-9 | Fort Fiyun Return | pass | pass | pass | pass |
| 2034 | 20028 | part Hat Trick (Redlace) | Fort Fiyun - Maze, map 185 (12,9) | 7-9 | Fort Fiyun Return | pass | pass | pass | pass |
| 879 | 20030 | part Left Armor (Armorparadeen) | Castle - Downstairs even further (13,2) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 865 | 20031 | money $30 | same (18,2) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 881 | 20032 | money $30 | same (16,4) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 878 | 20033 | Medabot | same (17,5) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 880 | 20034 | money $30 | same (17,7) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 866 | 20035 | money $30 | same (16,8) | 8-9 | Castle Finale | pass | pass | pass | pass |
| 875 | 20036 | money $59.60 | same (7,18) | 8-9 | Castle Finale | pass | pass | pass | pass |

* **V2, script runs in BizHawk (all four versions).** Tested build: commit a744a95, one generated four-player seed
  (one slot per game version, missable checks on), Archipelago 0.6.8, BizHawk 2.9.1. All 13 new scripts were started
  twice each on the patched ROM of every version (52 cases). First start: the script's own event flag is set (value 8;
  349 and 2032 end at 9), and no vanilla part, medal, money or Tinpet is given. The only other changes are the lid and
  box events: 304 clears 2100 and 349 clears 356 (seen on Metabee USA, where those were set beforehand), and 879, 865,
  881, 878, 880 and 866 set 2240 to 2245 in that order. Second start: nothing at all, on every version. Baseline on
  the unpatched ROMs: on Metabee USA all 13 gave the reward of their row (267 Tortoise medal, 304 $1, 349 $10, 1804
  and 878 one Tinpet, 2032 Spydertrap, 2034 Hat Trick, 879 Left Armor, 865, 881, 880 and 866 $30, 875 $59.60); on the
  other three versions only 267 was run unpatched (Tortoise on Metabee Europe, Snake on both Rokusho versions).
* **V3, live with the BizHawk client and a local server (Metabee USA only, same build).** Collected by hand on foot:
  20014, 20021 and the six chests of the castle cellar's treasure room (20030-20035); each was sent exactly once and
  gave nothing from the vanilla game. 20014 and 20021 had been walked to in chapter 4 before (349 through the back
  entrance of the cave, map 34 (2,16), map 38, map 36: the water taxi is closed after chapter 2). Sent when the client
  connected or a later save was loaded, from saves of the story playthrough: 20020, 20026, 20027, 20028 and 20036;
  these were not opened by hand with the client connected. The three other versions were not tried live (V2 only).
  M3 was measured afterwards on Metabee USA, from chapter 9 saves (after the credits, the latest chapter) with the
  patched ROM of build a744a95, BizHawk 2.9.1, no client: walked from Riverview, 20014 (267) and 20021 (349, back
  entrance of the cave) were reachable and taken; the seven castle chests (20030-20036) were reachable by the Periscope
  from the Riverview docks to Medabot Island (no ship in chapter 9), through the castle, both cellar floors, both arrow
  floors and the treasure room, and taken; the three Fort Fiyun spots (20026-20028) were reachable by Wings of Wind
  (factory and both mazes open) and taken. The save had already emptied the castle chests and the Fort Fiyun spots, so
  their event flags (and the castle box flags 2240-2245) were cleared in RAM before entering the maps, to see that the
  closed objects are present in chapter 9; the way itself was walked with the unmodified save for six castle chests
  (20030-20035). Limits: Metabee USA only (the chapter masks are the same in all four ROMs, V1); going back in the
  middle of chapter 8 was not walked. 20020 stays missable, so no missable flag changes and nine rows stay missable.
* **M7 answered: the blanked money chests cannot lock the story.** Up to chapter 5 the player gets $50 (145), $1 or $2
  from Kannie's boxes (402, 403) and $3 (624) from the story and pays $49.80 (269), $1 (330) and $3 (518), which leaves
  about $0.20 to $1.20 once 20020 ($1) and 20021 ($10) are blanked. Robattles pay nothing (no change over 472 random ones
  in the long play-test), but the winner takes a part, and **part shops also buy parts**, for $2.50 to $27 a head in the
  lists seen. Selling was tried on Medabot Island (532) and in the ant tunnels (1586); the other shops (274, 987, 1134,
  1141, 1403, 1719, 2029) open with the same opcode `0x59`. The three payments on the way, tried on the original
  Metabee USA from story savestates with the wallet set by hand:
  * Water taxi to Odoro Marsh (330, $1, chapter 2): the way back to Riverview is closed until the ride (315), so no shop
    is in reach, but the Medabot takes a player with less than $1 for free (tried with $0 and $0.99). Only the ride
    downstream is refused; taking it by mistake with $1.20 leaves $0.20, the second box in Kannie's house gives $1
    again, and the ride back is free (410, read from its script).
  * Food stall on Medabot Island (518, $3, chapter 3): refused with $2.40 (what a Money Drain leaves). The part shop on
    the same square stays open; one part sold ($6.50) is enough.
  * Melt head in the ant tunnels (1586, $6, chapter 5): the same shop buys parts; with $0.20, one head sold for $16.50
    paid for it.
  * The first Medabot (269) takes $49.80 without a test, and the wallet stops at $0, so an early Money Drain does no harm
    (read from the ROM, not played).

  The other money tests (`0x4E`: 195-197, 495, 1149, 1258) were not needed in the story playthrough. The money and shop
  instructions and their objects are the same in all four ROMs. The payments after chapter 5 were not tried.
* **Not taken on purpose.** 303 and 358 (parts that other scripts test), 534 (a trade), the Docks Warehouse pickups
  (blocked until chapter 9), 1509 (the Periscope) and the Rubberobo pickup 1503 (chapter 7 onward, stage 2). Script 1549
  (Rubberobo medal room chest 2, $100) needs a closer look first: the step scene 1552 takes the $100 back.

## Fifth pass: stage 2 of plan 010

Nine more locations (20024, 20025 and 20038-20044), which makes 33 verified rows: medal 3, chest 27, boss 1, mini-game
2. 12 of them are missable and 6 exist only after the ending. V1 was run on all four original ROMs and every spot was
walked to and taken by hand on the original Metabee USA ROM, from savestates of the natural story playthrough (random
encounters off), in BizHawk 2.9.1.

* **V1, static.** All nine scripts parse and are the same in the four ROMs (only the medal of 893 differs: Dragon in
  Metabee, Ninja in Rokusho). Nothing else sets or clears their flags, none tests anything before its reward, and no
  part is on the M2 list.
* **1766 and 1767 set no done flag,** only the event's value to 1, so their rows detect `event_value` with value 1. The
  other seven set the done flag (1736 also the value 1).
* **1549 and 1552.** Script 1549 gives $100 and arms the step scene 1552 at (5,7), which takes the $100 back (`3B`).
  Blanking only the gift would let the scene take $100 of the player's own money, so the row blanks `3A` and `3B` in
  both scripts. Measured: $14.20 before, $114.20 after 1549, $164.20 after 1550, $64.20 after the scene, so only the
  $100 goes back.
* **The medal room chests** (1549 at (3,6), 1550 at (2,9)) are closed when the player first comes in and open later in
  chapter 5. Their objects exist in chapter 5 only, so both are missable (1548 already was).
* **The base entrance (1503, 1509) is after the ending.** The masks (7 to 9 and 5 to 9) promise more than the game gives:
  the statue in Medaropolis Area 2 is the only door to the base. It stays shut in chapter 8 (walked right after getting
  the Periscope), and in chapter 7 its script is text only. In chapter 9 a guard (1518) turns the player away without
  the rally badge (item `0x2C`), which only the Partsun Rally opening (1034, chapter 9) hands out. With the badge and the
  Periscope both chests were taken from the sewage canal. In chapter 5 there is no Periscope. Both rows have
  `"requires": "Story Complete"`.
* **The water maze (1766, 1767, 1768) is after the ending.** In chapter 6 all three lie across open water and the player
  has no Periscope. In chapter 9 the Silver Locket flies to the Kodine Kingdom from outdoors; Babonera (1780) blocks the
  shore until the player, badge in hand, has talked to Margarita in the flower garden (1750). Then all three were taken.
* **The flower garden (1736) is a normal row.** It was taken in chapter 6 in the natural playthrough, and in chapter 9
  (flag cleared in RAM first) the chest is closed, reachable and gives its Medabot.
* **The castle medal (893)** exists in chapter 8 only (a step trigger at (18,23)) and can be passed by, so it is
  missable, in region Castle Finale.

| Script | ID | Reward | Object (map, x, y) | Kind | Detect | Blanked |
|---|---|---|---|---|---|---|
| 1509 | 20024 | part Full Moused | Rubberobo Secret Base - Entrance (4,3) | after the ending | event | `38` |
| 1503 | 20025 | part Reza-Rector | same (17,3) | after the ending | event | `38` |
| 893 | 20038 | medal (Dragon / Ninja) | Castle - Downstairs even further (18,23), step | missable | event | `3C` |
| 1549 | 20039 | money $100 | Rubberobo Secret Base - Medal Room (3,6) | missable | event | `3A`, `3B` (also in 1552) |
| 1550 | 20040 | money $50 | same (2,9) | missable | event | `3A` |
| 1736 | 20041 | Medabot | Kodine Kingdom - Flower Garden (13,11) | normal | event | `3D` |
| 1766 | 20042 | part Pop-N-Eye | Kodine Kingdom - Water Maze (21,3), step | after the ending | event_value 1 | `38` |
| 1768 | 20043 | part Purple Fins | same (14,9) | after the ending | event | `38` |
| 1767 | 20044 | part Reflect Mirror | same (4,15) | after the ending | event_value 1 | `38` |

* **V2, patched ROMs** (build of commit 8355e7d, one generated four-player seed with one slot per game version). The
  nine scripts and 1552, started twice each on all four versions: the first start sets the own flag (value 8; 1736 ends
  at 9; 1766 and 1767 at 1) and gives no part, medal, Tinpet or money, the second changes nothing. 1552 takes nothing
  from a wallet with $2. In one batch on Metabee Europe four runs (1503, 1509, 1736, 1766) did not come to rest and the
  Tinpet table changed. It did not happen again in the repeats (1503 five times, 1766 four times, 1509 and 1736
  twice each; also after a fresh start and in the same order), so those repeats count. The cause was not found; the test emulator's
  window takes the keyboard focus when it starts.
* **V3, live with the client** (same seed, Metabee USA, local server without automatic release): all nine spots
  collected by hand, each sent exactly once and nothing received from the game. After 1549 the step scene 1552 left the
  wallet alone, and 893 opened no medal name entry. 1736 was opened in chapter 6 on a fresh server, because a later save
  had already reported it. The other three versions were not tried live.

## Sixth pass: stage 3 of plan 010

Fifteen more locations (20015-20018, 20051, 20053-20062), which makes 48 verified rows: medal 5, chest 34, boss 4,
mini-game 2, gift 3. 16 of them are missable and 14 exist only after the ending. V1 was run on all four original ROMs
(`analyze_rom.py --scripts 284,285,286,287,1779,1705,1994,1992,1627,780,877,402,403,218,219,220,221,2101`, plus a scan
of every script that writes event 171, 399, 402 or 403). The walks on the original Metabee USA ROM and the measurements
behind the rows are in the plan (`docs/plans/010-more-checks.md`, "Stage 3, measured").

* **V1, static.** All 18 scripts parse. Their map objects (map, position, step bit, chapter mask) are the same in all
  four ROMs. Their instructions are too, except the part, medal or Medabot that a script gives (780 Death Grin in
  Metabee, another part in Rokusho; likewise 1627, 1705 Devil in Metabee, 2101 Jellyfish in Metabee) and the 218 and
  219 givers below. No script tests anything before its reward, except 1705, which tests item 0x1D (the Fiyun Stone,
  `4B`) and takes it (`37`). Nothing else sets or clears the done flag of 284-287, 780, 877, 1627, 1779, 1992 and 1994.
  No reward part is on the M2 list.
* **Docks Warehouse (284-287).** One part each (model 0x27), own done flag, and no other setter or clearer. The sailor
  leaves in chapter 9, so all four are after the ending.
* **Kannie's boxes (402, 403).** The only scripts that write the done bits of 402 or 403 are 104, 397 and the box
  itself. The scan also lists 400 and the other box: they write only the 3-bit value (`17`), never the done bit. That
  is expected. Event 399 gets its value from 330 (4), 393 (2) and 397 (3), so the
  rows detect `all` of the box's done bit and event 399 at value 3 or more. 402 holds `3D`, `38` and `3A`, 403 only
  `3D` and `3A`.
* **Nae's givers (218-221).** Each giver sets event 171 to its own value (218: 1, 219: 2, 220: 3, 221: 4) and no other
  script writes it (the others touching 171 are 171 and 208, which set the done bit, and 1192, which clears it).
  218 holds no `38` in Rokusho and 219 none in Metabee, in all four ROMs, so the patch could not list them as plain
  scripts: it stops on a listed script without a reward. The row carries `"by_version": {"metabee": [218], "rokusho":
  [219]}` next to `"scripts": [220, 221]`.
* **1705 (Ball Room medal)** trades the Fiyun Stone, which script 1948 offers in chapters 7 to 9. So the spot can never
  be missed, and the stone stays vanilla (only `3C` is blanked): the exception to the rule that a spot tests nothing.
* **1779, 1994, 2101 and 1705** set no done flag, only the event's value to 1, so their rows detect `event_value` 1.
* **Not taken, ID unused:** 20023 (534), 20045-20050 (416, 841, 889, 890, 1501, 1882) and 20052 (1261); the reasons are
  in the plan. Item 0x2D (1779) and 0x30 (1501) are tested by no script.

| Script | ID | Reward | Object (map, x, y) | Kind | Detect | Blanked |
|---|---|---|---|---|---|---|
| 286 | 20015 | part (model 0x27) | Docks Warehouse (4,1) | after the ending | event | `38` |
| 284 | 20016 | part (model 0x27) | same (2,3) | after the ending | event | `38` |
| 287 | 20017 | part (model 0x27) | same (8,3) | after the ending | event | `38` |
| 285 | 20018 | part (model 0x27) | same (5,5) | after the ending | event | `38` |
| 1779 | 20051 | item 0x2D | Kodine Kingdom - Water Maze (2,6) | after the ending | event_value 1 | `36` |
| 1705 | 20053 | medal (Devil / other) | Kodine Kingdom - Ball Room (9,4) | after the ending | event_value 1 | `3C` only |
| 1994 | 20054 | money $5 | Ninja Park - Ninja House Left Room (7,1) | after the ending | event_value 1 | `3A` |
| 1992 | 20055 | part Curewater | same (3,10) | after the ending | event | `38` |
| 1627 | 20056 | part (Tail End; another in Rokusho) | Fort Fiyun - Big Cave Maze (14,14), step | story-forced | event | `38` |
| 780 | 20057 | part (Death Grin; another in Rokusho) | Castle - Downstairs (12,5), step | story-forced | event | `38` |
| 877 | 20058 | two parts | Castle - Downstairs even further (10,9), step | story-forced | event | `38` |
| 402 | 20059 | Medabot, 4 parts, $1 | Mt. Odori - Old woman house (4,5) | missable | done bit and 399 >= 3 | `3D`, `38`, `3A` |
| 403 | 20062 | Medabot, $1 | same (3,5) | missable | done bit and 399 >= 3 | `3D`, `3A` |
| 218-221 | 20060 | 4 parts of a Medabot | Medabots Research Center - Nae's room | missable | event 171 >= 1 | `38` (218 Metabee only, 219 Rokusho only) |
| 2101 | 20061 | medal (Jellyfish / other) | Mt. Odori - Right side (18,15) | missable | event_value 1 | `3C` |

* **A fix the fill tests forced.** The part gates counted the open spots of each earlier area as places for the parts
  of the gate. With a collection goal the spots after the ending are open, but they need the goal event, which needs
  every gate; the four Docks Warehouse spots lie in the first area, so the gates asked for parts that could not be
  found in time (a medapart goal of 300 failed to fill). The gates now count only the spots that do not require the
  ending.
* **V2, patched ROMs** (build of commit a5e74bd, one generated four-player seed with one slot per game version). All 18
  scripts, started twice each on all four versions, with the preconditions set first (218-221: chapter 4, event 171 at 0,
  the giver's own event at 2; 402 and 403: both events 0, event 399 at 3; 1705: a Fiyun Stone in the bag). The first
  start sets what the row detects and gives no part, medal, Tinpet, item or money; 1705 takes the stone; the second
  start changes nothing. 219 in Metabee and 218 in Rokusho do nothing at all, they are not offered there. The original
  Metabee USA ROM as the baseline gave the vanilla reward for 284, 402, 1705, 1779, 1992, 1994, 2101, 218 and the three
  fights. The fight scripts 780, 877 and 1627 ran in test copies whose scripts keep only the fights, the rewards, the
  flags and the chapter change, because their scenes need the right map; for 877 only the last of its Robattles was
  kept. They were won once each, not started twice. Each won Robattle also gives the usual random part, on the original
  too; the fixed parts (Tail End, Death Grin, Grade Hammer and Gold Hammer on Metabee USA) came from the original only.
  877 won a Gold Hammer as its one random part on Metabee Europe and Rokusho USA, never both fixed ones.
* **V3, live with the client** (same seed, Metabee USA, local server without automatic release): all fifteen spots
  collected by hand from savestates, each sent exactly once and nothing received from the game except the random part of
  each won Robattle (with the armor cheat). The first box sent only its own check, although it marks the other one as
  shown; the second box sent the other check after the water taxi. The Ball Room took the Fiyun Stone and gave no medal.
  1627 set chapter 6 as before. The slot's own pouch from the Ninja House arrived right after the pickup. 780 and
  the last of 877's five Robattles were repeated on a server that did not know them, because a later save had already
  reported both. The other three versions were not tried live.

## Seventh pass: stage 4 of plan 010

Eight trainer Robattles (20201-20208, category `battle`, option `trainer_robattles`), which makes 56 verified rows: medal
5, chest 34, boss 4, mini-game 2, gift 3, battle 8. 17 of them are missable and 17 exist only after the ending. Plan:
`docs/plans/011-trainer-robattles.md`. The measurements below were made on all four original ROMs (V1, static) and on the
original Metabee USA ROM on foot (the fights); V2 and V3 followed on 2026-12-27 and pass.

* **V1, static (all four original ROMs, identical).** 200 scripts are pure Robattles (opcode `33`, no reward opcode).
  65 of them set their own event after the last fight, have exactly one map object, and no other script writes that
  event. Script 183 is out: it sets its event to value 1 on the first talk, before the fight.
* **A won fight sets the event after the fight; a loss is a game over and the event stays 0** (tested for 63, 324 and
  407). The random part a won Robattle gives is not a script reward and stays, so no row has a `neutralize` entry:
  `rom.collect_rewrites` skips such rows and `analyze_rom.py --locations` has no reward opcode to check for them.
* **Rubberobo Medal (289-291).** The three warehouse fights are against Rubberobos. After each win the battle engine also
  gives one Rubberobo Medal (item 0x32), every time, besides the random part (measured on the original Metabee USA for
  all three and on Rokusho USA for 289; the five other fights give only the random part). The scripts have no item
  opcode, so there is nothing to blank and the medal stays, like the random part. It is an ordinary collectible that
  Rubberobo fights give elsewhere too, and one is sold in the Medabot Island arcade (script 495).
* **Won and lost on foot (original Metabee USA).** 63 was won and lost in chapter 4. 324 was won in chapters 4 and 9 and
  lost. 326 and 328 were won in chapter 9. 407 was won and lost in chapter 2. 289, 290 and 291 were won in chapter 9.
* **407.** The land part of map 42 is reached only by water (the water taxi in chapter 2, the Periscope from chapter 8),
  so it is missable, like 20020. Plan 010 called it persistent; that was wrong.
* **Step events** (324, 326, 328) are set up when the map is entered. This matters only for recipes that clear a flag by
  hand: re-enter the map afterwards.
* **63 and 407** set no done bit after the fight, only the event's value 1, so their rows detect `event_value` 1. The
  other six set their done bit.

| Script | ID | Object (map, x, y) | Chapters | Kind | Detect |
|---|---|---|---|---|---|
| 63 | 20201 | Riverview Public School - Ground Left Classroom (5,3) | 0-9 | always reachable | event_value 1 |
| 324 | 20202 | Mt. Odori - Left side (14,19), step | 2-9 | always reachable | event |
| 326 | 20203 | same (13,24), step | 2-9 | always reachable | event |
| 328 | 20204 | same (5,23), step | 2-9 | always reachable | event |
| 289 | 20205 | Docks Warehouse (1,5) | after the ending | after the ending | event |
| 290 | 20206 | same (5,3) | after the ending | after the ending | event |
| 291 | 20207 | same (8,1) | after the ending | after the ending | event |
| 407 | 20208 | Mt. Odori - Up from old woman house (5,1) | 2-9 | missable (water only) | event_value 1 |

* **V2, patched ROMs of all four versions (2026-12-27, build of `1893972`).** `analyze_rom.py --scripts` gives the same
  report for the eight scripts on the patched and the original ROM. Each script was started by number with its event
  cleared, not walked to: every win set only its own event (value 1 for 63 and 407, the done bit for the other six) and
  gave one random part, plus one Rubberobo Medal for 289-291. 63 and 324 were also lost on every version: game over and
  the event stayed 0. Losing 63 cost Ikki the part the winner takes, as in the game. On Rokusho USA 290 was lost once by
  chance (event 0) and won in both repeats.
* **V3, live with the client** (LC-19, same build, Metabee USA, local server without automatic release): all eight fights
  won by hand from savestates, not in one continuous game, and with the armor cheat. Each check was sent exactly once and
  only after the win. Losing 324 sent nothing, and neither did entering Mt. Odori's left side without fighting. 407 was
  won in chapter 2, 63 in chapter 4, the other six in chapter 9 (for 324, 326 and 328 the events had been cleared by
  hand and the map re-entered). Own items arrived. The three other versions were not tried live (V2 only).
* **Seeds.** 22 generated without a failure (default options, `trainer_robattles` alone added, medapart goal of 30, two
  slots with missable spots or the medal goal). In the six with only `trainer_robattles` added, 20205-20208 always held a
  money pouch or a trap.
