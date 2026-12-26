#!/usr/bin/env python3
"""Analyze a Medabots: Metabee / Rokusho ROM and report what the world's data needs to be verified.

Run it through the developer script so that the world and Archipelago are importable:

    tools/dev.sh run tools/analyze_rom.py path/to/rom.gba
    tools/dev.sh run tools/analyze_rom.py path/to/rom.gba --json report.json --opcode 0x3C
    tools/dev.sh run tools/analyze_rom.py path/to/rom.gba --locations --scripts 267,284

The tool never modifies the ROM and writes nothing but the optional JSON report. What it produces:

* which of the four supported versions the ROM is, and where the documented tables sit;
* every battle record (who fights, with which parts and medal);
* a walk through all event scripts: an opcode histogram, every "give medal" instruction with its script offset (these
  are the reward instructions that become checks), and on request every occurrence of any opcode with its context;
* every event script (by number) that gives an item, part, money, a medal or a Medabot, and the event flags it sets.
  Script n is also map object n and owns event flag n, so these are the candidates for locations;
* whether the memory map's identity-block region is still blank, plus the largest blank runs of the ROM as
  alternatives;
* where every map object stands and in which chapters it exists, and for chosen scripts (or every script a location
  row blanks) what they give, which flags they set, who else sets or clears their flag, and which tests come before the
  reward: ``--locations`` and ``--scripts 267,284``;
* the gender of every Medabot model, read from the part table, ready to paste into game_tables.json's
  ``bot_genders``. See docs/CALIBRATION.md for what to do with the results.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

from worlds.medabots_rpg.constants import PART_SLOTS
from worlds.medabots_rpg.data_loader import RomVersion, WorldData, get_world_data
from worlds.medabots_rpg.rom_info import RomError, identify_rom
from worlds.medabots_rpg.rom_scripts import (
    ScriptBank,
    ScriptError,
    find_signature,
    iter_instructions,
    iter_script,
    locate_script_bank,
    locate_script_region,
)

GIVE_MEDAL_OPCODE = 0x3C
ROM_BASE = 0x08000000
REWARD_OPCODES = {0x36: "item", 0x38: "part", 0x3A: "money", 0x3C: "medal", 0x3D: "medabot"}
"""Script opcodes that hand the player something; 'neutralize' entries in locations.json name these."""
SET_FLAG_OPCODE = 0x13
CLEAR_FLAG_OPCODE = 0x12
SET_VALUE_OPCODE = 0x17
"""Sets the 3-bit value next to an event flag (operands: flag u16 big endian, value u8)."""
SET_CHAPTER_OPCODE = 0x6B
TAKE_MONEY_OPCODE = 0x3B
TEST_OPCODES = {0x4B: "item", 0x2E: "part", 0x4C: "part"}
"""Opcodes that test what the player owns (item count jump, part owned jump, part jump of the field-tool spots). A
reward behind one of them is a trade or a tool check, not a free pickup."""
OBJECT_LISTS = 190
"""Number of maps that have a list of map objects (map n is list n)."""
OBJECT_SIZE = 8
OBJECT_END = 0xFF
OBJECT_STEP_BIT = 0x8000
OBJECT_SCRIPT_MASK = 0x0FFF
"""Bits 13 and 14 of the word are object flags (0x2000 and 0x4000 occur, 0x1000 never); the Nae medals 236-241 carry
0x2000, so they must not count as part of the script number."""
MAX_CHAPTER = 9
MONEY_SCALE = 10
"""Opcode 0x3A adds ten times its operand to the money."""
BLANK = 0x00  # the four ROMs pad their unused space with 0x00
CONTEXT_BYTES = 6
GENDER_BYTE = 3
"""Byte of a 16-byte part record that holds its gender (record_layouts.part in game_tables.json)."""
GENDER_REFERENCES = {"Metabee": "male", "Rokusho": "male", "Aquacrown": "female"}
"""Seen in the play-test: Ikki's male Tinpet takes Metabee's and Rokusho's parts but never offers Aquacrown's.
Metabee's value is taken to mean male; the other two only cross-check the result."""


def hex_offset(value: int) -> str:
    return f"0x{value:X}"


def _name(names: tuple[str, ...], index: int, none: str = "(none)") -> str:
    return names[index] if 0 <= index < len(names) else none


def locate_tables(rom: bytes, data: WorldData) -> dict[str, Any]:
    """File offsets of every table that is found by a byte signature."""
    found: dict[str, Any] = {}
    for name, signature in data.rom.signatures.items():
        offset = find_signature(rom, signature)
        found[name] = None if offset is None else hex_offset(offset)
    return found


def decode_battles(rom: bytes, data: WorldData, offset: int) -> list[dict[str, Any]]:
    """Decode the battle table: character, number of bots, and each bot's parts, medal and medal level.

    ``offset`` is a table of 32-bit ROM pointers, one per battle, to the 40-byte records (this is how the battle code
    at 0x08011E84 in Metabee USA reads it).
    """
    layout = data.tables.record_layouts["battle"]
    size, count = layout["size"], layout["count"]
    tables, battles = data.tables, []
    for index in range(count):
        pointer = int.from_bytes(rom[offset + index * 4: offset + index * 4 + 4], "little") - ROM_BASE
        record = rom[pointer: pointer + size] if 0 <= pointer < len(rom) else b""
        if len(record) < size:
            break
        bots = []
        for bot_index in range(min(record[2], 3)):
            raw = record[4 + bot_index * 12: 4 + (bot_index + 1) * 12]
            head, right, left, legs, medal, level = raw[:6]
            bots.append({
                "head": _name(tuple(row[0] for row in tables.parts), head),
                "right_arm": _name(tuple(row[1] for row in tables.parts), right),
                "left_arm": _name(tuple(row[2] for row in tables.parts), left),
                "legs": _name(tuple(row[3] for row in tables.parts), legs),
                "medal": _name(tables.medals, medal),
                "medal_level": level,
            })
        battles.append({"index": index, "character": _name(tables.characters, record[0], "?"), "bots": bots})
    return battles


def analyze_scripts(rom: bytes, data: WorldData, watch_opcodes: tuple[int, ...] = ()) -> dict[str, Any]:
    """Walk the whole script region and collect what is interesting for locating rewards."""
    region = locate_script_region(rom, data.rom)
    histogram: Counter[int] = Counter()
    give_medal: list[dict[str, Any]] = []
    watched: dict[int, list[dict[str, Any]]] = {opcode: [] for opcode in watch_opcodes}
    stopped = None
    count = 0
    try:
        for instruction in iter_instructions(rom, region, data.tables):
            count += 1
            histogram[instruction.opcode] += 1
            absolute = region.start + instruction.offset
            if instruction.opcode == GIVE_MEDAL_OPCODE and instruction.operands:
                give_medal.append({
                    "script_offset": hex_offset(instruction.offset),
                    "medal_id": instruction.operands[0],
                    "medal": _name(data.tables.medals, instruction.operands[0], "?"),
                    "raw": instruction.raw.hex(),
                })
            if instruction.opcode in watched:
                before = rom[max(region.start, absolute - CONTEXT_BYTES):absolute]
                after = rom[absolute + instruction.length: absolute + instruction.length + CONTEXT_BYTES]
                watched[instruction.opcode].append({
                    "script_offset": hex_offset(instruction.offset),
                    "raw": instruction.raw.hex(),
                    "before": before.hex(),
                    "after": after.hex(),
                })
    except ScriptError as exc:
        stopped = str(exc)
    return {
        "region_start": hex_offset(region.start),
        "region_length": hex_offset(region.length),
        "instruction_count": count,
        "stopped_early": stopped,
        "opcode_histogram": {f"0x{op:02X}": n for op, n in sorted(histogram.items())},
        "give_medal": give_medal,
        "watched": {f"0x{op:02X}": hits for op, hits in watched.items()},
    }


def describe_reward(opcode: int, operands: bytes, data: WorldData) -> str:
    tables = data.tables
    kind = REWARD_OPCODES[opcode]
    if kind == "part" and len(operands) >= 2:
        model, slot = operands[0], operands[1]
        part = _name(tuple(row[slot] for row in tables.parts), model, "?") if slot < 4 else "?"
        return f"part {part} ({_name(tables.bots, model, '?')})"
    if kind == "medal":
        return f"medal {_name(tables.medals, operands[0], '?')}"
    if kind == "money":
        return f"money {int.from_bytes(operands[:2], 'big') * MONEY_SCALE}"
    if kind == "item":
        return f"item 0x{operands[0]:02X} x{max(operands[1], 1)}"
    return "medabot"


def reward_scripts(rom: bytes, data: WorldData) -> dict[str, Any]:
    """Every event script that gives something, with the flags it sets (by script number)."""
    try:
        bank = locate_script_bank(rom, data.rom)
    except ScriptError as exc:
        return {"error": str(exc), "scripts": []}
    found, unparsed = [], []
    for number in range(len(bank.starts)):
        rewards, flags = [], []
        try:
            for _, instruction in iter_script(rom, bank, number, data.tables):
                if instruction.opcode in REWARD_OPCODES:
                    rewards.append(describe_reward(instruction.opcode, instruction.operands, data))
                elif instruction.opcode == SET_FLAG_OPCODE:
                    flags.append(int.from_bytes(instruction.operands[:2], "big"))
        except ScriptError:
            unparsed.append(number)
            continue
        if rewards:
            found.append({"script": number, "rewards": rewards, "sets_flags": flags, "sets_own_flag": number in flags})
    return {"bank": hex_offset(bank.base), "count": len(bank.starts), "unparsed": unparsed, "scripts": found}


def map_objects(rom: bytes, data: WorldData, version: RomVersion) -> dict[int, list[dict[str, Any]]]:
    """Every map object by script number: the map, the position, whether a step fires it and the chapters it exists in.

    The table at ``object_table_offset`` holds one pointer per map to that map's list of 8-byte records (x, y, a 16-bit
    word with the step bit on top, two object flags and the 12-bit script number below, graphics, chapter mask). A list
    ends with a record that starts with 0xFF. A script is also the id of the object that starts it.
    """
    found: dict[int, list[dict[str, Any]]] = {}
    base = version.object_table_offset
    for map_index in range(OBJECT_LISTS):
        pointer = int.from_bytes(rom[base + 4 * map_index: base + 4 * map_index + 4], "little") - ROM_BASE
        if not 0 <= pointer < len(rom):
            raise RomError(f"The object list of map {map_index} is not where it was expected: the object table "
                           f"offset of {version.id} looks wrong.")
        position = pointer
        while True:
            if position >= len(rom):
                raise RomError(f"The object list of map {map_index} runs past the end of the file.")
            if rom[position] == OBJECT_END:
                break
            record = rom[position: position + OBJECT_SIZE]
            if len(record) < OBJECT_SIZE:
                raise RomError(f"The object list of map {map_index} runs past the end of the file.")
            word, mask = int.from_bytes(record[2:4], "little"), int.from_bytes(record[6:8], "little")
            found.setdefault(word & OBJECT_SCRIPT_MASK, []).append({
                "map": map_index,
                "map_name": _name(data.tables.maps, map_index, "?"),
                "x": record[0],
                "y": record[1],
                "step": bool(word & OBJECT_STEP_BIT),
                "chapters": [chapter for chapter in range(16) if mask >> chapter & 1],
            })
            position += OBJECT_SIZE
    return found


def _script_facts(rom: bytes, bank: ScriptBank, number: int, data: WorldData) -> dict[str, Any]:
    """What one script gives, sets, clears and tests (all flag sets are event numbers)."""
    facts: dict[str, Any] = {"parses": True, "rewards": [], "conditions": [], "sets": set(), "values": {},
                             "clears": set(), "sets_chapter": False, "takes_money": False}
    try:
        for _, instruction in iter_script(rom, bank, number, data.tables):
            opcode, operands = instruction.opcode, instruction.operands
            if opcode in REWARD_OPCODES:
                facts["rewards"].append({"opcode": f"0x{opcode:02X}", "operands": operands.hex(),
                                         "description": describe_reward(opcode, operands, data)})
            elif opcode in TEST_OPCODES and not facts["rewards"]:
                facts["conditions"].append({"kind": TEST_OPCODES[opcode], "opcode": f"0x{opcode:02X}",
                                            "raw": instruction.raw.hex()})
            elif opcode == SET_FLAG_OPCODE:
                facts["sets"].add(int.from_bytes(operands[:2], "big"))
            elif opcode == SET_VALUE_OPCODE:
                facts["values"].setdefault(int.from_bytes(operands[:2], "big"), []).append(operands[2])
            elif opcode == CLEAR_FLAG_OPCODE:
                facts["clears"].add(int.from_bytes(operands[:2], "big"))
            elif opcode == SET_CHAPTER_OPCODE:
                facts["sets_chapter"] = True
            elif opcode == TAKE_MONEY_OPCODE:
                facts["takes_money"] = True
    except ScriptError:
        facts["parses"] = False
    return facts


def location_report(rom: bytes, data: WorldData, scripts: Collection[int],
                    expected: Mapping[int, Collection[int]] | None = None) -> list[dict[str, Any]]:
    """For each script: does it parse, what it gives, where its map objects stand and when they exist, which other
    scripts set or clear its flag, which other flags it sets and what it tests before its first reward.

    ``expected`` maps a script to the reward opcodes a location row blanks in it; one that does not occur is reported
    as ``missing reward opcode`` under ``problems``. A reward that comes after a test (``conditions``) is a trade or a
    tool check and no unconditional pickup.
    """
    if not scripts:
        return []
    version = identify_rom(rom, data)
    objects = map_objects(rom, data, version)
    bank = locate_script_bank(rom, data.rom)
    facts = {number: _script_facts(rom, bank, number, data) for number in range(len(bank.starts))}

    def setters(flag: int) -> list[int]:
        return [n for n, f in facts.items() if n != flag and (flag in f["sets"] or flag in f["values"])]

    report = []
    for number in sorted(scripts):
        own = facts.get(number)
        if own is None:
            report.append({"script": number, "parses": False, "problems": [f"there is no script {number}"]})
            continue
        problems = [] if own["parses"] else ["the script does not parse"]
        given = {int(reward["opcode"], 16) for reward in own["rewards"]}
        wanted = set((expected or {}).get(number, ()))
        problems += [f"missing reward opcode 0x{op:02X}" for op in sorted(wanted - given)]
        report.append({
            "script": number,
            "parses": own["parses"],
            "rewards": own["rewards"],
            "conditions": own["conditions"],
            "objects": objects.get(number, []),
            "sets_own_flag": number in own["sets"],
            "own_values": own["values"].get(number, []),
            "set_by": setters(number),
            "cleared_by": [n for n, f in facts.items() if n != number and number in f["clears"]],
            "other_flags": sorted((own["sets"] | own["values"].keys()) - {number}),
            "sets_chapter": own["sets_chapter"],
            "takes_money": own["takes_money"],
            "problems": problems,
        })
    return report


def location_scripts(data: WorldData, version: RomVersion) -> dict[int, set[int]]:
    """Every script that a location row blanks in this game version, with the reward opcodes the rows expect in it."""
    wanted: dict[int, set[int]] = {}
    for location in data.locations:
        for script, only_in in location.neutralized_scripts():
            if only_in in (None, version.version):
                wanted.setdefault(script, set()).update(int(op, 16) for op in location.neutralize["opcodes"])
    return wanted


def part_genders(rom: bytes, data: WorldData) -> dict[str, Any]:
    """The gender of every bot model, from the gender byte of its four part records.

    The order of the 480 records (model by model, or slot by slot) is not documented, so both are tried: every part of a
    Medabot model has the model's gender, and only the right order makes the four records of each model agree.
    """
    signature = data.rom.signatures.get("part_table")
    offset = find_signature(rom, signature) if signature else None
    if offset is None:
        return {"table": None, "error": "the part table was not found"}
    layout = data.tables.record_layouts["part"]
    size, count = layout["size"], layout["count"]
    bots, slots = len(data.tables.bots), len(PART_SLOTS)
    if count != bots * slots or offset + size * count > len(rom):
        return {"table": hex_offset(offset), "error": f"expected {bots * slots} part records of {size} bytes"}
    values = [rom[offset + i * size + GENDER_BYTE] for i in range(count)]
    orders = {"model_major": lambda model, slot: model * slots + slot,
              "slot_major": lambda model, slot: slot * bots + model}
    mixed = {name: [data.tables.bots[m] for m in range(bots) if len({values[index(m, s)] for s in range(slots)}) > 1]
             for name, index in orders.items()}
    result: dict[str, Any] = {"table": hex_offset(offset), "values": dict(sorted(Counter(values).items()))}
    consistent = [name for name, models in mixed.items() if not models]
    if len(consistent) != 1:
        best = min(mixed, key=lambda name: len(mixed[name]))
        result["error"] = ("both record orders fit, so the order cannot be told apart" if consistent else
                           f"the parts of some models disagree (fewest with {best}: {', '.join(mixed[best])})")
        return result
    order = consistent[0]
    by_bot = [values[orders[order](model, 0)] for model in range(bots)]
    result.update(order=order, by_bot=dict(zip(data.tables.bots, by_bot, strict=True)))
    male = result["by_bot"]["Metabee"]
    if len(set(by_bot)) > 2:
        result["error"] = f"more than two gender values {sorted(set(by_bot))}; decide what they mean by hand"
        return result
    labels = ["male" if value == male else "female" for value in by_bot]
    result["bot_genders"] = labels
    result["references"] = {bot: {"found": labels[data.tables.bots.index(bot)], "expected": expected}
                            for bot, expected in GENDER_REFERENCES.items()}
    return result


def blank_runs(rom: bytes, minimum: int = 256, limit: int = 8) -> list[dict[str, str]]:
    """The longest runs of blank (0x00) bytes, longest first: candidates for where the world may store data."""
    runs: list[tuple[int, int]] = []
    start = None
    for index, byte in enumerate(rom):
        if byte == BLANK and start is None:
            start = index
        elif byte != BLANK and start is not None:
            if index - start >= minimum:
                runs.append((index - start, start))
            start = None
    if start is not None and len(rom) - start >= minimum:
        runs.append((len(rom) - start, start))
    runs.sort(reverse=True)
    return [{"offset": hex_offset(offset), "length": hex_offset(length)} for length, offset in runs[:limit]]


def check_identity_block(rom: bytes, data: WorldData) -> dict[str, Any]:
    offset, size = data.memory_map.ap_block_offset, data.memory_map.ap_block_size
    if offset is None or size is None:
        return {"configured": False}
    region = rom[offset:offset + size]
    return {
        "configured": True,
        "offset": hex_offset(offset),
        "size": size,
        "inside_rom": len(region) == size,
        "blank": len(region) == size and all(b == BLANK for b in region),
    }


def analyze(rom: bytes, data: WorldData | None = None, watch_opcodes: tuple[int, ...] = (),
            scripts: Collection[int] = (), locations: bool = False) -> dict[str, Any]:
    """The full report. ``scripts`` are extra script numbers for the location report; ``locations`` adds every script
    that a location row blanks, with its expected reward opcodes."""
    data = data or get_world_data()
    version = identify_rom(rom, data)
    expected = location_scripts(data, version) if locations else {}
    return {
        "rom": {"label": version.label, "id": version.id, "size": hex_offset(len(rom))},
        "tables": locate_tables(rom, data),
        "identity_block": check_identity_block(rom, data),
        "blank_runs": blank_runs(rom),
        "battles": decode_battles(rom, data, version.battles_offset),
        "scripts": analyze_scripts(rom, data, watch_opcodes),
        "reward_scripts": reward_scripts(rom, data),
        "locations": location_report(rom, data, set(scripts) | expected.keys(), expected),
        "part_genders": part_genders(rom, data),
    }


def _describe_block(block: dict[str, Any]) -> str:
    if not block["configured"]:
        return "not configured"
    verdict = "blank, usable" if block["blank"] else "NOT blank, choose another"
    return f"{block['offset']} +{block['size']}: {verdict}"


def _chapters(chapters: list[int]) -> str:
    """Chapter numbers as ranges, for example ``[1, 2, 3, 9]`` as ``1-3, 9``."""
    parts: list[str] = []
    for chapter in chapters:
        if parts and parts[-1][1] == chapter - 1:
            parts[-1][1] = chapter
        else:
            parts.append([chapter, chapter])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in parts) or "none"


def _describe_location(entry: dict[str, Any]) -> list[str]:
    if "rewards" not in entry:
        return [f"  script {entry['script']}: {'; '.join(entry['problems'])}"]
    flag = ("done flag" if entry["sets_own_flag"] else "no done flag") + (
        f", value {','.join(map(str, entry['own_values']))}" if entry["own_values"] else "")
    lines = [
        f"  script {entry['script']}: {'; '.join(r['description'] for r in entry['rewards']) or 'no reward'} "
        f"({', '.join(r['opcode'] + ' ' + r['operands'] for r in entry['rewards'])})",
        f"    {flag}; set by {entry['set_by'] or 'nobody else'}; cleared by {entry['cleared_by'] or 'nobody'}; "
        f"other flags {entry['other_flags'] or 'none'}"
        + ("; sets the chapter" if entry["sets_chapter"] else "") + ("; takes money" if entry["takes_money"] else ""),
        "    tests before the reward: " + (", ".join(f"{c['kind']} {c['raw']}" for c in entry["conditions"]) or "none"),
        *(f"    object on map {o['map']} ({o['map_name']}) at ({o['x']},{o['y']}){' step' if o['step'] else ''}, "
          f"chapters {_chapters(o['chapters'])}" for o in entry["objects"]),
        *(f"    PROBLEM: {problem}" for problem in entry["problems"]),
    ]
    return lines


def _describe_genders(genders: dict[str, Any]) -> list[str]:
    if "bot_genders" not in genders:
        where = f" (part table at {genders['table']})" if genders["table"] else ""
        return [f"Part genders: {genders.get('error')}{where}"]
    labels = genders["bot_genders"]
    checks = [f"{bot} {ref['found']}"
              + ("" if ref["found"] == ref["expected"] else f" (EXPECTED {ref['expected']})")
              for bot, ref in genders["references"].items()]
    return [
        f"Part genders: table at {genders['table']}, {genders['order'].replace('_', ' ')} order, "
        f"{labels.count('male')} male and {labels.count('female')} female models (raw values {genders['values']})",
        "  Play-test references: " + ", ".join(checks),
        '  For game_tables.json "bot_genders" (same in every version? run this on all four):',
        "  " + json.dumps(labels),
    ]


def render_summary(report: dict[str, Any]) -> str:
    scripts, block, rewards = report["scripts"], report["identity_block"], report["reward_scripts"]
    lines = [
        f"ROM: {report['rom']['label']} ({report['rom']['size']} bytes)",
        "",
        "Tables found by signature:",
        *(f"  {name:<16} {offset or 'NOT FOUND'}" for name, offset in report["tables"].items()),
        "",
        f"Battle records: {len(report['battles'])}",
        f"Script region: {scripts['region_start']} +{scripts['region_length']}, "
        f"{scripts['instruction_count']} instructions"
        + (f"  (stopped early: {scripts['stopped_early']})" if scripts["stopped_early"] else ""),
        f"'Give medal' instructions: {len(scripts['give_medal'])}",
        *(f"  script +{m['script_offset']:<8} {m['medal']:<12} ({m['raw']})" for m in scripts["give_medal"]),
        "",
        f"Reward scripts: {len(rewards['scripts'])}"
        + (f" of {rewards['count']} in the bank at {rewards['bank']}" if "bank" in rewards else
           f" (script bank not found: {rewards['error']})"),
        *(f"  script {r['script']:<5} {'sets own flag' if r['sets_own_flag'] else '             '} "
          f"{'; '.join(r['rewards'])}" for r in rewards["scripts"]),
        *(["", f"Script report ({len(report['locations'])} scripts):",
           *(line for entry in report["locations"] for line in _describe_location(entry))]
          if report["locations"] else []),
        "",
        "Identity block (memory_map.json ap_block): " + _describe_block(block),
        "Largest blank ROM runs (alternatives):",
        *(f"  {run['offset']} +{run['length']}" for run in report["blank_runs"]),
        "",
        *_describe_genders(report["part_genders"]),
    ]
    for opcode, hits in scripts["watched"].items():
        lines += ["", f"Opcode {opcode}: {len(hits)} occurrences"]
        lines += [f"  script +{h['script_offset']:<8} {h['before']} [{h['raw']}] {h['after']}" for h in hits]
    return "\n".join(lines)


def parse_opcode(text: str) -> int:
    value = int(text, 0)
    if not 0 <= value <= 0xFF:
        raise argparse.ArgumentTypeError("opcodes are bytes between 0x00 and 0xFF")
    return value


def parse_script_numbers(text: str) -> list[int]:
    try:
        return [int(part) for part in text.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("script numbers are a comma separated list such as 267,284") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rom", type=Path, help="your own Medabots: Metabee or Rokusho ROM (never modified)")
    parser.add_argument("--json", type=Path, metavar="FILE", help="also write the full report as JSON")
    parser.add_argument("--opcode", type=parse_opcode, action="append", default=[], metavar="0xNN",
                        help="list every occurrence of this script opcode with surrounding bytes (repeatable)")
    parser.add_argument("--scripts", type=parse_script_numbers, default=[], metavar="N,N,...",
                        help="report these scripts: rewards, flags, tests before the reward, map objects and chapters")
    parser.add_argument("--locations", action="store_true",
                        help="report every script a row of locations.json blanks and check its reward opcodes")
    args = parser.parse_args(argv)

    try:
        report = analyze(args.rom.read_bytes(), watch_opcodes=tuple(args.opcode), scripts=args.scripts,
                         locations=args.locations)
    except (OSError, RomError, ScriptError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(render_summary(report))
    if args.json:
        args.json.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nFull report written to {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
