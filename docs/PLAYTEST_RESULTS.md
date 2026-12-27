# Play-test results (Step 5)

## Trainer Robattles (plan 011, build of `1893972`, 2026-12-27)

**LC-19: pass** on Metabee USA with the client and a local server. All eight fights were won from savestates with the
armor cheat; each check was sent once, only after the win. A lost fight and walking onto the map without fighting sent
nothing. Details and the runs on the other versions: [CALIBRATION_NOTES.md](CALIBRATION_NOTES.md), seventh pass.

## Ninth run: the first real multiworld, and the other versions (`v0.2.0`)

Plan 009. Release asset `medabots_rpg.apworld` of `v0.2.0`, frozen Archipelago 0.6.8, BizHawk 2.9.1. **Result:
all cases of plan 009 pass, and no new defect showed up in play.** Preparing plan 010 with the same data did show one in
the rules, D5 below.

* **Seed M**, three games on one local server: *Bee* (Metabee USA, `goal_medal_count: 2`, harsh traps), *Roku* (Rokusho
  Europe, `goal_medal_count: 3`) and *Hat* (A Hat in Time, played by the programmer in the real game).
* **Seed V**, a fresh server: *MetaEU*, *RokuUS*, *RokuEU*, with `include_version_exclusives`.

Fights used Auto with the armor cheat unless a row says otherwise. Bee started from older savestates, Roku played from New
Game to LC-2 naturally (random encounters off after LC-1, on for TR-3 and DG-7).

### Seed M: the multiworld

| Test | Result | Observed |
|---|---|---|
| MW-1 | **Pass** | Three slots online for the whole run. Pouches, traps and checks only ever showed up in their own game. |
| MW-2 | **Pass** | Bee's arcade win sent the Brewing Hat, her trade the Ice Hat; Roku's LC-3 and LC-2 sent a Health Pon and a cosmetic. One server line each, and Hat used both hats. |
| MW-3 | **Pass** | Hat's Umbrella and Blue Vault Brewing Crate held a Spreader for Roku and one for Bee. Both were in a Robattle at that moment: delivered after it, count 1. |
| MW-4 | **Pass** | Bee's trade partner refused without a Spreader and nothing was sent. The vault it came from needs the Brewing Hat, which is Bee's arcade prize. After the trade the Ice Hat opened Hat's cage with Bee's goal medal. |
| MW-5 | **Pass** | Roku's `!collect`: 5 parts and 3 medals 0 → 1, wallet £11.20 → £158.40 (large pouch, then a drain). Hat's `!release`: 5 parts and a medal for Bee, once each. Automatic release and collect followed both goals. |
| MW-6 | **Pass** | `!hint` from Bee, Roku and Hat each named the right item, location and world. |
| MW-7 | **Pass** | Bee's first medal did not complete the goal, the second did. One *Goal Complete* each for Bee and Roku, also after restarting both clients on savestates from before the goals. |
| LC-1, LC-3, LC-2 (Rokusho Europe) | **Pass** | Natural play. One check each; no Bat, Switching, Burly, Spider medal or salvaged part received in the game. |
| LC-4 | **Pass** | Losses send nothing. A real win by button presses sent the prize once; winning again after a reload sent nothing. |
| LC-5 | **Pass** | One check, no Head Shutter, the received Spreader was back about 3 s after the trade. |
| LC-11 | **Pass** | Second half: Roku's LC-1 held Bee's Left Arm: Fan. Only Bee received it, once. |
| DG-4, DG-6, DG-7, DG-11 | **Pass** | A pouch waits in the Medaparts screen, through the Koji and Squidguts scene, a random Robattle and the arcade game, then arrives once. |
| TR-1 | **Pass** | Normal: $21.20 → $15.90. |
| TR-2 | **Pass** | Harsh: $10.20 → $5.10; with the menu open it waits, then $5.10 → $2.55 once. |
| TR-3, TR-4 | **Pass** | Normal: one Robattle, then the usual rate. Harsh: two in a row, then the usual rate. |
| TR-6 | **Pass** | Ambush one step before a scripted scene with a fight: the scene plays as usual, the ambush comes on the next step after it. |
| TR-8 | **Pass** | A drain waits in a shop, an NPC's text, a chest's text and a cutscene; an Ambush received in a cutscene waits too. |
| TR-9 | **Pass** | Harsh Ambush armed, then every B menu and Medawatch screen opened: both Robattles still came, then the usual rate. This confirms the `battle_scene` fix. |
| IT-1, IT-3, IT-5 (Rokusho Europe) | **Pass** | One part per slot and the Cat medal under their own names, fitted and used in a Robattle; a female head is owned but not offered. Pouches add 10, 50 and 200. Kept through an in-game save and an emulator restart. |
| SV-2 | **Pass** (again) | After an older save the parts and medals are back in seconds; money received since is not, as designed. |

### Seed V: the other versions

| Test | Result | Observed |
|---|---|---|
| GP-5 | **Pass** on Metabee Europe, Rokusho USA, Rokusho Europe | New Game without a client for 12 to 33 minutes of game time: no crash, text intact. Music counts as unchanged because the patch touches no audio data. First in-game save, restart and Continue keep flags and parts. |
| SV-8 | **Pass** on the same three, with a save | Client joined at the title menu, New Game, the erase prompt left open, then 13 to 17 minutes of game time: no check, no goal. |
| CV-2 | **Pass** on Metabee Europe and Rokusho USA | IT-1, IT-3, IT-5 as on Metabee USA. LC-2 by shortcut (its script 384 was started by hand early in the story): one check, no part in the game, the item arrived once in the other slot. |
| IT-7 | **Pass** | Multi-Leg (Spidar) on Metabee and Power Driver (Sharkkan) on Rokusho: owned, fitted, fought with. |
| Wrong multiworld | **Pass** | *Invalid Slot; please verify that you have connected to the correct world*, nothing sent. |
| CN-3 | **Pass** | A copy of the seed on the programmer's server behind a real certificate, joined with `wss://` (TLS 1.3): a pouch from that server's console arrived once, also after reconnecting, and one check was sent once. |

### Metabee: long play and shops

| Test | Result | Observed |
|---|---|---|
| NG-1 | **Pass** | 62 minutes from Medaropolis back to Riverview and Mt. Odori: walking at random with encounters on, 187 Robattles (47 → 234 on the SAVE screen), 13 maps, one item a minute. 41 parts, medals, pouches and drains were right in the game's memory; two more medals were already owned. No crash, no stuck script. In-game save, emulator restart, Continue: position, wallet, parts, medals and story flags unchanged; nothing arrived twice after reconnecting. |
| TR-5 | **Pass** (again) | Ambush received on the Medashop's first floor (no encounters): counter 0 for 40 s, 32 on the street, a Robattle on the next step, a second one (harsh), then the usual count from 1. |
| LC-10 | **Pass** (complete) | One part bought in each shop that sells: Medashop floor 1 ($10), Medamall floor 1 ($13), Kodine Kingdom ($11), Ninja Park souvenir shop ($30, open only after the warehouse job). One part more each time, no story flag, nothing sent. Not shops: Medashop floor 2 (Medalink desk) and floor 3 (empty hall), Medamall floor 2 (café and gift counter that only greet), the area 3 "Shop" (link counter). |
| DG-11 (warehouse job), LC-9 | **Pass** | A pouch sent in the first Rubberobo's fight waits, then $197.80 → $207.80 once. One check on leaving the warehouse, no prize money. |

### Findings

| ID | Finding | Status |
|---|---|---|
| **D5** (P1, logic) | Eight of the eleven checks sit on objects that exist only in one or two chapters (20002, 20004, 20006, 20008 to 20012), but none is marked `missable`. README and DESIGN (G5) promise that such spots only hold filler. A player who leaves the chapter without the check can lose a progression item for good. Read from the chapter masks of the map objects, not met in play. | Open; stage 1 of plan 010. |

Weak spot of the long play's script: it ticked off Ambush, Rusty Armor and Medal Nap after any Robattle, so those 15 sends
prove nothing (it even reported two as missing, received on maps without encounters). TR-5 was therefore repeated on its
own; Rusty Armor and Medal Nap have no effect in this version and were not tested.

### Observations

* All 190 map object lists are the same in the four versions, so routes and scripts carry over.
* Rokusho USA shows the "previously saved data will be erased" prompt on New Game even with empty save memory. The clean ROM
  does the same.
* The Kodine Kingdom's shop sells Plate Beam for $25, so the eighth run's cell door needs no random drop.
* The Bat medal's script (236) only describes the medal until Nae allows taking one; started too early it sends nothing.

### Still open

* D5, and with it the exit criterion that every P1 finding is fixed or accepted.
* What plan 009 lists as not tested, first of all two people playing from separate machines, and the feel of the game for
  a person: both Medabots slots were played by an agent.

### How the setup was changed and restored

* The release's apworld was put into Archipelago's `custom_worlds` for the run and removed again. The 135 files listed
  before the run are unchanged, and so are `host.yaml` and `_persistent_storage.yaml`.
* The run used two copies of the BizHawk folder; the programmer's own folder, its settings and saves are unchanged.
* The programmer hosted a copy of seed V on their own server for CN-3; it is no longer needed.

## Eighth run: natural play from the Kodine Kingdom to the ending and the Ninja Park

Resumed from `kodine` with the seed and build of plan 003's check (frozen Archipelago 0.6.8, BizHawk 2.9.1, Metabee USA)
and played with walking and Auto fights only (armor cheat, random encounters off), except for the **two shortcuts**
below. **Result: the story plays through to the credits and the goal is sent once. LC-9 passes once its warehouse is
open, but the original game never opens it (new defect D4), so nobody can reach location 20013 in normal play.**

Chapters 6 to 8 (Kodine Kingdom, Fort Fiyun, Babyblu) and their fights sent no check, as intended: no location exists
there apart from the four chests already opened.

| Test | Result | Observed |
|---|---|---|
| LC-9 | **Pass** with shortcut 2; unreachable without it (D4) | Nothing sent on waking in chapter 9, on entering the park, on crossing the prize tile or on starting the job (event 2018 done, 1971 cleared). All four Rubberobos caught, the best result: `Money Drain Trap to Bee` sent once at the prize. No prize money ($197.80 → $148.35 is the trap's 25 percent). The part and item tables read the same before and after, so no Repair Spring. |
| GL-1 | **Pass** | Not complete before the ending. *Goal Complete* logged once, after the credits and back home. Ending script 2073 (the docks). |
| GL-2 | **Pass** | Reloading a state from the credits and replaying the way home, then one from after the ending: still a single *Goal Complete*. A Money Pouch sent after the ending arrived. |

A state from before that pouch does not get it again. That is intended: money and traps are counted on the server.

Shortcuts:

1. **Plate Beam.** The second cell door under Babyblu's castle (map 83, (2,10)) only opens with the head part Plate Beam
   (model `0x6C`) equipped; door scripts 868 and 870 ask for it. The save had none, so the test server sent it one
   (`/send`). *Not a dead end:* no script gives this part, but its owner Kappalord is a random encounter, and this run
   had those off. In all four ROMs, one of the four encounter entries of map 83 itself is a full Kappalord (battle 57),
   and two of four in the Kodine Kingdom and its water maze (maps 151 and 162). A player can therefore win the head right
   in front of the door, as often as needed. The drop itself was not tried.
2. **The missing scene.** Script 1964 was started once by hand, see D4.

### D4 (P1): the Ninja Park prize cannot be reached

A Rubberobo (object 1963) stands in front of the warehouse at (3,6) in map 173. Script 1964 sends him inside, but nothing
starts it: no object record in any of the four supported ROMs names it. This is a known bug of the US and EU releases;
it reportedly works in the Japanese one. An item placed at 20013 is therefore lost. With the story goal that is only
filler, but with a collection goal it can be an item somebody needs.

*A repair works.* The Rubberobo's own record (`03 06 AB 47`, found once in each ROM) names script 1963. Changed to
`03 06 AC 47` in a copy of the patched ROM, he stays until examined with A; then the missing scene plays and the
warehouse opens. Checked on Metabee (USA) up to the open door.

*Fixed by plan 004:* the patch now repairs this record in every patch (patch format 3, `bug_fixes` in
`rom_versions.json`), and 20013 is renamed "Ninja Park - Warehouse Rubberobo Chase Reward". **Checked, all pass** (new seed,
patched with the frozen Archipelago 0.6.8 client, BizHawk 2.9.1, Metabee USA, no script started by hand):

| Check | Observed |
|---|---|
| Patching the four clean ROMs | Each changes the one record byte, 59 bytes of reward no-ops and the identity block, nothing else. A second patch is refused. |
| The scene | The Rubberobo waits until examined from (3,7), then script 1964 plays; events 1963 and 1964 done, warehouse open. |
| The job | Nothing sent when it starts. One Rubberobo caught, then out: `Money Drain Trap to Bee (Ninja Park - Warehouse Rubberobo Chase Reward)`, once. No prize money ($247.80 → $185.85 is the trap). |
| Staying gone | After leaving and re-entering the park, and after an in-game save, a full reboot and re-entering: no Rubberobo, no scene, nothing sent again. |

The best result (all four caught, no Repair Spring) was played in the eighth run; its ROM differs from this one only in
the repaired byte. Rokusho and the European versions were checked by their patched bytes only, not played.

*Name.* The game calls the contest inside the Ninja House the "Hide & Seek House Tour". Location 20013 is a different
job: chasing the Rubberobos out of the souvenir shop owner's warehouse.

Way to the park, in chapter 9: see the Partsun Rally opening on the Medashop's 3rd floor (script 1034), fly to Mt. Odoro's
left side, then take the cave at (2,25) in map 34. Before the opening a ninja turns the player back (script 319).

## Seventh run: natural play from the Witch Castle to chapter 6 (same build as the fourth run)

Resumed from `castle_f2_gate` (before any castle skip) and played with walking and Auto fights only (armor cheat, random
encounters off); no script starts, warps or flag edits, except for one marked check of LC-9 at the very end. **Result:
LC-6, LC-7 and LC-8 pass in natural play. LC-9 was not reached: it only exists after the ending, and its check is sent
without the tour (new defect D3 below).** The sixth run's blockade was the missed fight, not a game or apworld defect. In
order, each scene started by itself:

1. Rubberobo #9 (script 701, "I am the 9th member of the Rubberobo Army!") at (16,11) in map 73, won.
2. Walking on to the elevator starts 702, the elevator rides to the 1st floor (765). The way left in map 70 is row 10;
   a walking character had hidden it in the sixth run.
3. Dark Master (script 674) in map 71, won. The witch's scene (686) gives Ikki's clothes back.
4. Outside: Erika's scene (628), the missing-girl scene (519), the queue (623, 625), second entry.
5. Milky at the hidden stairs (687), the prison guards (641), Shrimplips' helper and Shrimplips (642), all won.
6. Karin in map 71 (675) gives her Tinpet (not a location: nothing sent, as intended) and follows Ikki out; ferry home.

7. Chapter 4 (counter `0x03005FDF` = 4 after Dr. Aki, script 208): Nae's test fight (227) and her free Medabot (Aquacrown
   taken), Medaropolis, Karin's father (1174), Koji (1172, 1358), Hachiro (1211), Kirara's name tag (1456), the Monitor
   parts (1469), the food thief (1412), the Rubberobo kid (1415) and the Select Corps (1420); every fight won.

8. The Medalink: Nae (1005) and then Dr. Armond (1008, then the terminal again).
9. The three Screws (945), Hachiro's house with Eggy and the photo (1390, 1385), Rosewood School and Hachiro's class
   (1326), and the Select Corps headquarters (1046, then the guard 1040). The Knight Medal arrived as in the original.
10. The siege of the school: Koji's trick (1181), the Select Three (1232), the Right Key (1325), Gillgirl (1342), Hachiro
    in the principal's office (1301) and Seaslug (1310).
11. Hachiro's third fight (1396), the captain's scene (1191), Karin's father (1364) and Erika's fight (171): chapter 5.
12. Phantom Renegade at Dr. Aki's, Koji, the headquarters (the bulletin on the desk, 1052, is the fourth clue), the boy at
    the statue (1086), Dr. Armond (1083), the sewers and the guard with the password (1510), the base's dormitory.
13. **LC-6** in the base's medal room (map 144), see below.
14. The loose children (1426, 1094, 951), the Select Corps (1108, 958, 1196), the Ghost Medal, the Manhole Key, the secret
    meeting with its three duels and Seaslug (1571), the ant tunnels (1585, 1596, 1599, 1602).
15. **LC-7 and LC-8** in the queen's chamber (map 148), see below.
16. The ant queen's statue melted (needs a Melt head), the maze (map 149) with the Blasto (1617) and Arma-Head (1619)
    chests and the two boulders those heads break, then the henchman and Gillgirl (1627), won: chapter 6.
17. The room under the sea (map 150), the hero costume, the podium (1642): arrival in the Kodine Kingdom (map 152). The
    natural play stops here, at savestate `kodine`.

No location exists in steps 1 to 12, 14, 16 and 17, and none was sent there.

| Test | Result | Observed in natural play |
|---|---|---|
| LC-6 | **Pass** | Crate at (3,2): flag 1548 set, `Right Arm: Anti-Missile (Landmotor)` sent once and received, money stays $14.20. The game shows no text at all for this crate, so only the client reports it. The other bright crates only say "The box is empty." |
| LC-7 | **Pass** | Top left chest: `Hat Trick (Redlace)` sent once. The Medabots screen shows the same four bots before and after, so the chest's Tinpet is not given. |
| LC-8 | **Pass** | Bottom left, top right, bottom right: one check each. Money stayed $8.20 for chests 2 and 3; chest 4 held the player's own Money Pouch (Small), $18.20. Examining an opened chest again says it is empty and sends nothing. |
| LC-9 | **Fail** (D3), not reached in natural play | Sent on waking up in Ikki's room in chapter 9, without the tour. Seen by starting script 157 once on a throwaway state; the natural state and the server save were kept from before it. |
| LC-10 | **Pass** (partial) | Shop of the lady in the ant tunnels: Scorpion Dog head bought ($14.20 → $8.20), nothing sent. |

### D3 (P1): the Ninja Park prize is sent without the tour, and only exists after the ending

*Sent too early.* Location 20013 is detected by event 1971. Script 157, which plays in Ikki's room after an ending and
sets chapter 9, marks about 150 events as done, and 1971 is one of them. Starting script 157 in the running game: event
1971 went from 0 to done, and the server logged `Bee sent Medal: Ninja to Roku (Ninja Park - Hide & Seek House Tour
Prize)` with Ikki in his bedroom. The fifth run's shortcut started script 1971 itself, so it could not show this.

Starting the tour (script 2018) clears 1971 again and sets event 2018. Nothing else in the ROM touches event 2018, so
"2018 **and** 1971 done" would mean a finished tour, whatever its result. The client has no such combined detection yet.

*Only after the ending.* The game's object table gives every object a mask of the chapters it exists in. Everything on
the Ninja Park's main map, the prize included, has chapter 9 only; only script 157 sets chapter 9; and it runs after the
endings (1902, 2070, 2073) that also set the story goal's event 147. Logic opens the Ninja Park after the Kodine Kingdom
(chapter 6). With the story goal, whatever lies there can only be had once the goal is already complete. Needs a design
decision (filler only, or no location, when the story is the goal).

Fixed by plan 003: the check now needs events 2018 and 1971 (a finished tour), and the location requires Story Complete,
so with the story goal it only holds filler. Checked in BizHawk on Metabee (USA) with a new seed and the fixed build, by
starting the scripts from savestate `kodine` (it loads in the newly patched ROM):

| Script started | Event 1971 | Event 2018 | Sent |
|---|---|---|---|
| none (checks made in the savestate) | not done | not done | the ten other checks, not 20013 |
| 157, the scene after the ending | done | not done | nothing |
| 2018, the start of the tour | cleared | done | nothing |
| 1971, the prize | done | done | `Money Drain Trap to Bee (Ninja Park - Hide & Seek House Tour Prize)`, once |

The spoiler had a trap in that spot for both players, which is filler as intended. Money only fell ($78.20 → $58.65, the
trap); no prize money. The Repair Spring count was not read again. A tour played for real after the ending is still open
(LC-9).

Location 20001 (event 230) is marked done by story scripts as well (132, 157, 208, 227, 229): a player who never took
Nae's first medal would get that check later in the story. Read from the scripts, not seen (the check had been sent
before).

The scripts that set and clear events 147, 230, 1971 and 2018 and chapter 9 are the same in all four English ROMs. The
object table's chapter masks were read on Metabee (USA) only.

**Heads needed on the way, no logic problem.** The way out of the queen's chamber needs a Melt head (Scorpion Dog, $6.00
in the shop of the same area), then Blasto and Arma-Head, both from original chests in the maze that still give them.

**Location 20007 confirmed as absent in play.** The medals in the school's secret medal room are a display: examining one
runs script 1317 ("It's the Principal's collection."), and nothing is given.

**LC-1 finding extended: a third medal is lost too.** After her Medalink fight Nae (script 216) reopens the pedestals once
more. Taking the Chameleon medal (script 239, Yes) said "Okay, that's the one!", emptied the pedestal and set event 230,
but the medal case was the same before and after (Kabuto, Rabbit, Mermaid) and no check was sent. So a player loses two
of the original game's medals (chapters 3 and 4), not one. The story still goes on, and the visit is optional.

## Sixth run: natural play through the Witch Castle (same build as the fourth run)

Goal: play from the chapter-3 Witch Castle on to LC-6 to LC-9 for real. **Result: stopped in chapter 3**, before the
second castle visit. No new location was checked; LC-6 to LC-9 in natural play are still open.

Played for real: both Rappy races on the third floor (a race only starts once three Medabots are built; before that
"Yes" does nothing), the star maze, the elevator hijack and Rubberobos #1 to #8 on the second floor (fights on Auto with
the armor cheat; race results held at "win" by freezing `0x03005349`).

**Why it got stuck: Rubberobo #9 was missed (tester's mistake, not a game or apworld defect).** After the Moon Room
fight (#8, script 723) the same Rubberobo waits further along the route for a second fight: script 701, which 723 brings
back by clearing its event. A probe of map 73's right-hand part (entered through the Moon Room's lower exit) did report
script 701 there and was wrongly dismissed. In `castle_f2_gate` event 701 is not done. Decoding the battle table settles
who is who: 723 is a two-Medabot Magiclown party, 701 the three-Medabot one, and the Dark Master (Fligflag and two
Crimson Kings, battle 0x63) is script **674** (678 uses the same party).

The earlier explanation, an elevator waiting for event 730, was wrong: 742 is the first ride down from the third floor,
and its reference to 730 is probably just the character who speaks. The ride to the 1st floor is most likely 765.

Skips and state edits, in order (each recorded so the run can be judged):

1. Script 702 started (removes the corridor blockers 697/703 and re-arms 704 "We're moving on"), without fight #9.
2. Elevator dialog 766 and ride 767 started directly (floor value in events 766/767: 0 → map 70 "1F", 1 → 73,
   2 → 76). No floor reaches the 1F left path; map 70 from the elevator is a closed corridor, Metabee (653) blocks
   the right side.
3. Script 701 started and won on Auto, taken for the Dark Master at the time but really Rubberobo #9. **The Dark Master
   was never fought**, which is why Metabee kept saying "Go defeat the Dark Master first". Then scene 797 (warps to map
   71), wrongly taken for the scene after that fight.
4. Exit: map 72's guard Medabot (680, "Did you have fun?") is never removed, so the witch and the stairs down can't be
   reached. Event 661's done flag ("I can't get out of here") set by hand, ride 767 to map 70, walked out to Castle
   Square.
5. Scene 679 started (the witch gives Ikki's clothes back).
6. Scene 519 started ("Karin is missing"); Erika's event 625 done flag cleared by hand (normally scene 628 does it);
   Erika's scene 625 started.
7. Second entry failed: the front door says "You can't get in now" (618), the upper-right door "I can't get in from
   here" (631, never removed); the warp part of the first-visit door (626) ran but did not change the map. Stopped.

Mid-run reports first said #6 to #9 were missed, then that none were. Only #9 was: events 716, 717 and 723 are done in
the savestates from before the 702 skip, event 701 is not.

Confirmed in the seventh run. Everything after the 702 skip in this run is not valid evidence about the game.

Harness changes in this run: `scenescan.py` lists every step-on scene with its script number; the current map's object
script list is at `0x03005664` (u16 entries, 4 bytes apart); `0x0300646A` is the running script's byte offset.

**Still open after the sixth run:** as after the fifth run.

## Fifth run: chapter 3, Medabot Island (same build as the fourth run)

| ID | Result | Notes |
|---|---|---|
| DG-8 | **Pass** | Island shop menu (main mode 2, sub-scene 11): a pouch sent from the server was held 600 frames, then arrived once after leaving ($11.20 → $21.20). |
| LC-4 | **Pass** | A loss (result byte `0x03005349` = 2) sent nothing and left event 494 at value 1. A win (result byte held at 1 with a cheat) raised event 494 to value 2 and sent `Left Arm: Sweat Cloak (Banisher)` to Roku once; the item list is unchanged, so the prize is not given. |
| LC-1, second medal | **New finding, low** | In chapter 3 Nae offers a second medal: event 230 is cleared and the pedestals reopen. Taking one sets event 230 again but gives no medal (the pedestal scripts' give-medal is patched out for LC-1) and sends nothing. The player loses the original game's second medal. Needs a design decision. |
| LC-5 | **Pass**, with a logic finding | The trade partner (script 606, at (4,8) in map 66) swaps her Head Shutter for a **Spreader** (Churlybear head). Without one she only asks. With a Spreader sent from the server: `Bee found their Left Arm: Gato Ring (Ambiguous)`, Gato Ring arrived, event 606 value 1, Head Shutter count unchanged (1, owned before from a battle), the Spreader was taken. |
| LC-10 | **Pass** (partial) | Bought a Hatchin head in the island shop ($19.20 → $14.20): nothing sent. The left locker room (absent location) was visited in the tournament with nothing sent. Rosewood's medal room and the other shops are later. |

| LC-6 | **Pass** (script shortcut) | Script 1548 started directly (calibration recipe) from the chapter-3 Witch Castle: flag 1548 set, no money ($14.20 unchanged), `Bee found their Right Arm: Anti-Missile (Landmotor)` once. |
| LC-7 | **Pass** (script shortcut) | Script 1608: flag set, `Hat Trick (Redlace)` sent to Roku; the Medabots screen shows the same three bots before and after, so no Medabot was given. |
| LC-8 | **Pass** (script shortcut) | Scripts 1609-1611: one check each (Alien medal and Speartail legs to Roku, own Money Pouch (Small)). No chest money: $14.20 stayed until the own pouch added $10. |
| LC-9 | **Pass** (script shortcut, one result only) | Script 1971: flag 1971 set, no money, no Repair Spring (count 0), `Medal: Ninja` sent to Roku once. Only the result branch the shortcut took was seen, not every tour result. |

The shortcut runs each location's patched script for real but outside its story context (no chest animation, no
walking there); it does not check that the places are reachable when `regions.json` says. Natural play stopped in the
chapter-3 Witch Castle: the first Rappy accepts a race but none starts (not solved). Harness changes in this run:
fights pick **Auto** on the action wheel (Status → Aim → Rotation → Auto, rotated with Right); a breadth-first warp
search (`mazebfs.py`) solved the castle's star maze (exit to map 77).

**Still open after the fifth run:** DG-11, LC-10 (Rosewood medal room, other shops), TR-2, TR-4, TR-6,
GL-1/GL-2/GL-5 (need the real ending), NG-1, CN-3, and LC-6 to LC-9 in natural play (LC-6 to LC-8 done in the seventh
run; LC-9 needs D3 fixed and the ending). The kit to resume (savestates,
seed, server save, harness) is outside the repo in `metabeecal/`.

**New finding (P1, logic): LC-5 needs a Spreader.** Nothing in the data or the rules models that the right-locker check
needs a Churlybear head in the player's hands; logic treats it as open on reaching Medabot Island. In the original game a
Spreader only comes from beating a Churlybear (random battles around Odoro) and getting its head as loot, or from the
item pool by chance. A seed can put progression behind it, which a player may only reach by grinding. Options: require
the Spreader item (or a "can win random battles in Odoro" rule) for the location, or exclude it from progression.

Route notes: the chapter-3 exit to the docks is not past the construction worker (object 14, removed only by chapter-setup scripts 2061-2063); walk around him on row 25 to the west edge (0,25). The arcade game opens in the Cat Medal quest after B Block, the Sabotina fight, the Medacoaster Rubberobo and returning the girl's medal. The harness's full fight cheat (enemy leg stats 0) stalled the Medacoaster battle; the armor-only cheat (`cheat 1`) did not.

## Fourth run: the rest of chapter 2 on the gendered build (`01cf3ab` + plan 001)

Walkthroughs used: Emperor-Justinian-I's GameFAQs guide
([24287](https://gamefaqs.gamespot.com/gba/915188-medabots-metabee/faqs/24287)) for the order of events, Kenshin
Xtreme's guide (the Portuguese translation of the third run) where the two differ.

Build: `01cf3ab` with plan 001 (part genders recorded in `game_tables.json`) applied, not yet committed. Seed A
regenerated with Battle Logic *standard*; frozen Archipelago 0.6.8, BizHawk 2.9.1, Metabee USA. The savestates of the
third run were lost, so the story was replayed from New Game with the client connected. Fights were won with the same
cheat as before; random encounters off while walking.

| ID | Result | Notes |
|---|---|---|
| IT-8 | **Pass** | `generate.log` has no genders warning. The spoiler heading reads "male medaparts (they fit Ikki's first Tinpet) needed to enter an area"; the largest number is 2, and the pool holds 6 male parts for Bee and 5 for Roku. In game, the male Metabee's head list offers Psycho Missile, Clay Flash, Cobrara, Missile, Tyranolaser and an empty slot, but not the female Brass head (Variablehair) Ikki owns. |
| LC-1 | **Pass** (again) | Bat pedestal, Yes: `Bee found their Legs: Dreamer (Utopian)`, no medal added. The Yes/No prompt starts on No. |
| LC-2 | **Pass** | The pile below (8,4) in the cave (map 39) after the Squidguts fight: Ikki's lines play, no "You got" box, `Bee sent Money Drain Trap to Roku (Odoro Marsh - Broken Parts Room Salvage)`, flag 384 set, the pile is gone. The other piles there are decoration ("The stolen Medaparts"). The two broken-part pickups before it (maps 36 and 38) are not checks and still give "Broken Parts" as in the original. |
| LC-3 | **Pass** | Real fights (Koji, then Squidguts): `Bee found their Medal: Rabbit`. No Spider medal. The scripted part reward (Switching and Burly) is gone: replaying the scene from a savestate, exactly one Dashbutton part arrived each time, and a different one each time (the head, then the legs), at the end of the battle. That is the normal "winner takes a part" loot. Free control afterwards; the story went on into the cave. |
| DG-3 | **Pass** (again) | Battle Rifle chest in Odoro Marsh: `/send Bee "Money Pouch (Small)"` with the text open, nothing for 600 frames, then +$10 once right after the box closed. |
| LC-11 | **Pass** (partial) | Own items arrive as `Found …` (Dreamer legs, Rabbit medal); the Money Drain Trap for Roku did nothing in Bee's game. |
| Chapter progress | End of chapter 2's checks | Mt. Odori → Kannie → Odoro Marsh → Squidguts → the broken-parts cave. Bee's three chapter-2 checks were sent once each; nothing else was sent. |

### The third run's stopping point

The river scene did start this time. After the Troop fight, Ikki talked to the three people in the house (the aide and the
sleeping Captain as well as the Select Corps member). He then crossed the north bridge, read the water-taxi sign from
(7,2), and stepped right to (8,2), where the Rubberobo fight started. Which of these steps the game requires was not
isolated. The EJ guide's "lone guard" (south of the house, (6,13)) only ever says the area is closed and is not needed.

### Observations

- The map number read 52 ("Haunted House - Dark Room 2") for a few frames while the cave's penlight scene loaded, then
  39. Nothing in the client keys on that moment, but anything that reads the map during a fade can see a stray value.
- Kannie offers a big box (female Tinpet, Brass parts, $1) or a small one (male Tinpet). The big one was taken here, so
  a female Tinpet is available from chapter 2 on.
- The water taxi asks "Odoro Marsh?" and then "downstream?"; answering No to the first sends you downstream.

### Still open

DG-8, DG-11, LC-4 to LC-10, TR-2, TR-4, TR-6, GL-1/GL-2/GL-5, NG-1, CN-3. All but CN-3 need chapter 3 or later
(Medabot Island is next). Savestates `lc2_done` (cave) and `after_squidguts` are kept in the session's scratchpad only.

---

## Third run: story play with a walkthrough (`b518f89`)

Walkthrough used: Kenshin Xtreme's Medabots RPG FAQ (GBA rev 3.50), a Portuguese translation hosted as the README of
[a Wokwi project](https://wokwi.com/projects/375774638861240321). Its section 9 runs from the first scene to the credits.

Build: `b518f89` built locally. `tools/dev.sh` now works under Windows Git Bash: lint clean, world tests (298 collected)
and 51 tool tests pass. Generation warns that part genders are not in the data yet (expected until `analyze_rom.py`
fills `bot_genders`). Frozen Archipelago 0.6.8, BizHawk 2.9.1, fresh Seed A, Metabee USA, continued from the state
where Ikki has just bought the Tinpet. Fights were won with a cheat, by agreement (enemy armor 0, enemy leg stats 0,
own armor full, own accuracy, power and speed maxed); random encounters were switched off while walking, except for
the encounter tests.

| ID | Result | Notes |
|---|---|---|
| LC-1 | **Pass, now in natural play** | The story itself set the six pedestals to "offer" (chapter 2, after Nae), the shortcut of the second run was not needed. Check sent once; the item (a Money Drain) applied: $60.20 → $45.15. |
| DG-3 | **Pass** | Treasure-island chest on Mt. Odori: text held open, script engine 1, nothing delivered; arrived once afterwards. |
| DG-7 | **Pass** | Real random Robattle (schoolyard, script engine idle, main mode 0): nothing delivered; +$10 and a medal arrived once afterwards. |
| TR-3 | **Pass** | Ambush in the schoolyard: counter 32, Robattle on the next step, counter back to normal after it. |
| TR-5 | **Pass (new behavior)** | Received in town: counter stays 0, encounter flag `0x03006409` 0. On entering the schoolyard (flag 1) it armed and fired once. |
| DG-2 | **New gap, low severity** | Simple "inspect" text boxes ("It's a closed tool box.") leave the script engine at 0 in main mode 1, so the client treats them as free walking: a pouch landed (+$10, message) with the box open. No harm seen. NPC dialogue and chests do set the engine and are held back. |
| Chapter progress | Reached chapter 2 | Tinpet → Dad and the first medal → Erika → school trio → Koji → factory → second Tinpet → medal room → Mt. Odori (maps 33-35) → Select Corps at the Troop house. One location check and no goal were sent the whole way (1 `sent` line, 0 `completed` lines on the server). |

### Where it stopped

Mt. Odori, left side (map 34), at the step the guide words as "cross the bridge and read the sign in front of it". The
sign there is plain text ("Odoro Marsh Water Taxi / $1 a ride") and starts no scene. The ROM's scripts show the river
scene hanging on a separate value chain (objects 393, 397, 399; event 399 is still 0), so which object starts it was
not found. Further guessing would have been brute force. Savestate `stop_water_taxi` is kept for picking this up.

### Not retested on this build

SV-8/SV-9/CN-8 were not run again on `b518f89`; that commit does not touch check detection or reconnect handling.

### Unverified risk from reading the values

The client's `in_battle` is main mode 0 with sub-scene 3, 5, 6, 7, 8 or 9. The Medawatch Medabots screen read sub-scene
3 and the Medaparts screen 5, so those menus count as battles. Leaving them could look like "a battle ended" and use up
a harsh Ambush's remaining battle. Not tested.

### Still open

DG-8, DG-11, LC-2 to LC-11, TR-2, TR-4, TR-6, GL-1/GL-2/GL-5, NG-1, CN-3. All but CN-3 need more of the story.

---

## Second run: retest of the fix (`147cb95`, tag `v0.1.0-rc2`)

Built locally from `147cb95` (the commit the `v0.1.0-rc2` pre-release points at; the release asset itself was not
downloaded). ruff clean, 283 world tests and 47 tool tests pass. Seed A regenerated and all four ROMs patched again.
Same frozen Archipelago 0.6.8 and BizHawk 2.9.1, same harness.

**Both defects are fixed.** No case regressed. With a real check now reachable, LC-1, the battle delivery cases and the
check halves of SV-6 and NG-3 pass as well.

| ID | Result | Notes |
|---|---|---|
| SV-8, no save | **Pass, all four versions** | Client connected at the title; 15 s on the `0xFF` New Game menu (about 6 minutes on Metabee Europe), New Game, intro, walking: no check and no goal sent on any version. |
| SV-8, with a save | Pass (Metabee USA) | With a save present, the New Game prompt keeps the save's RAM (no `0xFF`); Yes, intro, walking: nothing sent. Not repeated on the other three versions (my in-game-save helper failed on a first-ever save); the no-save case is the one that fills RAM with `0xFF`. |
| SV-9 | Pass (partial) | Continue, then soft reset and New Game over the save: nothing sent. The save held no check yet, so "checks already made are not sent twice" was covered by LC-1's save/reload instead. |
| CN-8 | **Pass** | Connected to another seed's server (stopped with the "different multiworld" message), then `/connect` to the right one without restarting anything: log says "Connected to a server again; checking the ROM against it afresh.", the item arrives, and (via LC-1) checks are sent. |
| LC-1 | **Pass** | See "How LC-1 and the battles were reached" below. Bat: "Should I take this Medal?" Yes → "Okay, that's the one!", the pedestal shows empty, **no medal received**, no "You got…" text. Flag 230 set, the check was sent **once**, and Bee's own item arrived: `Found Head: Sacrifice Head (Aquacrown)`. Second choice (Chameleon) from the same savestate: flag set, no medal, not sent again. In-game save, soft reset, Continue: flag still set, nothing re-sent. The room belongs to the Riverview region (chapter 0), as `regions.json` has it. |
| DG-6 | **Pass** | A trainer Robattle (script 63, battle `0x9B`): 15 s at "Get ready to Robattle" and the whole fight (several minutes): nothing written. |
| DG-13 | **Pass** | Ten mixed items sent during that Robattle: after the win all ten arrive once, in order (4 per tick); money $40.20 → $275.15 is exactly small, medium, drain −25%, large in that order. |
| IT-1 | **Pass for same-gender parts** | Received ANTENNA (Rokusho) is offered in the build screen, fitted to Metabee and usable in a Robattle ("ANTENNA — Support / Scout, 5/5"). See the gender finding below. |
| IT-3 | **Pass** | The client-written KABUTO record is fitted in the build screen, shown as "KABUTO" in battle, gains "SKILL UP!! SHOOT 11" and reaches level 1 from battle experience. |
| SV-6 | **Pass** | Medal taken with no client running; on start the client sent the check once and the item arrived once. |
| NG-3 | **Pass** | Server stopped with `/exit`, medal taken during the outage, server restarted from its `.apsave`: the client rejoined on its own, sent the check once, item arrived once. |
| DG-8 | Not run | The only shop reached (Riverview City Market, map 30) answers "Sorry. We're still preparing." at this point of the story. |

### New finding: opposite-gender parts cannot be fitted (design, P1 decision)

Ikki's Tinpet is male. The received *Sacrifice Head (Aquacrown)* is a female part (♀ in the Medaparts list) and is
never offered in the build screen, while the male *Antenna (Rokusho)* is. So part items of the other gender are useless
until the player owns a female Tinpet. The item pool and Battle Logic currently treat every part alike. Decide whether
to weight the pool toward the player's Tinpet gender, count only usable parts in Battle Logic, or document it on the
game page.

### Other observations in this run

* The TV show cutscene in Ikki's room runs in main mode 3 (the mode the notes list for the title screen). Delivery and
  detection are gated on mode 1, so nothing happens there, which is correct.
* Archipelago's core client re-sends every check it remembers when it connects again (same process), even to a fresh
  server copy. Correct for one seed, but test the "check made offline" cases with a fresh client process.
* Mom's $50 (script 145) and Henry's $49.80 Tinpet sale (script 269) behave normally on the patched ROM.

### How LC-1 and the battles were reached

Played naturally: intro, lab, Dr. Aki (name entry), Nae, her medal room, Ikki's house, the TV scene, Mom's errand, the
Riverview City Market, Henry's Metabee parts and Tinpet. Shortcuts, each agreed beforehand:

* **Walk home skipped.** The calibration script runner moved Ikki to his front door at (23,24) on the town map; he
  walked in himself. (His house is the red-roofed one at the east end of the southern street.)
* **Story gate for the medal pick.** At this point the pedestals only describe their medals (event value 0). The game's
  own scripts 216, 231, 232 and 234 set events 236-241 to value 1 later in the story; I wrote that value (three bytes)
  and then picked the medal normally, so the real pedestal script ran in its own room.
* **Robattles** were started by script number (63 and 79, ordinary trainer battles), Kabuto came from `/send`, and the
  B menu flag was set by hand. To end the fight, the enemy's armor was held at 0-1 and Metabee's refilled.
* The story itself is stuck at Mom's Spice-A-Roni errand (cashier "still preparing", lab closed with Ikki's
  "Spice-A-Roni is not the kind of thing that you ask neighbors for…"); the way forward was not found.

### Still open after the second run

DG-3, DG-7, DG-8, DG-11, LC-2 to LC-11, TR-2 to TR-6, GL-1/GL-2/GL-5 (no longer blocked by D1), NG-1, CN-3, the
SV-8 with-save variant on three versions, and a seed generated with `include_version_exclusives`. All need further
story progress (an encounter area, a chest, a working shop, the ending) or a real certificate.

---

## First run

Run on 2026-11-03 against `claude/gallant-mayer-8bc6s9` at `606097d` (world version 0.1.0), with the frozen
Archipelago 0.6.8 install (Generate, Server, BizHawk Client in `--nogui` mode) and BizHawk 2.9.1 (mGBA core).
The game was driven by a Lua harness that loads Archipelago's own `connector_bizhawk_generic.lua` and adds a
command channel (button presses, tile walking, screenshots, RAM reads, savestates). The second player was the server
console. Plan: [PLAYTEST.md](PLAYTEST.md).

**Verdict: not ready for 1.0.0.** There is one P0 defect, the goal and every check fire when a new game is started,
and one P1 defect. Most delivery, item, save and trap cases pass. Everything that needs a Medabot, a Robattle, a
chest or the ending is still open: the story was played naturally only up to Nae's medal room in chapter 0.

## Defects

### D1 (P0): New Game sends every check and completes the goal

When New Game is chosen on the title menu, the game fills all of IWRAM with `0xFF`: `game_flags`, parts, medals,
money and the state bytes. It does this while the Continue / New Game menu is shown when no save exists yet, and while
the "previously saved data will be erased" prompt is shown when one does. A connected client reads that snapshot,
sees every event flag as set and

* sends **all** of the slot's locations (`_report_locations`), and
* sends **CLIENT_GOAL** (`_report_goal`, event 147 reads as set).

Both run on every tick regardless of game state (`worlds/medabots_rpg/client.py:162`,
`worlds/medabots_rpg/client.py:163`). Only delivery is guarded.

Reproduced three times, on Metabee USA, Rokusho USA and Seed A:
1. Load the patched ROM, connect the client, sit at the title.
2. Press Start, then choose New Game (with a save present the confirmation prompt appears; without one the menu itself
   is already `0xFF`).
3. Server log: `Bee sent … (Odoro Marsh - Squidguts Battle Reward)`, … all 11 locations …, then
   `Bee (Team #1) has completed their goal.`

The `0xFF` fill was also seen on Metabee Europe and Rokusho Europe; there, the client was kept offline on purpose.
Continue does **not** do this: the save is preloaded into RAM with valid flags while the menu is shown.

This is the normal first-session flow (load ROM, connect, start a new game), so nearly every player hits it.
Suggested fix: only detect locations and the story goal while the main mode is the field (`0x0300178C == 1`, the
second condition of `safe_to_deliver`). Flags set in battles or menus are then reported a moment later. As a second
guard, ignore a snapshot whose `game_flags` are all `0xFF`. Add a test with an all-`0xFF` snapshot.

### D2 (P1): After connecting to the wrong server, the client stays stopped on the right one

Connecting the Seed A ROM to the Seed B server correctly stops the client with "This ROM was patched for a different
multiworld…". Connecting to the correct server afterwards succeeds (`Bee … has joined`), but nothing is delivered or
detected, and nothing in the log says so. `self.blocked` is only cleared in `_reset()`, which runs when a ROM is
validated again (`worlds/medabots_rpg/client.py:146`, `worlds/medabots_rpg/client.py:158`).
Restarting the client recovered it at once. The setup guide's advice for this message ("Connect to the right server")
therefore does not work. Fix: clear `blocked` on each new `RoomInfo`/`Connected` that matches the ROM's seed, or when
the server connection drops.

### Documentation that does not match observed behavior

* Game page, "what happens when i receive an item?": *"Items are never lost: loading an older save simply gives you
  everything again."* Money pouches received since the save are lost, by design (SV-2, SV-3).
* Game page, traps: *"a trap that cannot be applied yet waits instead of being lost."* An Ambush received on a map
  without encounters arms the counter at once (32), and the game resets the counter to 0 on the next map load, so the
  trap is lost (TR-5).
* Setup guide troubleshooting row for "different multiworld": see D2.

## Results

Pass = behaved as the plan expects. Partial = the testable part passed and the rest is noted. Not run = not reachable
in this run.

### 1. Before anything is run

| ID | Result | Notes |
|---|---|---|
| PF-1 | Pass | ruff clean; 272 world tests (245 subtests) and 47 tool tests pass. Run directly, see "Environment notes". |
| PF-2 | Pass | Built apworld installed in the frozen 0.6.8 `custom_worlds`; loads (no errors in Generate/Server/Client). WebHost from source with the built apworld: options page shows the six groups (Goal & Victory, Locations, Item Pool, Traps, Quality of Life, Advanced), game page and setup guide render. |
| PF-3 | Pass | Default template generates 9 locations, no Rusty Armor/Medal Nap in the spoiler. |

### 2. Generating and patching

| ID | Result | Notes |
|---|---|---|
| GP-1 | Pass | Seed A: two `.apmedabots`, 11 locations each, no unverified warnings. Seed A holds an Ambush (for Roku) and a Money Drain (for Bee). Seed C (40% harsh) holds no trap, as the plan predicts. |
| GP-2 | Pass | Patched through the frozen BizHawk Client: Metabee USA, Rokusho Europe, Metabee Europe, Rokusho USA (plus Seeds B and C on Metabee USA). |
| GP-3 | Pass | Byte diff of all six: only the identity block (46-52 bytes) and blanked reward instructions changed; no unexpected byte; every reward byte now `00`. |
| GP-4 | Pass | Already patched ROM and one changed identity byte: "The ROM already has data where the patch wants to write…"; header `MEDACORE`: "This is a Japanese Medarot ROM…". No ROM produced. The Japanese case was simulated by editing the header (no Japanese dump available). |
| GP-5 | Partial | Metabee USA new game played ~10 minutes of game time without a client (intro, lab, Dr. Aki, Nae). No crash, text intact. Music not checked. The other three ROMs were booted and played through the intro (with client, see CV). |

### 3. Connecting

| ID | Result | Notes |
|---|---|---|
| CN-1 | Pass | `/connect localhost:38281` joins; slot name read from the ROM. |
| CN-2 | Pass | `ws://localhost:38281`, `--connect localhost:38281`, `archipelago://Roku:pw@localhost:38281` all join. `archipelago://Bee@…` *without* a password fails in core (`InvalidURI: username provided without password`); not a world issue. |
| CN-3 | Not run | Needs a host name with a publicly trusted certificate. |
| CN-4 | Pass | Self-signed certificate: "Failed to connect to the multiworld server" (`CERTIFICATE_VERIFY_FAILED`). |
| CN-5 | Pass | "Running handler for Medabots RPG", correct slot, no unverified warning (all four versions). |
| CN-6 | Pass | Unpatched Metabee USA: the unpatched message once in 40 s, then core's "No handler was found…", nothing written. |
| CN-7 | Pass, but see D2 | Stops with the "different multiworld" message, server refuses the slot, nothing delivered. |

### 4. Delivery in every state

| ID | Result | Notes |
|---|---|---|
| DG-1 | Pass | +$10 within ~1 s, one message. |
| DG-2 | Pass | 12 s in an NPC dialogue: nothing; arrives once when it closes. |
| DG-3 | Not run | No chest reached. |
| DG-4 | Pass | B menu, Medawatch and Medaparts screens: waits, then arrives once. The B menu was unlocked by writing `0x03006413 = 1` (the story's opcode `0x5D` sets it later). |
| DG-5 | Pass | Nae's cutscene: waits, arrives once afterwards. |
| DG-6 | Not run | No Medabot yet. |
| DG-7 | Not run | No Medabot yet. |
| DG-8 | Not run | No shop reached. |
| DG-9 | Pass | Probe sent at the title: money stays 0, no message; also nothing at the Continue menu; arrives once after Continue. (Starting a *new* game here triggers D1.) |
| DG-10 | Pass | 12 pouches during six round trips through a door: exactly +$120, 12 messages, no glitch. |
| DG-11 | Not run | No mini-game reached. |
| DG-12 | Pass | Name entry screen and the save prompt: waits, arrives once afterwards. |
| DG-13 | Partial | 10 mixed items (4 parts, 2 medals, 3 pouches, a Money Drain) sent while in the B menu, not a Robattle: all 10 arrive afterwards, once, in order (4 per tick); money $50 → $282.50 proves the drain ran between the medium and the large pouch. |
| DG-14 | Pass | `/send_multiple 20`: +$200 exactly, 20 messages, no crash. |
| DG-15 | Pass | At $990, a large pouch clamps at $999.99 (menu shows $999.99); the part after it arrives. |
| DG-16 | Pass | 20 s paused: the client drops the BizHawk link ("Connection timed out", core), reconnects after resume, both items arrive once. |

### 5. What the items do

| ID | Result | Notes |
|---|---|---|
| IT-1 | Partial | Metabee's four parts and Rokusho's four parts own ×1 in the right slot and show with the right names in the Medaparts screen (MISSILE, REVOLVER, SUBMACHINGUN, OCHITSUKA; ANTENNA, SWORD, PIPO HAMMER, TATACKER). Equipping and battle use not tested (no Medabot). |
| IT-2 | Pass | Same part again: still ×1. |
| IT-3 | Partial | Medals appear in the medal case under their own name (KABUTO Lv 0, Shoot/Strike, Next Lv 100), survive in-game save and reload. Putting one into a Medabot not tested. All received medals came in at level 0, because no medal in the case had a higher level. |
| IT-4 | Pass | Same medal again: no second copy; Kuwagata, Bat, Knight each get their own slot. |
| IT-5 | Pass | +$10, +$50, +$200; menu shows dollars and cents. |
| IT-6 | Pass | Seed A: `Found …` for own items, `Received … from Archipelago` for console items. Seed B (progression only): real seed items via `/send_location` announce the medal and part, not the pouch. Seed C: nothing announced. Note: `/send` items carry flags 0, so they never count as progression; use `/send_location` to test this mode. |
| IT-7 | Partial | The Rokusho-only Kuwagata medal sent to Metabee USA is owned and named. No seed generated with the option. |

### 6. Saves and persistence

| ID | Result | Notes |
|---|---|---|
| SV-1 | Pass | Parts, medals, money saved in-game; BizHawk closed and reopened; Continue: everything there, money not added again, no repeated messages; client reconnected to BizHawk by itself. |
| SV-2 | Pass | Older save loaded: all 4 parts and 4 medals back silently within ~4 s; money since the save (pouches and drains) not re-applied, as designed. |
| SV-3 | Pass | Same with a savestate: parts and medal back silently within ~6 s; pouch not re-added. |
| SV-4 | Pass | Client killed and restarted: nothing delivered twice. |
| SV-5 | Pass | Server stopped with `/exit` and restarted from its `.apsave` ("63 received items"): client reconnected by itself, nothing duplicated. |
| SV-6 | Partial | Items sent while the client was closed arrived once on start. The offline check half needs a location. |
| SV-7 | Pass | Soft reset mid-session: client keeps running and delivers after Continue. |

### 7. Locations

| ID | Result | Notes |
|---|---|---|
| LC-1 | Not run (reached) | Reached Nae's medal room (map 27) in natural play in chapter 0. The pedestals only describe their medal at this point ("It's a BAT Medal… compatible with Medaparts that target Air Type Medabots"); taking one needs later story beats. A savestate right before the room exists. |
| LC-2 to LC-11 | Not run | Need story progress. |

### 8. Traps

| ID | Result | Notes |
|---|---|---|
| TR-1 | Pass | Normal: $290 → $217.50, $100 → $75, $0 stays $0. Rokusho Europe: $260 → $195. |
| TR-2 | Not run | Harsh drain not tried (Seed C client was used for the goal only). |
| TR-3, TR-4 | Not run | Need an encounter area and a Medabot. |
| TR-5 | Observed | Ambush indoors: counter set to 32 and stays while walking on that map; the next map load resets it to 0. Ambush received off encounter maps is silently lost; an ambush an hour later cannot happen. Decision needed: hold the trap until the player is on an encounter map (script state + `0xC29`), or document it. |
| TR-6 | Not run | |
| TR-7 | Pass | Rusty Armor and Medal Nap: message only, no effect; the pouch after them arrives. |
| TR-8 | Partial | Money Drain sent while in the B menu waits and applies once (inside DG-13). Battle and cutscene states not tried for traps. |

### 9. Goals

| ID | Result | Notes |
|---|---|---|
| GL-1, GL-2, GL-5 | Not run | **Blocked by D1**: the goal already completes when the new game is started. |
| GL-3 | Pass | Seed B, inside the B menu: Ninja twice does not complete; Bear (second different medal) does. |
| GL-4 | Pass | Seed C: a duplicate part does not count; the third different part completes. |

### 10. Other versions

| ID | Result | Notes |
|---|---|---|
| CV-1 | Partial | Rokusho Europe: CN-5, DG-1, DG-4, IT-1, IT-3, IT-5, TR-1 pass. DG-7, TR-3 and locations not reachable. |
| CV-2 | Pass (no location) | Metabee Europe and Rokusho USA: patch, boot, connect, a part, a medal and a pouch each arrive correctly; a new game on the same slot re-asserts all earlier parts and medals. |

### 11. Robustness

| ID | Result | Notes |
|---|---|---|
| NG-1 | Not run | No hour-long connected play. The Seed A server ran about an hour with frequent console sends, several BizHawk restarts, soft resets, savestate loads and a pause, without a crash or a corrupted save. |
| NG-2 | Pass | EmuHawk killed and restarted: client reconnected; after Continue everything was re-asserted silently, money not re-added. |
| NG-3 | Partial | Server down for ~1 min: client retries ("reconnecting in 20 seconds") and rejoins by itself. The check half needs a location. |
| NG-4 | Pass | Only `shuffle_npc_gifts`: "the selected options leave no locations to randomize. Turn at least one location category on." |
| NG-5 | Pass | At 400% speed: 5 pouches and a medal arrive once each. |

Extra: the medals named "?" and "!" arrive and show as "?" and "!" in the medal list (the client writes an empty name
for them, the game displays them fine).

## Environment notes (not world defects)

* The local `host.yaml` has `generator: players: 2`, so generating from one YAML crashed with a `KeyError` on
  `weights.yaml` and then waited for Enter. Passing `--multi 1` works.
* `host.yaml`'s `emuhawk_path` pointed to a BizHawk folder that no longer exists.
* `tools/dev.sh` checks for `.venv/bin/python`, but a Windows-native venv has `.venv/Scripts/python.exe`, so on
  Windows it would try to create the venv again (read from the script, not run). PF-1 was run with the same commands
  by hand.
* With `GENERATORS: 0` the scratch WebHost logged an autolauncher error; pages were unaffected.

## How the setup was changed and restored

* `medabots_rpg.apworld` was copied into `C:\ProgramData\Archipelago\custom_worlds` for the run and removed afterwards.
* `host.yaml` (rom path added, `rom_start` off), BizHawk `config.ini`, and the original Metabee USA SaveRAM were backed
  up before the run and restored from those backups afterwards. BizHawk's own `Medabots - Metabee (USA).SaveRAM.bak`
  was rotated by one test run; both copies were blank before and after.
* Test SaveRAMs, savestates, patched ROMs, seeds and logs were kept outside the repository.

## Still to do for Step 5

1. Fix D1 and D2, then rerun DG-9, CN-7, a connected new game on two versions, and the P0 delivery cases.
2. A human playthrough on Metabee USA (Seed A) for LC-1 to LC-11, GL-1/GL-2, DG-3/6/7/8/11, TR-2 to TR-6, NG-1 and
   the location halves of SV-6 and NG-3; CV-1's locations, DG-7 and TR-3 on Rokusho Europe.
3. CN-3 with a real certificate.
4. Decide TR-5 and update the game page lines listed above.
