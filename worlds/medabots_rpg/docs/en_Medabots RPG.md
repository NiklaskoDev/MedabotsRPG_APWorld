# Medabots RPG

> **Pre-release.** The world has been checked in the real game and has passed a first multiworld play-test, but it has
> not yet been played by several people on their own machines (see [Status](#status)).

## Where is the options page?

You can read through all the options and generate a YAML [here](../player-options).

## What does randomization do to this game?

*Medabots: Metabee Version* and *Rokusho Version* are turn-based RPGs about a boy, his Medabot and the Robattles that
take them from Riverview to Medabot Island and Medaropolis. This randomizer shuffles the **rewards** of the game:
medals, medaparts and money are removed from their usual places and become checks that can hold items for any player in
the multiworld. The story, its order and its cutscenes are left exactly as they are.

## What are the goals?

* **Story Complete** (default): finish the story. The goal is sent once the ending and its staff roll have played and
  you are back home.
* **Collect Medals** or **Collect Medaparts**: receive a chosen number of different medals or medaparts.

## What items and locations get randomized?

**Items** that can be received:

* **Medaparts**: any of the 480 heads, arms and legs, for example `Head: Psycho Missile (Noctobat)`. A part only fits
  a Tinpet of its own gender. Ikki's first Tinpet is male, so a female part (marked ♀ in the Medaparts list) is not
  offered in the build screen until he has a female Tinpet.
* **Medals**: any of the medals, for example `Medal: Kabuto`.
* **Money pouches**: $10, $50 or $200. These are the filler of the game.
* **Traps**, if you enable them (see below).

**Locations** (each category can be switched on or off in the options): medal pickups, chests and ground pickups,
gifts from characters, boss Robattles, mini-game prizes, shop purchases and trainer Robattles. Shop purchases cannot
be checks yet (the game does not record them), so that option currently adds nothing. Trainer Robattles are checks for
eight fights: a classmate in Riverview Public School, three trainers on Mt. Odori's left side, one up from the old
woman's house (missable, reached only by water) and three in the Docks Warehouse (only after the ending). Only a win
counts; a loss is a game over, as in the game, and the usual spoils of a won Robattle stay as they are (a random medapart, and a Rubberobo Medal in the Docks Warehouse). Other
trainers are not checks. 17 spots only exist after the ending (the Ninja Park prize, the four Docks Warehouse pickups
and the three Robattles there, two chests at the Rubberobo base entrance, four in the Kodine Kingdom water maze, the
Ball Room medal and the two pickups of the Ninja House); with Story Complete they only hold filler. A spot that exists in only some chapters of the story (a
chest in the Fort Fiyun four chest room, the Broken Parts salvage, the arcade prize and others) can be missed for good,
so it only holds filler unless you turn on **Include Missable Locations**. Kannie's two boxes on Mt. Odori and
Nae's Medabot in the Research Center are checks too, and the Medabots they give (and the parts that come with them)
are replaced by your items. Nae offers a second Medabot in chapter 8; it gives nothing, because the gift is one check
in all. The Fiyun Stone and the Ball Room medal trade stay as they are, only the medal is replaced. To start the job,
examine the Rubberobo in front of the warehouse; the patch repairs a bug of the English releases that left him
standing there for good.

**Medals** you receive arrive in your medal case under their own name, at the level a newly found medal would have.

## What do the logic options do?

With **Battle Logic** on, later areas expect you to have collected some medaparts first, so you are never sent into a
fight with a bare Medabot and nothing to improve it with. Only parts that fit Ikki's first Tinpet (male parts) count:
*Relaxed* asks for a small share of those in the pool, *Standard* for a larger one. The requirement for an area is
always capped by the number of checks in the earlier areas, so it can never make a seed impossible. The spoiler log
lists the numbers.

## What are traps?

Traps are filler items with a short, harmless sting. They are always temporary and never take away parts or medals:

| Trap | Effect |
|---|---|
| Money Drain | You lose a share of your money (never below zero). |
| Rusty Armor | Your Medabot's armor is reduced for the next Robattle only. *Not available yet.* |
| Medal Nap | Your medal's special ability is disabled for the next Robattle. *Not available yet.* |
| Ambush | A random Robattle is triggered on your next step in an area with wild Robattles. Received anywhere else, it waits until you are in one. |

Traps only take effect while you are walking around freely, never in the middle of a menu, a cutscene or a battle you
did not choose, and a trap that cannot be applied yet waits instead of being lost. You choose how many there are,
which kinds, and how harsh they are.

## What happens when I receive an item?

Received medaparts and medals are added to your collection straight away, and a short message appears on screen in
BizHawk. If you are in a menu, a cutscene or a battle, the item waits until you are back in the overworld. Medaparts
and medals are never lost: loading an older save gives them all back. Money pouches and traps are applied only once,
so the money you received after the save you load is gone, and traps are not repeated.

## Which game versions are supported?

All four English releases: **Metabee Version** and **Rokusho Version**, each in the USA and Europe editions. Japanese
ROMs and *Medabots AX* are not supported. Parts and medals that only exist in the other version are left out of the
item pool unless you enable **Include Version-Exclusive Items**.

## Status

Item names and IDs come from documented game tables. The check locations, the memory addresses the client reads and
the end of the story have been confirmed in BizHawk on Metabee (USA), and the addresses also on Rokusho (Europe). There
are only 56 checks so far (46 with the default options; the eight trainer Robattles need their option). 17 of them
can be missed (they only hold filler unless you turn on **Include Missable Locations**), and 17 exist only after the
ending (they only hold filler when completing the story is the goal). A first multiworld play-test, with all four ROM versions, has passed. Progress is tracked in the
[project repository](https://github.com/NiklaskoDev/MedabotsRPG_APWorld).
