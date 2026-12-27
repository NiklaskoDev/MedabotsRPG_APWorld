# 010 — More checks

Status: approved (2026-12-26: all decisions D1 to D8 as recommended); stage 1 amended, see "Measured after approval";
stage 2 amendment approved on 2026-12-26, see "Stage 2, measured"; stage 3 amendment approved on
2026-12-26 (D9 to D12 as recommended), see "Stage 3, measured"
Type: feature
Version impact: minor per stage (`0.3.0` for stage 1, `0.4.0` for stage 2, `0.5.0` for stage 3) — new locations change
the data hash, so
seeds and patches of an earlier version are refused (pre-1.0, so minor, marked **BREAKING** in the changelog). No
release without the programmer's word.

## Goal
Raise the number of checks from 11 to 24 in stage 1 (13 new spots, of which 1 is missable, and the 8 old rows that can
be missed are now flagged), to 33 in stage 2, then 15 more in stage 3 (to 48) and 6 trainer Robattles in an optional
stage 4. Every new check has to work the same on all four English ROMs.
Out of scope: shops (buying sets no flag), new item kinds (key items, Tinpets as AP items), changing the vanilla text
that still names the removed reward, and any change to the client's delivery.
Stage 3 leaves out 8 measured candidates (20023, 20045-20050, 20052; see "Stage 3, measured"); their IDs stay unused.

## Facts this plan rests on
Source: the local candidate table (one row per script of Metabee USA, built with `tools/analyze_rom.py` helpers; kept
outside the repo) and the play-test logs. 180 scripts give rewards. Class A (55) means the script sets its own flag, has
exactly one map object, no other script sets or clears the flag (apart from 157), and there is no fight. Class B (94)
are rewards with other setters or clearers or a fight. Class C (15) have no own flag or no single object. 16 rewards are
already used. All 190 object lists and all 2288 scripts are the same in all four ROMs. 25 rewards differ by version.

## Selection rules
A reward script becomes a location only if **all** of these hold:
1. **Detectable:** the script sets its own done flag (opcode `0x13`, or a 3-bit value via `0x17` → `event_value`), and
   it has exactly one map object.
2. **No other trigger:** no other script sets or clears the flag. The one exception is script 157 (it runs after the
   ending), see decision D5.
3. **Not a scene:** a step trigger (`step`) that also sets other story flags is a story scene, so it is excluded.
   Scripts that set more than one other flag count as scenes too.
4. **No purchase:** the script does not take money (opcode `0x3B`).
5. **Not a choice:** the script is not one of several alternatives, unless all of them form one location with a shared
   flag (the 20001 pattern).
6. **Safe reward:** no key item (opcode `0x36`) until measurement M1 shows that no script tests or takes that item id.
   No part that a script tests (field tools such as Melt, Blasto, Arma-Head, Plate Beam), see M2. Money and medals are
   safe. Medabots (Tinpets): decision D3.
7. **Reachable in logic:** see the next section.
8. **Unconditional:** the script does not test an item (`0x4B`) or a part (`0x2E`, `0x4C`) before its reward. Such a
   script is a trade or a tool check, no free spot. `analyze_rom.py` lists these tests (`conditions`).
   Exception (only if D11 = a): allowed when the tested item can never be missed (it is still obtainable whenever the
   spot exists) and the item itself stays vanilla. Today only 20053 (script 1705, Fiyun Stone from script 1948).

### Missable rule
An object exists only in the chapters its mask lists. Chapter 9 starts only after the ending (script 157).
- **Persistent:** the mask lists every chapter from the first one to 9 (a gap does not count). A spot that script 157
  marks done counts as covering chapter 9, because the check is sent there at the latest. The mask is not enough: the
  way to the map must be free from the first chapter on too (no object on the maps before it that blocks the door until
  a later chapter, see the Docks Warehouse sailor under "Measured after approval"). → normal location.
- **Story-forced:** the mask is limited, but the story cannot leave that chapter without running the script. Proof is
  either the script itself setting the next chapter (opcode `0x6B`) or a play-test log showing it is the only path.
  → normal location.
- **Otherwise missable:** `"missable": true` (filler only unless `include_missable_locations` is on).
- **Chapter 9 only:** `"requires": "Story Complete"` (the existing after-goal mechanism, like 20013); decision D4.

**This is also a defect in the released 0.2.0:** none of the existing rows is flagged `missable`, although the README
and DESIGN (G5) promise that missable spots only hold filler. A player who leaves the chapter without the check
can lose a progression item for good. That is why the fix belongs to stage 1.

The same rule applied to the existing rows (decision D2): 20004 (mask ch3,9), 20006 (ch3), 20008 and 20009-20012 (ch5)
become missable. 20002 (ch2) becomes missable unless M6 shows the pile is forced. 20001 stays as it is (story scripts
set event 230), and so do 20003 (story-forced boss) and 20013 (after goal).

### Region rule
Today a location's region comes from its map. That puts the ch8 Castle cellar spots in the ch3 "Castle" region, so the
logic would treat them as reachable five chapters early. That really breaks seeds: for example, a Spreader placed there
would make the ch3 locker trade 20006 impossible. New rule: region = the later of (the map's area, the area where the
object's first chapter starts). The chapters map to areas like this: 0-2 Riverview (chapter 2 starts before Riverview is
left, like LC-1), 3 Medabot Island, 4 Medaropolis, 5 Rubberobo Secret Base, 6 Kodine Kingdom, 7 and 8 see decision D1.

## Candidate list

### Class A, one by one (55)
**Stage 1, as shipped: 13 new rows (region rule included)**

| ID | Script | Name | Map (x,y) | Chapters | Reward | Region | Missable |
|---|---|---|---|---|---|---|---|
| 20014 | 267 | Riverview - Old Factory Medal | Old Factory (7,7) | 1-9 | medal (Tortoise; Snake in Rokusho) | map | no |
| 20020 | 304 | Mt. Odori - Right Side Pickup | Mt. Odori - Right side (18,17) | 2-9 | money $1 | map | yes (the ferry to the island is a chapter 2 scene) |
| 20021 | 349 | Odoro Marsh - Lower Floor Pickup | Odoro Marsh - Down one floor (16,11) | 2-9 | money $10 | map | no |
| 20026 | 1804 | Fort Fiyun - Factory Pickup | Fort Fiyun - Factory (12,10) | 7-9 | Medabot (D3) | Fort Fiyun Return | no |
| 20027 | 2032 | Fort Fiyun - Maze Pickup 1 | Fort Fiyun - Maze, map 184 (3,17) | 7-9 | part | Fort Fiyun Return | no |
| 20028 | 2034 | Fort Fiyun - Maze Pickup 2 | Fort Fiyun - Maze, map 185 (12,9) | 7-9 | part | Fort Fiyun Return | no |
| 20030 | 879 | Castle - Deep Cellar Pickup 1 | Castle - Downstairs even further (13,2) | 8-9 | part | Castle Finale | no |
| 20031 | 865 | Castle - Deep Cellar Pickup 2 | same (18,2) | 8-9 | money $30 | Castle Finale | no |
| 20032 | 881 | Castle - Deep Cellar Pickup 3 | same (16,4) | 8-9 | money $30 | Castle Finale | no |
| 20033 | 878 | Castle - Deep Cellar Pickup 4 | same (17,5) | 8-9 | Medabot (D3) | Castle Finale | no |
| 20034 | 880 | Castle - Deep Cellar Pickup 5 | same (17,7) | 8-9 | money $30 | Castle Finale | no |
| 20035 | 866 | Castle - Deep Cellar Pickup 6 | same (16,8) | 8-9 | money $30 | Castle Finale | no |
| 20036 | 875 | Castle - Deep Cellar Pickup 7 | same (7,18) | 8-9 | money $59.60 | Castle Finale | no |

865, 866 and 878-881 each also set one flag in 2240-2245, the opened-box state (V2 confirmed it). The eight old rows
that become missable (D2) are 20002, 20004, 20006 and 20008-20012; with 20020 that makes nine.

**Planned in the first draft, not in stage 1**

| ID | Script | Why not |
|---|---|---|
| 20015-20018 | 286, 284, 287, 285 | Docks Warehouse: reachable after the ending only (sailor), shipped in stage 3 instead |
| 20019, 20022 | 303, 358 | their parts (Psycho Missile, Battle Rifle) are tested by other scripts (M2); IDs unused |
| 20023 | 534 | a trade for an item that only exists in chapter 9 (selection rule 8); dropped in stage 3, ID unused |
| 20024 | 1509 | behind the sewage canal, needs the Periscope of chapter 8; stage 2, region Castle Finale |
| 20029 | 803 | its part (Slipper) is tested by doors (M2); ID unused |
| 20037 | 405 | its part (Heavyweighter) is tested by another script (M2); ID unused |

**Stage 2 as measured (9 rows; replaces the two stage 2 tables of the first draft)**

| ID | Script | Name | Map (x,y) | Reward | Kind | Region | Detect | Blanked |
|---|---|---|---|---|---|---|---|---|
| 20024 | 1509 | Rubberobo Base - Entrance Pickup 1 | Rubberobo Secret Base - Entrance (4,3) | part (Full Moused) | after the ending | map | event | `38` |
| 20025 | 1503 | Rubberobo Base - Entrance Pickup 2 | same (17,3) | part (Reza-Rector) | after the ending | map | event | `38` |
| 20038 | 893 | Castle - Deep Cellar Medal | Castle - Downstairs even further (18,23), step | medal (Dragon; Ninja in Rokusho) | missable (ch8) | Castle Finale | event | `3C` |
| 20039 | 1549 | Rubberobo Base - Medal Room Chest 2 | Rubberobo Secret Base - Medal Room (3,6) | money $100 | missable (ch5) | map | event | `3A` and `3B` in 1549 and 1552 |
| 20040 | 1550 | Rubberobo Base - Medal Room Chest 3 | same (2,9) | money $50 | missable (ch5) | map | event | `3A` |
| 20041 | 1736 | Kodine Kingdom - Flower Garden Pickup | Kodine Kingdom - Flower Garden (13,11) | Medabot (D3) | normal | map | event | `3D` |
| 20042 | 1766 | Kodine Kingdom - Water Maze Pickup 1 | Kodine Kingdom - Water Maze (21,3), step | part (Pop-N-Eye) | after the ending | map | event_value 1 | `38` |
| 20043 | 1768 | Kodine Kingdom - Water Maze Pickup 2 | same (14,9) | part (Purple Fins) | after the ending | map | event | `38` |
| 20044 | 1767 | Kodine Kingdom - Water Maze Pickup 3 | same (4,15) | part (Reflect Mirror) | after the ending | map | event_value 1 | `38` |

"After the ending" is `"requires": "Story Complete"`, as for 20013. Reasons under "Stage 2, measured".

**Stage 3 as measured, class A: 8 rows, all after the ending (replaces the first draft's stage 3 table)**

| ID | Script | Name | Map | Reward | Region | Detect | Blanked |
|---|---|---|---|---|---|---|---|
| 20015 | 286 | Riverview - Docks Warehouse Pickup 1 | Docks Warehouse | part (model 0x27) | map | event | `38` |
| 20016 | 284 | Riverview - Docks Warehouse Pickup 2 | same | part (model 0x27) | map | event | `38` |
| 20017 | 287 | Riverview - Docks Warehouse Pickup 3 | same | part (model 0x27) | map | event | `38` |
| 20018 | 285 | Riverview - Docks Warehouse Pickup 4 | same | part (model 0x27) | map | event | `38` |
| 20051 | 1779 | Kodine Kingdom - Water Maze Pickup 4 | Kodine Kingdom - Water Maze | item 0x2D (Gold Black Lure) | map | event_value 1 | `36` |
| 20053 | 1705 | Kodine Kingdom - Ball Room Medal | Kodine Kingdom - Ball Room | medal (Devil; differs in Rokusho) | map | event_value 1 | `3C` only (D11) |
| 20054 | 1994 | Ninja Park - Ninja House Left Room Pickup 1 | Ninja Park - Ninja House Left Room | money $5 | map | event_value 1 | `3A` |
| 20055 | 1992 | Ninja Park - Ninja House Left Room Pickup 2 | same | part (Curewater) | map | event | `38` |

All eight get `"requires": "Story Complete"` (D4). Dropped from the first draft's table, IDs stay unused:

| ID | Script | Why |
|---|---|---|
| 20023 | 534 | after the ending (157 sets value 1), and trades item 0x29, which only one outcome of the fight in 526 gives |
| 20045 | 416 | item 0x03: other scripts test and take it |
| 20046 | 841 | item 0x20: other scripts test and take it |
| 20047, 20048 | 889, 890 | item 0x24: other scripts test and take it |
| 20049 | 1501 | item 0x30 is given only while 157's value 1 stands, and the script resets it to 0: not detectable |
| 20050 | 1882 | item 0x1B: 1849/1850 test and take it; 1882 itself trades item 0x1A |
| 20052 | 1261 | needs item 0x10, bought for $10 in chapters 4-8 (1258); cannot be made up after the ending |

**Excluded class A (13)**

| Script | Why |
|---|---|
| 55, 145, 686, 1034, 2067 | scenes: a step trigger or a script that sets many story flags (686 hands back Ikki's clothes, 1034 is the Partsun Rally opening, 2067 the chapter-3 docks) |
| 343, 367, 385 | item 0x04 (Broken Parts). The story takes them (Dr. Aki), and they are only there in chapter 2 |
| 1617, 1619 | Blasto and Arma-Head: the maze's boulders need them (seventh run) |
| 518 | takes money (a purchase) |
| 148 | also sets flag 151 (the step trigger with item 0x02 and the second Tinpet), so it is one of two, chapter 2 only |
| 1436 | item. Mask ch4,9, and 157 sets it, so in practice it only exists in chapter 4 |

Tally: 13 shipped + 9 stage 2 + 8 stage 3 + 8 dropped in stage 3 + 4 dropped by M2 (20019, 20022, 20029, 20037) +
13 excluded = 55.

### Class B, stage 3 as measured (7 locations from 10 scripts)
| ID | Script(s) | Name | Category | Kind | Region | Detect | Blanked |
|---|---|---|---|---|---|---|---|
| 20056 | 1627 | Fort Fiyun - Big Cave Maze Battle Reward (Gillgirl) | boss | normal (sets ch6 itself) | map (Fort Fiyun) | event 1627 | `38` |
| 20057 | 780 | Castle - Cellar Battle Reward | boss | normal (775 forces it) | Castle Finale | event 780 | `38` |
| 20058 | 877 | Castle - Deep Cellar Battle Reward | boss | normal (only way on) | Castle Finale | event 877 | `38` |
| 20059 | 402 | Mt. Odori - Kannie's Big Box | npc_gift | missable (ch2) | map | all: event 402, event_value 399 ≥ 3 | `3D`, `38`, `3A` |
| 20062 | 403 | Mt. Odori - Kannie's Small Box | npc_gift | missable (ch2) | map | all: event 403, event_value 399 ≥ 3 | `3D`, `3A` |
| 20060 | 218-221 | Research Center - Nae's Medabot Gift | npc_gift | missable (ch4, ch8) | Medaropolis | event_value 171 ≥ 1 | `38` (per version, D12) |
| 20061 | 2101 | Mt. Odori - Right Side Medal | medal | missable (like 20020) | map | event_value 2101 ≥ 1 | `3C` |

20059 and 20062 are two locations (D9); 20060 needs D10 and D12. Maps of
780, 877, 402 and 403 are taken from `analyze_rom.py --scripts` (`map_name`), not guessed. 403 holds no part, so its
list is `3D`, `3A` (the patcher blanks any listed opcode it finds, so `38` there would be harmless but misleading).

The other 85 B rewards stay out. 24 are chapter 9 only (75, 215, 257, 282, 396, 526, 527, 590, 900, 931, 969, 978,
1026, 1037, 1299, 1371, 1429, 1481, 1482, 1525, 1750, 1799, 1812, 1969), plus 2012 (Ninja Park) and 489 (opens in
ch9). Two are purchases (269, 1258). Some are choices (885/887, 891/892, 1150/1151, 208). Some are story Medabots or
medals (144 is the first medal, 151, 166, 675, 990, 1196, 1823, 1928). Item and key-item rewards such as 1325, 1331,
1342, 1456 and 1465/1475 wait for M1. The rest are set by chapter-setup or scene scripts (132, 171, 207, 208, 1026,
1034, …) and are not reliable without reading each one.

### Class C (15)
All stay out. 855/860/861/895 and 2005-2008 have no own flag. 195/196/197 are part sales. 176, 397, 843 and 1809 have
no single object or own flag.

### Trainer Robattles (fight-only: 185 B, 15 C) — decision D6
Recommendation: later, in their own stage 4 (the `trainer_robattles` option, off by default), after stage 3. Only
fights with no other setter or clearer qualify. 68 do, and 6 of them are persistent: 63, 183, 324, 326, 328, 407 (289,
290
and 291 stand in the Docks Warehouse and are after the ending; IDs from 20201 are reserved). The other 59 are limited to
some chapters or chapter 9 only. Fights have no reward
to blank, so the "every verified location neutralizes" test and the patch must allow a location without `neutralize`
(the patch already skips such locations). M5 is needed first.

**Counts of new locations.** Stage 1: medal 1, chest 12 (20020, 20021 and the ten late-game rows), all 24 verified rows
in categories medal 2, chest 19, boss 1, minigame 2; 22 in the default categories. Stage 2 adds 9 (to 33, of which 3 new
are missable). Stage 3 adds 15 (to 48: medal 5, chest 34, boss 4, minigame 2, npc_gift 3), stage 4 adds 6.

## Measured after approval (2026-12-26, all four original ROMs, results identical)
- **M2 done.** `0x2E model slot jump` tests whether a part is owned, `0x39 model slot count` takes it, and
  `0x4C model slot jump` is the test of the field-tool spots.
  - Tested by `0x4C`: Psycho Missile (Noctobat head, 362), Heavyweighter (Dragonfly right arm, 363), Battle Rifle
    (Krosserdog left arm, 361), Slipper (Flatstick head, 867/869), Plate Beam (868/870), Scorpion Dog (1606), Blasto
    (1618), Arma-Head (1620).
  - Tested by `0x2E` and taken: Spreader (606), Missile Base (607), Sun-Beam (608), Stonecluster (1812), and the Wonder
    Angel, Mega-Emperor and Belzelga sets (1026; 1141 also tests Deathcrawler).
  - **Dropped by selection rule 6:** 303 (20019, Psycho Missile), 358 (20022, Battle Rifle), 405 (20037,
    Heavyweighter), 803 (20029, Slipper). Their IDs stay unused.
- **M6 done for 384:** script 207 takes four, three, two or one Broken Parts, so the pile is one of four (343, 367, 384,
  385) and can be skipped. 20002 becomes missable. D2 therefore covers eight rows: 20002, 20004, 20006, 20008-20012.
- **534 (20023) is a trade, not a gift.** Measured in BizHawk on Metabee USA: it tests item `0x29` (`0x4B item count
  jump`) and takes it (`0x37`); started without the item it does nothing. The only script that gives item `0x29` is
  526, whose object exists in chapter 9 only. The spot is reachable after the ending only and moves to stage 3
  (after-goal, D4). ID 20023 stays reserved. New selection rule 8 (above) catches such scripts statically, and
  `location_report` lists them. By the same test, these stage 3 rows need a closer look before their stage: 20050
  (1882, item 0x1A), 20052 (1261, item 0x10) and 20053 (1705, item 0x1D).
- **The Docks Warehouse (20015-20018) is blocked until chapter 9.** Found by walking: map 32 is entered only through
  the door at (3,4) of map 31 (Riverview City Docks), and a sailor (object 283, at (3,4), chapters 0 to 8, no script
  sets his event) stands in it. He is gone only in chapter 9, so the four pickups (scripts 286, 284, 287, 285) are
  reachable only after the ending, although their own masks say 0 to 9. They move to stage 3 (after-goal, D4); IDs stay
  reserved. This is why the Persistent rule now also asks for a free way to the map. The three trainer Robattles in the
  same warehouse (289, 290, 291) are after-goal as well, so stage 4 has 6 persistent fights, not 9 (63, 183, 324, 326,
  328, 407).
- **Walking results (Metabee USA, 2026-12-26).**
  - 20014 (267) and 20021 (349) were walked to and taken in chapter 4. 349 is reached by the back entrance of the cave
    (map 34 (2,16), map 38, map 36); the water taxi is closed after chapter 2.
  - 20020 (304) lies on the treasure island. The ferry is a chapter 2 scene (299/301); afterwards only the Periscope
    (chapter 8) gets there. The row stays, but `missable`.
  - 20024 (1509) is behind the sewage canal and needs the Periscope (chapter 8). It leaves stage 1 and stays in stage
    2 with region Castle Finale; ID 20024 stays reserved.
  - The ten late-game spots (20026-20028, 20030-20036) were taken in the natural story playthrough. They enter stage 1
    together with the region rule of stage 2 (D1 = B), by the programmer's decision.
- **A spot becomes a check only after someone reached it in the game** (walked to it, or its flag was done in a natural
  playthrough). The chapter mask alone was wrong for most of the first candidates (the warehouse sailor, the ferry, the
  Periscope), and a static test cannot see a blocked way.
- **1549 (20039)** needs a closer look before its stage: the step scene 1552 takes the $100 back.
- **V2 and V3 done for stage 1** (build a744a95, one generated four-player seed with one slot per game version,
  Archipelago 0.6.8, BizHawk 2.9.1). V2: all 13 new scripts, started twice each on the patched ROM of all four versions
  (52 cases): the first start sets the own flag (value 8; 349 and 2032 end at 9) and gives nothing from the game, the
  second changes nothing; the unpatched baseline gave the listed rewards on Metabee USA (all 13) and the medal of 267
  on the other three. V3, live with the client on Metabee USA only: 20014, 20021 and 20030-20035 were collected by hand
  and sent exactly once with no vanilla reward; 20020, 20026, 20027, 20028 and 20036 were sent when the client
  connected or a later save was loaded (not opened by hand with the client connected). The other three versions were
  not tried live. M7 was answered later, see Missing measurements.
- **M3 done for the stage-1 rows.** Measured on Metabee USA, from chapter 9 saves (after the credits, the latest
  chapter) with the
  patched ROM of build a744a95, BizHawk 2.9.1, no client: walked from Riverview, 20014 (267) and 20021 (349, back
  entrance of the cave) were reachable and taken; the seven castle chests (20030-20036) were reachable by the Periscope
  from the Riverview docks to Medabot Island (no ship in chapter 9), through the castle, both cellar floors, both arrow
  floors and the treasure room, and taken; the three Fort Fiyun spots (20026-20028) were reachable by Wings of Wind
  (factory and both mazes open) and taken. The save had already emptied the castle chests and the Fort Fiyun spots, so
  their event flags (and the castle box flags 2240-2245) were cleared in RAM before entering the maps, to see that the
  closed objects are present in chapter 9; the way itself was walked with the unmodified save for six castle chests
  (20030-20035). Limits: Metabee USA only (the chapter masks are the same in all four ROMs, V1); going back in the
  middle of chapter 8 was not walked. 20020 stays missable, so no missable flag changes and nine rows stay missable.
- **Counts.** Stage 1 is the missable fix (eight existing rows) plus **13 new locations**: 20014, 20020 (missable),
  20021 and the ten late-game rows (20026-20028 region Fort Fiyun Return, 20030-20036 region Castle Finale). That
  gives **24 checks in total** (22 in the default categories). Stage 2 is the rest: 20024, 20025, 20038-20044 and what
  the closer looks clear. Every count above that assumes 11, 20, 22 or 33 is superseded by this. The npc_gift category
  stays without locations for now.
- **Object word.** The 16-bit word of an object keeps the script number in its low 12 bits; bits 13 and 14 are object
  flags (the Nae medals 236-241 carry `0x2000`), bit 15 is the step trigger. (The plan's `flags<<14` was wrong.)
- **V1 done.** `analyze_rom.py --locations --scripts ...` on the four ROMs: 190 lists with pointers inside the ROM, 2177
  objects of 2089 scripts, identical in all four, chapters 0 to 9 only. The `object_table_offset` values of this plan
  are confirmed. The 13 stage-1 scripts, 1509, 534 and the warehouse four parse, hold the expected reward opcode and set
  their own flag; only 534 tests something before its reward.

## Stage 2, measured (2026-12-26, amendment)
V1 on all four original ROMs; the ways walked in BizHawk 2.9.1 on the original Metabee USA ROM, all nine spots taken by
hand from savestates of the natural story playthrough (random encounters off).
- **V1:** all nine scripts parse and are the same in the four ROMs (only the medal of 893 differs). Nothing else sets
  or clears their flags, and none tests anything before its reward. No part is on the M2 list.
- **1766 and 1767 set no done flag,** only the event's value to 1. They need `event_value`. The other seven set the
  done flag (1736 also the value 1).
- **1549 and 1552:** 1549 gives $100 and arms the step scene 1552 at (5,7), which takes $100 back (`3B`). If only the
  gift were blanked, the scene would take $100 of the player's own money. So the row blanks `3A` and `3B` in both
  scripts. Measured: $14.20, after 1549 $114.20, after 1550 $164.20, after the scene $64.20. Only the $100 goes back.
- **The chest side of the medal room** is closed when the player first comes in and open later in chapter 5, before
  LC-6. Both objects exist in chapter 5 only, so 1549 and 1550 stay missable.
- **The base entrance (1503, 1509) is after the ending.** The masks (7-9 and 5-9) promise more than the game gives: the
  statue in Medaropolis Area 2 is the only door to the base, and it stays shut in chapter 8 (walked, right after
  getting the Periscope); in chapter 7 its script is text only. In chapter 9 a guard (1518) turns the player away
  without the rally badge (item 0x2C), which only the Partsun Rally opening (1034, chapter 9) hands out. With the badge
  and the Periscope both chests were taken from the canal. In chapter 5 there is no Periscope.
- **The water maze (1766-1768) is after the ending.** In chapter 6 all three lie across open water and there is no
  Periscope. In chapter 9 the Silver Locket flies to the Kodine Kingdom from outdoors. Babonera (1780) blocks the shore
  until the player, badge in hand, has talked to Margarita in the flower garden (1750); then all three were taken.
- **The flower garden (1736) is not missable.** It was taken in chapter 6 in the natural playthrough, and in chapter 9
  (flag cleared in RAM first) the chest is closed, reachable and gives its Medabot.
- **893** exists in chapter 8 only and can be passed by: missable.
- **Effect.** 33 checks: medal 3, chest 27, boss 1, minigame 2. 12 are missable and 6 are after the ending. With the
  default options 15 spots can hold an important item (14 in 0.3.0); the other new spots hold filler. With
  `include_missable_locations` it is three more. With a collection goal the after-ending spots count like 20013.
- **V2 and V3 done** (build of commit 8355e7d): every script on the patched ROMs of all four versions, and all nine
  spots collected by hand with the client on Metabee USA, each sent once. One batch on Metabee Europe misbehaved once
  and could not be reproduced. Details in CALIBRATION_NOTES, "Fifth pass".

## Stage 3, measured (2026-12-26, amendment)
Script facts from all four original ROMs; ways walked in BizHawk on the original Metabee USA ROM, spots taken by hand.
- **M1 (stage 3 rows):** other scripts test or take items 0x03 (416), 0x20 (841), 0x24 (889, 890), 0x1B (1882; 1849
  and 1850), 0x1A (1882 trades it), 0x29 (534), 0x10 (1261) and 0x1D (1705). Nothing tests 0x2D (Gold Black Lure, 1779)
  or 0x30 (Game Boy Red, 1501).
- **Dropped, 8 rows:** 20023, 20045-20050, 20052 (reasons in the class A table). D5 has no rows left (534, 1501 out).
- **Docks Warehouse 20015-20018** (286, 284, 287, 285, map 32; matches "Measured after approval"): one part each
  (model 0x27), own done flag, no other setter or clearer. The sailor is gone in chapter 9; all four walked and taken.
- **1779 (20051):** gives item 0x2D (opcode `36`), sets only its event's value 1. Reached on foot (no Periscope) after
  the talk with Margarita (1750), like 20042-20044.
- **1705 (20053):** medal (Devil in Metabee, differs in Rokusho), sets value 1. It tests item 0x1D, Fiyun Stone (`4B`)
  and takes it (`37`), so it breaks rule 8. The stone comes from script 1948 (Fort Fiyun Hexagon Room, chapters 7 to
  9). Walked in chapter 9: the stone was still there, flown to the Kodine Kingdom, traded, medal received. The spot can
  never be missed, hence the exception D11. Only `3C` is blanked; 1948 and the stone stay vanilla.
- **1994 (20054) and 1992 (20055),** Ninja House left room: $5 with value 1, and one part (Curewater) with its own done
  flag. Both taken.
- **Bosses (M5, M6):** 1627 (Big Cave Maze, Gillgirl, chapter 5 only) gives a part (differs in Rokusho), then sets
  chapter 6 itself (`6B 06`), then its done flag. 780 (Castle cellar, chapter 8): reward part, done flag last; walked:
  script 775 at the only other exit pushes the player back until 780 is done. 877 (deep cellar, chapter 8): two parts
  (model 0x5E), done flag last; its step tile is the only way from the door to the treasure room and the laboratory
  (final boss). In all three the reward follows the last won fight and the flag comes at the very end. All three are
  story-forced, so normal locations. Region: 1627 stays in its map's area Fort Fiyun (later than the chapter 5 area);
  780 and 877 get "Castle Finale".
- **Kannie's boxes (402, 403), Mt. Odori:** two separate gifts, not one choice. The first pick is forced (the player
  cannot leave without one); after the scene outside (394) the player can take the water taxi downstream, talk to
  Kannie (400) and take the other box too (done by hand). Script 104 sets both done bits before the scene, 397 clears
  them and sets event 399 to value 3. Each box also writes the other's event, and 400 writes both, but only the 3-bit
  value (`17`), never the done bit (measured: after the big box 402 is done, 403 only has value 1). So the done bit
  alone reports a false check early in chapter 2; the existing
  `all` detection (event 40x done and event_value 399 ≥ 3) is right. `all` accepts `event_value` children: checked in
  `effects.Snapshot.detected` and `data_loader.detect_problems`, and `test_all_detection_needs_every_part` already uses
  one. The player picks which box comes first, so neither is guaranteed: both missable.
- **Nae's Medabot gift (20060):** Research Center, Nae's room, chapter 4 after her Robattle; four parts of the chosen
  Medabot, no Tinpet. Givers: 218, 220, 221 in Metabee; 219, 220, 221 in Rokusho (218 gives nothing in Rokusho, 219
  nothing in Metabee). Their done bits are set and cleared by scene scripts (unusable), but each giver sets event 171 to
  its own value (1 to 4) and no other script writes that value (208 sets and 1192 clears only the done bit). In chapter 8
  Nae offers a second Medabot through the same scripts; it becomes empty too, one check in total (D10). Not in chapter 9.
  Region Medaropolis (the gift starts in chapter 4; the map lies in Riverview).
- **2101 (20061),** Mt. Odori right side medal (Jellyfish in Metabee, differs in Rokusho), on the treasure island of
  20020. 104 sets only the done bit and 305 clears it; value 1 is set only by the pickup, so `event_value` 1. The chest
  305 beside it must be opened first. Taken in chapter 2; same access as 20020 (ferry scene, later only the Periscope),
  so missable.
- No reward part is on the M2 list.
- **Patcher (checked in code):** `apply_script_rewrites` stops the patch when a listed script holds none of the listed
  opcodes (`test_a_script_without_such_a_reward_stops_the_patch`), and the patch does not know the game version at
  generation. Confirmed on all four ROMs: 218 holds no `38` in Rokusho and 219 none in Metabee, so the Nae row needs
  D12.
- **NG-4 (checked in code):** `TestEveryCategorySelectionFills` expects "no locations" only when `select_locations`
  is empty; with only `shuffle_npc_gifts` it now has 3 rows and runs the real fill. With missable spots closed all three
  are excluded: the pool is then all filler (`build_item_pool`: free slots 0), no gates (`part_gate_thresholds` returns
  `{}` with no parts), and the story goal is an event, so it fills. With them open they are normal spots. A collection
  goal with only gifts lowers its count to fit (existing note). The manual case NG-4 must change (step 6).
- **Effect.** 48 checks: medal 5, chest 34, boss 4, minigame 2, npc_gift 3. 16 missable, 14 after the ending. With the
  default options 46 are active (minigame off) and 18 can hold an important item (15 in 0.4.0: the 3 boss rewards are
  new); with `include_missable_locations` 33. Trainer Robattles stay stage 4.
- **Deviation (code): the part gates.** `per_area` in `worlds/medabots_rpg/__init__.py` now leaves out spots after the
  ending. With a medal or medapart goal those spots are open, but they need the goal event, which needs every gate. The
  four warehouse spots lie in the first area, so the gates asked for parts that could not be found in time and
  `test_every_goal_small_and_large` (medapart goal 300, standard logic) failed to fill. Pinned by
  `TestGatesIgnoreSpotsAfterTheEnding`. `test_goal_fits_the_pool` now uses chests only, its premise no longer held with
  every category on.
- **V2 and V3 done** (build of commit a5e74bd): all 18 scripts on the patched ROMs of all four versions, and all 15
  spots collected by hand with the client on Metabee USA, each sent once. Details in CALIBRATION_NOTES, "Sixth pass".

## Missing measurements
- **M1 (answered for the stage 3 rows, see "Stage 3, measured"; a full name list is not needed):** item names for ids
  0x00-0x36 (the game's item name text), plus the opcodes that test or take
  an item. Assumption to check: `0x37` takes an item (give/take pairs: `0x3A`/`0x3B`). The test opcode can be found in a
  script known to consume an item. Output: a list of item ids that some script tests or takes. Those are never
  blanked.
- **M2 (answered, see "Measured after approval"):** the part-test opcode, read from door scripts 868/870 (they test
  Plate Beam, model `0x6C`). Then run `analyze_rom.py --opcode 0xNN` on all four ROMs and list every part id that a
  script tests. A part reward whose part is on that list is excluded. Assumption to check: `0x39` takes a part.
- **M3 (answered for the stage-1 rows, see "Measured after approval"; open for stage 2):** returning to an area in later
  chapters. One walk per area from a later
  savestate (V3).
- **M4 (answered, see "Stage 3, measured": 104, 305, 397, 208, 1192; the rest is avoided by event 171's value):** what
  scripts 104, 400, 43, 144, 207, 208, 226, 227, 233 and 305 do, and whether anything reachable
  starts them before the player takes the reward.
- **M5 (answered for 1627, 780 and 877, see "Stage 3, measured"; open for stage 4):** in a fight script, whether the
  flag is set after the win and the rewards, like 368.
- **M6 (answered for 384, 780, 877 and 1627):** whether 384 (20002), 780 and 877 are on the only story path
  (opcode
  `0x6B` in the script, or a play-test log).
- **M7 (stage 1, answered):** how much money comes in from elsewhere (do Robattles pay?). The Melt head costs $6 in
  chapter 5, and stage 1 blanks $11 before chapter 5 (20020 and 20021). Robattles pay nothing, but each win gives a part
  and part shops buy parts; no payment up to chapter 5 can lock the story (CALIBRATION_NOTES).

## Reuse
- `data/locations.json` rows, `neutralize`, `detect` (`event`, `event_value`, `all`), `missable`, `requires: "Story
  Complete"` (after-goal), and the `absent` status for candidates that fail: all exist already.
- `data_loader.validate`, `rom.py` script rewrites (already refuses two locations blanking the same script), and
  `locations.progress_type`.
- `tools/analyze_rom.py` (`reward_scripts`, `--opcode`, script walk) and `rom_scripts.iter_script`.
- BizHawk recipe in `docs/CALIBRATION_NOTES.md` §"Starting scripts and warping", `tools/lua/dump_ram.lua` and
  `tools/ramdiff.py` for before/after snapshots.
- New: the map-object reader in `analyze_rom.py`. Nothing in the repo reads the object table yet, and only it gives the
  chapter mask on all four ROMs. New: the `region` field, because a location's region can no longer always come from
  its map.

## Code layout
- `worlds/medabots_rpg/data/locations.json` — new rows per stage. Optional new field `"region"`. Update `_comment`.
- `worlds/medabots_rpg/data/rom_versions.json` — per version `object_table_offset` (start of the 190 map-object list
  pointers): Metabee US `0x483780`, Metabee EU `0x483234`, Rokusho US `0x4837A0`, Rokusho EU `0x483254`. Confirmed by V1
on all four ROMs
  (D8).
- `worlds/medabots_rpg/data/regions.json` — stage 1 (D1 = B): two map-less areas after "Kodine Kingdom".
- `worlds/medabots_rpg/data_loader.py` — `RomVersion.object_table_offset`, `LocationDef.region`, validation of both.
- `worlds/medabots_rpg/regions.py` — place a location in `definition.region`.
- `worlds/medabots_rpg/__init__.py` — per-area counts for the gates by `loc.region`. Two behaviour changes that stage 1
  forced (found by the fill tests): `required_items` counts every active location, because an excluded (missable)
  location with a rule still has to be reachable for "full" accessibility (the locker trade needs its Spreader on an
open
  spot); and the gate cap counts only open locations, because a filler-only spot cannot hold the parts a gate asks for.
- `tools/analyze_rom.py` — `map_objects()` and `location_report()`, CLI `--locations` and `--scripts N,N,…`.
- `tools/tests/test_analyze_rom.py`, `worlds/medabots_rpg/test/test_data.py`, `test_generation.py` — tests below.
- Docs: listed in Steps.

## Data
- `locations.json` row, new optional key `"region": "<area name>"`. If missing, the region is the map's area. It must
  name an area whose index is ≥ that of the map's area.
- `regions.json` (D1 = B): insert `{"name": "Fort Fiyun Return", "from": "Kodine Kingdom", "map_prefixes": []}` and
  `{"name": "Castle Finale", "from": "Fort Fiyun Return", "map_prefixes": []}`, and change Ninja Park to `"from":
  "Castle Finale"`. That gives 13 areas, still one chain. The goal event stays at Ninja Park's clear.
- `rom_versions.json`: `object_table_offset` (hex string, required for all four versions).
- Object record (8 bytes, list ends at `0xFF`): x u8, y u8, u16 (bit 15 = step trigger, bits 13 and 14 object flags, low
  12 bits the script number), u16
  graphics, u16 chapter mask (bit n = chapter n).

## Interfaces
- `analyze_rom.map_objects(rom, data, version) -> dict[int, list[dict]]`. For each script: `{map, map_name, x, y, step,
  chapters}`.
- `analyze_rom.location_report(rom, data, scripts) -> list[dict]`. For each script: `parses`, `rewards` (opcode,
  operand hex, description), `objects`, `set_by`, `cleared_by`, `other_flags`, `sets_chapter` (has `0x6B`),
  `takes_money`. With `--locations`, every location row's `neutralize` scripts as well. It reports
  `"missing reward opcode"` when a listed opcode does not occur. Output goes into the JSON report and the summary.
- No change to the client or to slot data.

## Security and user data
None. Never commit ROMs, saves or savestates, and never put local paths or user names into location names or docs.

## Steps
**Stage 1 (missable fix + 13 locations with the region rule, target 0.3.0; as shipped)**
0. M6 for 384, then `"missable": true` on the existing rows per D2 (20002, 20004, 20006, 20008-20012), with the
   `missable` ID test and a CHANGELOG "Fixed" entry.
1. M2: the part-test opcodes from scripts 868/870 and the tested part ids on all four ROMs, in
   `docs/CALIBRATION_NOTES.md`
   "Fourth pass: more locations". Rows whose part is on the list are dropped (20019, 20022, 20029, 20037).
2. `object_table_offset` in `rom_versions.json` and `RomVersion`; `map_objects` and `location_report` in
   `analyze_rom.py`
   with tests on the synthetic-ROM fixture.
3. The region rule per D1 = B: `LocationDef.region` with validation, `regions.py`, the gate counts in `__init__.py`, and
   the two map-less areas in `regions.json`.
4. V1 (static, all four ROMs) with `analyze_rom.py --locations --scripts ...`: every script parses, has the reward
   opcode, the same object and mask in all four, no other setter except 157, and tests nothing before its reward. Result
   table in CALIBRATION_NOTES.
5. V2 (BizHawk, start by number) on the patched ROM of all four versions and the original; V3 (client connected, Metabee
   USA): spots opened in natural play, each check sent once, no vanilla reward. A spot becomes a check only after
   someone reached it in the game.
6. Rows 20014, 20020, 20021, 20026-20028 and 20030-20036 as `verified` with `detect: event`, one `neutralize` opcode and
   a
   `_note`; `region` where the object exists only from chapter 7 or 8; 20020 `missable`.
7. Tests (below), docs, CHANGELOG `[Unreleased]` (Added, **BREAKING** data).

**Stage 2 (9 locations, target 0.4.0)**
1. V1 and the walks (done, see "Stage 2, measured").
2. Rows 20024, 20025 and 20038-20044 exactly as in the stage 2 table, each with a `_note`. No code change is expected:
   `event_value`, `requires`, `missable`, `region` and two scripts in one `neutralize` all exist.
3. Tests: counts per category (3, 27, 1, 2), the 12 missable IDs, the `region` override IDs (plus 20038), the 6
   after-ending IDs, `event_value` for 20042 and 20044, and 1552 blanked together with 1549. From the last review of
   stage 1: no hard-coded number in `test_goal_fits_the_pool`, and one shared set of the missable IDs.
4. Docs and CHANGELOG as in "Docs per stage"; PLAYTEST gets the new spots in LC-12 and LC-14 and a case for the spots
   after the ending (badge, Silver Locket, Periscope).
5. V2 on the patched ROM of all four versions, V3 with the client on Metabee USA. Results into the docs.

**Stage 3 (15 locations, target 0.5.0)**
1. V1 gate, `analyze_rom.py --locations --scripts 284,285,286,287,1779,1705,1994,1992,1627,780,877,402,403,218,219,220,
   221,2101` on all four ROMs. Stop and report (no silent redesign) if any of these fails:
   - 402 and 403: the only scripts that write a done bit (`13`, `12`) of 402 or 403 are 104, 397 and the box itself.
     The report also lists 400 and the other box, because they write the 3-bit value; that is expected and harmless.
   - 218-221: each giver writes a value to 171, no other script does. 218 (Rokusho) and 219 (Metabee) hold no `38`.
   - Every other script: parses, holds its blanked opcode, same object and mask in all four ROMs.
2. Rows in `data/locations.json`, exactly as in the stage 3 tables, `status: "verified"`, each with a `_note` (what it
   gives, how it is detected, why missable / after the ending / forced). 20015-20018, 20051 and 20053-20055 get
   `"requires": "Story Complete"`; 20059-20062 `"missable": true`; 20057, 20058 `"region": "Castle Finale"`; 20060
   `"region": "Medaropolis"` and `"script": 220`. Update the file's `_comment` (20015-20018 used; 20019, 20022, 20023,
   20029, 20037, 20045-20050 and 20052 unused).
3. If D12 = a: optional key `"by_version": {"metabee": [218], "rokusho": [219]}`
   in `neutralize` (scripts blanked only on that game version; `scripts` keeps 220, 221).
   - `data_loader._neutralize_problems`: keys must be `RomVersion.version` values, scripts in range, no script both in
     `scripts` and `by_version`.
   - `rom.collect_rewrites`: emit `{"script", "opcodes", "version"}` for those; the duplicate check covers all.
   - `rom.apply_script_rewrites`: `identify_rom(rom, data).version`, skip rewrites of the other version. No
     `PATCH_FORMAT` bump (the data hash already refuses older patches).
   - `tools/analyze_rom.location_scripts`: take a version and add only its `by_version` scripts.
4. Tests (below under "Stage 3 tests").
5. Docs and CHANGELOG (step 6), then V2 and V3 (step 7).
6. Docs: README (Status row and "only 33 checks" → 48), `en_Medabots RPG.md` (48 checks, 16 missable, the new
   after-ending spots, Nae's chapter 8 offer gives nothing), DESIGN (33 → 48; rule 8 exception if D11 = a),
   CALIBRATION.md Step 2 (rule 8 exception; the `all` pattern for a done bit that a scene sets and clears),
   CALIBRATION_NOTES "Sixth pass" (V1 table, M-results, V2/V3), PLAYTEST: NG-4 rewritten to use only `shopsanity`
   (still no rows, same message), LC-12 gets the new spots, new cases for Kannie's two boxes, Nae's gift and the
   chapter 9 spots (warehouse, Ball Room with the Fiyun Stone, Ninja House). CHANGELOG `[Unreleased]`: Added (15
   checks, 48 in all, counts per category), Changed (**BREAKING**: data hash).
7. V2 on the patched ROMs of all four versions, each script started twice (first start: detection holds, nothing
   given; second: nothing changes) and the unpatched baseline. Set the preconditions first: chapter 4, event 171 value 0
   and the giver's own event at value 2 for 218-221 (its question starts on "No"); event 399 value 3 and events 402/403
   at 0 for the boxes. 1705 needs the Fiyun Stone. V3 with the client on
   Metabee USA by hand: each spot sent once, no vanilla reward. Results into the docs. Release only on the
   programmer's word.

**Stage 3 tests**
- `test/support.py`: `MISSABLE_IDS` adds 20059-20062 (16); `AFTER_ENDING_IDS` adds 20015-20018, 20051, 20053-20055
  (14).
- `test_data.py`: per category `{"medal": 5, "chest": 34, "boss": 4, "minigame": 2, "npc_gift": 3}`; missable count
  16; region overrides add 20057, 20058 (Castle) and 20060 `("Riverview", "Medaropolis")`; pin 20015, 20056, 20059 and
  20062 by name; unused IDs `{20019, 20022, 20023, 20029, 20037, 20045..20050, 20052}`; Kannie rows use `all` with
  event_value 399 ≥ 3; Nae row detects event_value 171 ≥ 1 and blanks 218-221; 20053 blanks only `3C`; 20051, 20053,
  20054, 20061 detect value 1 of their own event; the three boss rows detect their own event and blank `38`; update the
  after-ending docstring.
- `test_effects.py`: 402 done with 399 value 0 → nothing; with 399 value 3 → 20059 only (not 20062); 171 value 3 →
  20060; 2101 done alone → nothing, value 1 → 20061.
- `test_generation.py`: `TestOnlyMedalPickups` → five medal spots, excluded `{20038, 20053, 20061}` (rename the test);
  `TestMissableSpotsHoldFiller` `(16, 14)`; new `TestOnlyGifts`: only `shuffle_npc_gifts`, three spots all excluded by
  default, fills and is beatable; with `include_missable_locations` all default, fills; `TestLateSpotsHaveTheirOwnAreas`
  adds the deep cellar battle (Castle Finale), Nae's gift (Medaropolis) and Gillgirl (Fort Fiyun).
- `test_rom.py`: the shipped-rewrite set adds 284-287, 402, 403, 780, 877, 1627, 1705, 1779, 1992, 1994, 2101 and
  the Nae scripts. With step 3: a `rokusho` rewrite is skipped on a Metabee ROM and applied on a Rokusho ROM
  (`build_rom(version.header_id)`), the shipped-rewrite test counts `by_version` scripts; `test_data.py`: an unknown
  version key is rejected; `tools/tests/test_analyze_rom.py`: `location_scripts` per version.
- Run `tools/dev.sh test`, `tools/dev.sh lint` and `tools/dev.sh build`.

**Stage 4 (trainer Robattles, its own plan amendment after stage 3, per D6)**

Done in `docs/plans/011-trainer-robattles.md` (eight fights, 20201-20208; 407 is missable there, not persistent).

## Tests
- `test_permanent_ids_do_not_change`: also pin 20014 and 20030 by name; the dropped and reserved IDs stay unused.
- Verified locations per category (medal 2, chest 19, boss 1, minigame 2 = 24). This fails if a row silently moves
  category.
- Every `event` detection on flag n names script n in `neutralize` (exception: 20001).
- The IDs with `missable` are exactly the expected set (9); the IDs with a `region` override are exactly 20026-20028 and
  20030-20036.
- Validation: unknown `region` → rejected; `region` earlier than the map's area → rejected; a row without `region` gets
  its map's area; a missing `object_table_offset` → rejected.
- `test_story_areas_form_one_chain`: 13 areas; the two map-less areas sit before the Ninja Park.
- Gate counts: a spot counts toward its region and not toward the area of its map; for every category choice and logic
  mode no gate exceeds half the open locations of the earlier areas.
- Generation with the real default options: a YAML with `{}` generates, and after a real fill `fulfills_accessibility()`
  and `can_beat_game()` hold, over several seeds, every goal (small and large) and every category selection with
missable
  spots closed and open. The existing WorldTestBase suites run with the defaults.
- `rom.py`: building the rewrites for all locations raises nothing (no script is blanked twice).
- `tools/tests/test_analyze_rom.py`: objects are decoded from a synthetic list (x, y, step bit, chapter mask, `0xFF`
  end,
  an object flag that is not part of the script number, a list that runs past the end of the file); a location whose
  reward opcode is missing is reported; tests before the reward are listed.
- Run `tools/dev.sh test`, `tools/dev.sh lint` and `tools/dev.sh build`.

## Docs per stage
- `worlds/medabots_rpg/docs/en_Medabots RPG.md`: the check count, what is missable, chapter 9 spots.
- `README.md`: the Status row "Check locations" and the line "only 11 checks so far".
- `docs/CALIBRATION.md` Step 2: the selection and missable rules, the `region` field, `analyze_rom.py --scripts`.
- `docs/CALIBRATION_NOTES.md`: "Fourth pass: more locations" (M-results, the V1/V2 tables), and "What is left" item 2.
- `docs/DESIGN.md`: Locations (region rule, missable rule), Logic (13 areas if D1 = B), G5 wording.
- `docs/PLAYTEST.md`: new cases LC-12 (stage 1 spots, natural play, sent once, no vanilla reward), LC-13 (ch7/ch8
  objects absent before their chapter), LC-14 (a missable spot holds filler with defaults). Results go to
  `docs/PLAYTEST_RESULTS.md`.
- `CHANGELOG.md` `[Unreleased]`: Added (new checks with counts), Changed (**BREAKING**: data hash. Some existing spots
  are now missable).

## Decisions for the programmer
- **D1 Where ch7/ch8 spots sit in the logic.** (A) a `region` field that moves them into the existing last region
  "Ninja Park" (opened after Kodine; correct timing, confusing name in spoilers and hints); (B) the same field plus two
  new map-less story areas, "Fort Fiyun Return" (ch7) and "Castle Finale" (ch8), between Kodine and Ninja Park (correct
  and readable; battle gates spread over 13 areas); (C) leave those 12 spots out. **Recommended: B.**
- **D2 Apply the missable rule to the existing checks too?** (a) yes: 20004, 20006, 20008-20012, and 20002 unless forced,
  hold only filler by default (honest, matches the README's "missable spots only hold filler"); (b) keep them as they
  are. **Recommended: a, in stage 1.** Today a Spreader that arrives after chapter 3 already makes 20006 impossible.
- **D3 Medabots (Tinpets) as checks (878, 1804, 1736, and Kannie's box).** (a) include, blanking `3D` as 1608 already
  does (the logic only counts Ikki's first Tinpet, but the player loses extra bots); (b) exclude them. **Recommended:
  a.**
- **D4 Chapter-9-only spots (stage 3: 1261, 1705, 1779, 1992, 1994).** (a) include as after-goal (filler with the story
  goal, real with collection goals, like 20013); (b) leave them out. **Recommended: a.**
- **D5 Spots that script 157 also marks done after the ending (534, 1501).** (a) include: a player who skipped one gets
  the check after the ending, never before the spot exists; (b) exclude. **Recommended: a.**
- **D6 Trainer Robattles.** (a) plan them now as stage 4 (9 persistent fights, opt-in); (b) a separate plan after
  stage 3; (c) never. **Recommended: b.**
- **D7 Shipping.** (a) one release per stage (0.3.0 = stage 1 gives 22 checks quickly, then 0.4.0, …); (b) one release
  after stage 2 or 3. **Recommended: a.** Each stage still needs your explicit release go.
- **D8 Data format.** Add `object_table_offset` to `rom_versions.json` and a map-object report to `analyze_rom.py`, so
  that chapter masks and the four-ROM proof can be reproduced from the repo. (a) yes; (b) keep that tool local and
  paste its results only. **Recommended: a.**
- **D9 Kannie's boxes (402, 403).** (a) two locations, 20059 big box and new ID 20062 small box (measured: the player
  can take both); (b) one location for the first box only, the second stays vanilla. **Recommended: a.**
- **D10 Nae's Medabot gift (20060).** Blanking 218-221 also empties the second Medabot Nae offers in chapter 8, with no
  second check. (a) include, one check, documented (no logic item is lost; Medabots are not in logic, like the
  blanked Tinpets of D3); (b) leave it out, ID stays unused, both offers vanilla, npc_gift keeps only Kannie's boxes.
  **Recommended: a.**
- **D11 Exception to rule 8 for the Ball Room medal (20053).** It trades the Fiyun Stone, which script 1948 offers in
  chapters 7 to 9 and so can never be missed. (a) allow such a trade when the tested item is always still obtainable,
  keep the item vanilla; (b) keep rule 8 strict, drop 20053. **Recommended: a.**
- **D12 Givers that differ by version (needed for D10 a).** 218 gives nothing in Rokusho, 219 nothing in Metabee, and
  the patch fails on a listed script without the opcode. (a) optional `by_version` scripts in `neutralize` (data and
  patch-meta format change, keeps
  the per-script safety check); (b) check per location instead of per script (any listed script holds an opcode;
  simpler, weaker guard); (c) leave Nae out (as D10 b). **Recommended: a.**

## Risks / follow-ups
- Money: blanking more money chests lowers income before the $6 Melt head in chapter 5. M7 showed that this cannot lock
  the story, so no money chest has to move or stay vanilla.
- Masks were read on Metabee USA, and the object lists match in all four ROMs. V1 repeats the check per ROM.
- "Persistent" by mask still needs the map to be reachable (M3, answered for the stage-1 rows). A failed walk makes the
  spot missable, not absent.
- Start-by-number runs can stall in dialogue in synthetic saves. Fall back to text-blanked test copies (the Squidguts
  method) and never commit them.
- The vanilla "You got …" text still names the removed reward. Known and accepted.
- Stage 3: Nae's chapter 8 offer gives nothing (D10), and the player keeps no extra Medabot from Kannie.
- About 7 old and 8 new spots become filler-only by default. Small seeds with only a few categories on get fewer
  progression spots. The generation tests cover that the pool stays valid.
