"""Loading and validation of the JSON game data.

All game knowledge (items, locations, areas, ROM tables, memory addresses) lives in ``data/*.json``. This module is the
only place that reads those files. It turns them into immutable, typed objects and refuses to continue when the data is
inconsistent, so a typo in a JSON file fails loudly at import time instead of producing a broken seed.

Updating the world for new findings therefore means editing JSON, not Python.
"""
from __future__ import annotations

import hashlib
import json
import pkgutil
from collections import Counter
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache
from typing import Any, Protocol

from .constants import (
    GENDERS,
    GROUP_MEDALS,
    GROUP_MONEY,
    GROUP_PARTS,
    GROUP_TRAPS,
    GROUP_USABLE_PARTS,
    KIND_CONSUMABLE,
    KIND_MEDAL,
    KIND_PART,
    KIND_TRAP,
    PART_SLOT_GROUPS,
    PART_SLOTS,
    REQUIRED_STATES,
    STATUS_ABSENT,
    STATUS_CANDIDATE,
    STATUS_VERIFIED,
)

DATA_FILES = ("game_tables", "rom_versions", "items", "locations", "regions", "rules", "memory_map")

CATEGORY_WITHOUT_REWARD = "battle"
"""A trainer Robattle has no scripted reward, so its rows have no 'neutralize' entry and every other verified row must
have one (a forgotten entry would ship a check that also hands out its vanilla reward)."""


class DataError(ValueError):
    """Raised when the bundled game data is missing or inconsistent."""


# ---------------------------------------------------------------------------------------------------------------------
# Data sources
# ---------------------------------------------------------------------------------------------------------------------
class DataSource(Protocol):
    def read(self, name: str) -> bytes:
        """Return the raw JSON bytes of data file ``name`` (without extension)."""


class PackageDataSource:
    """Reads the data files that ship inside the APWorld (works for folders and ``.apworld`` archives)."""

    def read(self, name: str) -> bytes:
        raw = pkgutil.get_data(__package__, f"data/{name}.json")
        if raw is None:
            raise DataError(f"Missing data file: data/{name}.json")
        return raw


class DictDataSource:
    """In-memory data source, used by tests to feed alternative data sets."""

    def __init__(self, files: Mapping[str, Any]):
        self._files = files

    def read(self, name: str) -> bytes:
        return json.dumps(self._files[name]).encode("utf-8")


# ---------------------------------------------------------------------------------------------------------------------
# Typed data
# ---------------------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class RomVersion:
    id: str
    label: str
    version: str  # "metabee" or "rokusho"
    region: str  # "us" or "eu"
    header_id: str
    battles_offset: int
    starter_offset: int
    text_offset: int
    medal_table_offset: int
    """File offset of the 16-byte-per-medal base table the game builds new medal records from."""
    object_table_offset: int
    """File offset of the 190 pointers (one per map) to the lists of 8-byte map objects."""


@dataclass(frozen=True)
class Signature:
    """A byte pattern that locates a table inside the ROM."""

    pattern: bytes
    target_adjust: int = 0
    region_length: int | None = None
    bank_offset: int | None = None
    """For the event scripts: where the script bank (header and index tables) starts, relative to the match."""


@dataclass(frozen=True)
class BugFix:
    """Bytes the patch replaces to repair a bug of the English releases; ``pattern`` must occur exactly once."""

    pattern: bytes
    replacement: bytes


@dataclass(frozen=True)
class RomInfo:
    header_offset: int
    header_length: int
    versions: tuple[RomVersion, ...]
    unsupported_prefixes: Mapping[str, str]
    signatures: Mapping[str, Signature]
    bug_fixes: Mapping[str, BugFix]

    def identify(self, header: bytes) -> RomVersion | None:
        """Match the ROM header bytes against the supported versions."""
        text = header.decode("ascii", errors="replace")
        return next((v for v in self.versions if v.header_id == text), None)

    def unsupported_reason(self, header: bytes) -> str | None:
        """Explain why a recognisable but unsupported ROM cannot be used (``None`` if it is simply unknown)."""
        text = header.decode("ascii", errors="replace")
        return next((why for prefix, why in self.unsupported_prefixes.items() if text.startswith(prefix)), None)


@dataclass(frozen=True)
class GameTables:
    """Documented ROM tables. Every list is indexed by the in-game ID."""

    no_part_id: int
    variable_length_opcode: int
    opcode_lengths: tuple[int, ...]
    medals: tuple[str, ...]
    bots: tuple[str, ...]
    parts: tuple[tuple[str, ...], ...]
    bot_genders: tuple[str, ...] | None
    """Gender of every bot model ID, or ``None`` while it has not been extracted from a ROM."""
    starting_tinpet_gender: str
    maps: tuple[str, ...]
    characters: tuple[str, ...]
    record_layouts: Mapping[str, Any]


@dataclass(frozen=True)
class Area:
    name: str
    parent: str | None
    map_prefixes: tuple[str, ...]
    index: int  # position in the provisional story order
    clear_event: str
    """Name of the AP event item granted once this area has been completed (the goal event for the last area)."""

    def owns_map(self, map_name: str) -> bool:
        return any(map_name.startswith(prefix) for prefix in self.map_prefixes)


@dataclass(frozen=True)
class LocationDef:
    id: int
    name: str
    map_name: str
    area: str
    """The area that owns the map."""
    region: str
    """The area the location is placed in: ``area``, or the later story area its row names with ``"region"`` (the
    object only exists from that chapter on, while its map lies in an earlier area)."""
    category: str
    status: str
    missable: bool = False
    after_goal: bool = False
    """Always requires the goal event: the spot exists only after the ending, so with the story goal it may only hold
    filler."""
    requires: Any = None
    detect: Mapping[str, Any] | None = None
    """How the client notices the check, e.g. ``{"type": "flag", "table": "game_flags", "bit": 12}``."""
    neutralize: Mapping[str, Any] | None = None
    """Vanilla reward instructions to blank out so the reward is not given on top of the Archipelago item:
    ``{"scripts": [1609], "opcodes": ["3A"]}``. Scripts are addressed by number, which is the same in all four ROM
    versions even where their position in the ROM differs. An optional ``"by_version": {"metabee": [218]}`` names
    scripts that only one game version has the reward in; they are blanked on that version only."""

    def neutralized_scripts(self) -> list[tuple[int, str | None]]:
        """Every script the patch blanks, as ``(script, game version)``; the version is ``None`` for both games."""
        entry = self.neutralize or {}
        found: list[tuple[int, str | None]] = [(int(n), None) for n in entry.get("scripts", ())]
        for version, scripts in entry.get("by_version", {}).items():
            found += [(int(n), version) for n in scripts]
        return found

    @property
    def verified(self) -> bool:
        return self.status == STATUS_VERIFIED

    @property
    def absent(self) -> bool:
        return self.status == STATUS_ABSENT


@dataclass(frozen=True)
class ItemDef:
    id: int
    name: str
    kind: str
    groups: tuple[str, ...]
    data: Mapping[str, Any] = field(default_factory=dict)
    """Kind specific payload: part -> model/slot/bot, medal -> medal_id, consumable -> effect, trap -> trap key."""

    @property
    def version_exclusive(self) -> str | None:
        return self.data.get("version_exclusive")


@dataclass(frozen=True)
class TableRef:
    """Location and shape of a table in game memory."""

    address: int
    kind: str  # "bitfield", "bytes", "records", "u8", "u16" or "u32"
    size: int
    values: tuple[int, ...] | None = None
    """For state flags: the byte values that mean "yes" (for example the values of an 'overworld, idle' state)."""
    layout: str | None = None
    """For the medapart table: ``model_major`` (index = model * 4 + slot) or ``slot_major`` (slot * models + model)."""
    maximum: int | None = None
    """For numeric tables such as money: the largest value the game accepts."""
    stride: int = 1
    """For ``bytes`` tables: bytes per entry. The first byte of an entry is its count (non-zero means owned)."""
    record_size: int | None = None
    """For ``records`` tables (the medal case): bytes per record."""
    also: tuple[TableRef, ...] = ()
    """For state flags: further conditions that must hold as well (a state entry given as a list in the JSON)."""


@dataclass(frozen=True)
class MemoryMap:
    verified: bool
    domain: str
    ap_block_offset: int | None
    ap_block_size: int | None
    tables: Mapping[str, TableRef | None]
    state: Mapping[str, TableRef | None]
    optional_tables: Mapping[str, TableRef | None]
    """Tables that only some features (traps) need. They may stay unknown even in a verified map."""

    def resolve(self, path: str) -> TableRef | None:
        """Look up an entry by its dotted path, e.g. ``tables.money`` or ``state.in_battle``."""
        section, _, name = path.partition(".")
        sections = {"tables": self.tables, "state": self.state, "optional_tables": self.optional_tables}
        if section not in sections or name not in sections[section]:
            raise DataError(f"Unknown memory map entry {path!r}")
        return sections[section][name]

    def has(self, *paths: str) -> bool:
        """True when every named entry is known."""
        return all(self.resolve(path) is not None for path in paths)

    @property
    def missing(self) -> list[str]:
        """Dotted paths of every *required* table or state entry that is still unknown."""
        states = list(dict.fromkeys([*REQUIRED_STATES, *self.state]))  # a required state may be missing altogether
        return [f"tables.{k}" for k, v in self.tables.items() if v is None] + [
            f"state.{k}" for k in states if self.state.get(k) is None
        ]


@dataclass(frozen=True)
class WorldData:
    tables: GameTables
    rom: RomInfo
    areas: tuple[Area, ...]
    goal_event: str
    goal_detect: Mapping[str, Any] | None
    goal_status: str
    """``verified`` once the goal detection was seen to fire at the real end of the story, else ``candidate``."""
    locations: tuple[LocationDef, ...]
    location_categories: Mapping[str, str]
    """Location category key -> human readable description."""
    items: tuple[ItemDef, ...]
    memory_map: MemoryMap
    rules: Mapping[str, Any]
    pool_exclusions: Mapping[str, tuple[str, ...]]
    content_hash: str
    """SHA-256 over all data files. Stored in slot data so a client can detect a generator/client data mismatch."""

    @cached_property
    def item_by_name(self) -> Mapping[str, ItemDef]:
        return {item.name: item for item in self.items}

    @cached_property
    def location_by_name(self) -> Mapping[str, LocationDef]:
        return {loc.name: loc for loc in self.locations}

    @cached_property
    def area_by_name(self) -> Mapping[str, Area]:
        return {area.name: area for area in self.areas}

    def area_of_map(self, map_name: str) -> Area | None:
        return next((area for area in self.areas if area.owns_map(map_name)), None)

    @property
    def is_verified(self) -> bool:
        """True when the memory map, the goal flag and every existing location are confirmed against a real ROM."""
        return (self.memory_map.verified and self.goal_detect is not None and self.goal_status == STATUS_VERIFIED
                and all(loc.verified for loc in self.locations if not loc.absent))


def part_item_name(tables: GameTables, model: int, slot: int) -> str:
    """Canonical item name of a medapart, e.g. ``Head: Psycho Missile (Noctobat)``."""
    return f"{PART_SLOTS[slot]}: {tables.parts[model][slot]} ({tables.bots[model]})"


def medal_item_name(tables: GameTables, medal_id: int) -> str:
    return f"Medal: {tables.medals[medal_id]}"


# ---------------------------------------------------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------------------------------------------------
def _int(value: Any, what: str) -> int:
    try:
        return int(value, 0) if isinstance(value, str) else int(value)
    except (TypeError, ValueError) as exc:
        raise DataError(f"{what}: expected an integer or hex string, got {value!r}") from exc


def _hex(value: Any, what: str) -> bytes:
    try:
        return bytes.fromhex(value)
    except (TypeError, ValueError) as exc:
        raise DataError(f"{what}: expected a hex string, got {value!r}") from exc


def _parse_tables(raw: Mapping[str, Any]) -> GameTables:
    return GameTables(
        no_part_id=raw["no_part_id"],
        variable_length_opcode=raw["variable_length_opcode"],
        opcode_lengths=tuple(raw["script_opcode_lengths"]),
        medals=tuple(raw["medals"]),
        bots=tuple(raw["bots"]),
        parts=tuple(tuple(row) for row in raw["parts"]),
        bot_genders=None if raw.get("bot_genders") is None else tuple(raw["bot_genders"]),
        starting_tinpet_gender=raw.get("starting_tinpet_gender", GENDERS[0]),
        maps=tuple(raw["maps"]),
        characters=tuple(raw["characters"]),
        record_layouts=raw["record_layouts"],
    )


def _parse_rom(raw: Mapping[str, Any]) -> RomInfo:
    versions = tuple(
        RomVersion(
            id=v["id"],
            label=v["label"],
            version=v["version"],
            region=v["region"],
            header_id=v["header_id"],
            battles_offset=_int(v["battles_offset"], f"{v['id']}.battles_offset"),
            starter_offset=_int(v["starter_offset"], f"{v['id']}.starter_offset"),
            text_offset=_int(v["text_offset"], f"{v['id']}.text_offset"),
            medal_table_offset=_int(v["medal_table_offset"], f"{v['id']}.medal_table_offset"),
            object_table_offset=_int(v.get("object_table_offset"), f"{v['id']}.object_table_offset"),
        )
        for v in raw["versions"]
    )
    signatures = {
        name: Signature(
            pattern=bytes.fromhex(sig["bytes"]),
            target_adjust=sig.get("target_adjust", 0),
            region_length=_int(sig["region_length"], f"{name}.region_length") if "region_length" in sig else None,
            bank_offset=_int(sig["bank_offset"], f"{name}.bank_offset") if "bank_offset" in sig else None,
        )
        for name, sig in raw["signatures"].items()
        if isinstance(sig, dict)
    }
    bug_fixes = {
        name: BugFix(
            _hex(fix.get("find"), f"bug_fixes.{name}.find"),
            _hex(fix.get("replace"), f"bug_fixes.{name}.replace"),
        )
        for name, fix in raw.get("bug_fixes", {}).items()
        if isinstance(fix, dict)
    }
    return RomInfo(
        header_offset=_int(raw["header_offset"], "header_offset"),
        header_length=raw["header_length"],
        versions=versions,
        unsupported_prefixes=dict(raw["unsupported_header_prefixes"]),
        signatures=signatures,
        bug_fixes=bug_fixes,
    )


def _parse_areas(raw: Mapping[str, Any]) -> tuple[Area, ...]:
    last = len(raw["areas"]) - 1
    return tuple(
        Area(
            name=a["name"],
            parent=a.get("from"),
            map_prefixes=tuple(a["map_prefixes"]),
            index=i,
            clear_event=raw["goal_event"] if i == last else f"{a['name']} Cleared",
        )
        for i, a in enumerate(raw["areas"])
    )


def _parse_table_ref(entry: Mapping[str, Any] | None, what: str) -> TableRef | None:
    if entry is None:
        return None
    return TableRef(
        address=_int(entry["address"], f"{what}.address"),
        kind=entry["kind"],
        size=entry["size"],
        values=tuple(entry["values"]) if "values" in entry else None,
        layout=entry.get("layout"),
        maximum=entry.get("maximum"),
        stride=entry.get("stride", 1),
        record_size=entry.get("record_size"),
    )


def _parse_state_ref(entry: Mapping[str, Any] | list | None, what: str) -> TableRef | None:
    """A state flag: one table ref, or a list of them that must all hold (the first one carries the others)."""
    if not isinstance(entry, list):
        return _parse_table_ref(entry, what)
    if not entry:
        raise DataError(f"{what}: an empty list of conditions")
    conditions = [_parse_table_ref(part, f"{what}[{i}]") for i, part in enumerate(entry)]
    return replace(conditions[0], also=tuple(conditions[1:]))


def _parse_memory_map(raw: Mapping[str, Any]) -> MemoryMap:
    ap_block = raw.get("ap_block")
    return MemoryMap(
        verified=bool(raw["verified"]),
        domain=raw["bizhawk_domain"],
        ap_block_offset=_int(ap_block["rom_offset"], "ap_block.rom_offset") if ap_block else None,
        ap_block_size=ap_block["size"] if ap_block else None,
        tables={k: _parse_table_ref(v, f"tables.{k}") for k, v in raw["tables"].items()},
        state={k: _parse_state_ref(v, f"state.{k}") for k, v in raw["state"].items()},
        optional_tables={k: _parse_table_ref(v, f"optional_tables.{k}")
                         for k, v in raw["optional_tables"].items()},
    )


def _version_exclusives(tables: GameTables, raw: Mapping[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    """Map bot name -> version and medal name -> version, checking that every name exists in the tables."""
    bots: dict[str, str] = {}
    medals: dict[str, str] = {}
    for version, entry in raw.items():
        if version.startswith("_"):
            continue
        for bot in entry["bots"]:
            if bot not in tables.bots:
                raise DataError(f"version_exclusive[{version}] references unknown bot {bot!r}")
            bots[bot] = version
        for medal in entry["medals"]:
            if medal not in tables.medals:
                raise DataError(f"version_exclusive[{version}] references unknown medal {medal!r}")
            medals[medal] = version
    return bots, medals


def _build_items(tables: GameTables, raw: Mapping[str, Any]) -> tuple[ItemDef, ...]:
    bases = raw["id_bases"]
    exclusive_bots, exclusive_medals = _version_exclusives(tables, raw["version_exclusive"])
    items: list[ItemDef] = []

    for model, bot in enumerate(tables.bots):
        # A list of the wrong length is reported by validate(); building the items must not fail before that.
        genders = tables.bot_genders or ()
        gender = genders[model] if model < len(genders) else None
        # Until the genders are known every part counts as usable, which is how the logic worked before.
        usable = (GROUP_USABLE_PARTS,) if gender in (None, tables.starting_tinpet_gender) else ()
        for slot in range(len(PART_SLOTS)):
            data: dict[str, Any] = {"model": model, "slot": slot, "bot": bot}
            if gender is not None:
                data["gender"] = gender
            if bot in exclusive_bots:
                data["version_exclusive"] = exclusive_bots[bot]
            items.append(ItemDef(
                id=bases["part"] + model * len(PART_SLOTS) + slot,
                name=part_item_name(tables, model, slot),
                kind=KIND_PART,
                groups=(GROUP_PARTS, *usable, PART_SLOT_GROUPS[slot], bot),
                data=data,
            ))
    for medal_id, medal in enumerate(tables.medals):
        data = {"medal_id": medal_id}
        if medal in exclusive_medals:
            data["version_exclusive"] = exclusive_medals[medal]
        items.append(ItemDef(bases["medal"] + medal_id, medal_item_name(tables, medal_id), KIND_MEDAL,
                             (GROUP_MEDALS,), data))
    for entry in raw["consumables"]:
        items.append(ItemDef(entry["id"], entry["name"], KIND_CONSUMABLE, (GROUP_MONEY,),
                             {"effect": entry["effect"], "weight": entry["weight"]}))
    for entry in raw["traps"]:
        items.append(ItemDef(entry["id"], entry["name"], KIND_TRAP, (GROUP_TRAPS,),
                             {"trap": entry["trap"], "requires": tuple(entry.get("requires", ()))}))
    return tuple(items)


def _build_locations(areas: tuple[Area, ...], raw: Mapping[str, Any]) -> tuple[LocationDef, ...]:
    result = []
    for entry in raw["locations"]:
        area = next((a for a in areas if a.owns_map(entry["map"])), None)
        if area is None:
            raise DataError(f"Location {entry['name']!r}: map {entry['map']!r} belongs to no area")
        result.append(LocationDef(
            id=entry["id"],
            name=entry["name"],
            map_name=entry["map"],
            area=area.name,
            region=entry.get("region", area.name),
            category=entry["category"],
            status=entry.get("status", STATUS_CANDIDATE),
            missable=entry.get("missable", False),
            after_goal=areas[-1].clear_event in items_always_required(entry.get("requires")),
            requires=entry.get("requires"),
            detect=entry.get("detect"),
            neutralize=entry.get("neutralize"),
        ))
    return tuple(result)


# ---------------------------------------------------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------------------------------------------------
def rule_problems(expr: Any, known_names: set[str], known_groups: set[str], where: str) -> list[str]:
    """Check a JSON rule expression.

    Supported forms: ``null`` (always true), ``"Item"``, ``{"has": "Item", "count": n}``,
    ``{"group": "Group", "count": n}``, ``{"all": [...]}`` and ``{"any": [...]}``.
    """
    if expr is None:
        return []
    if isinstance(expr, str):
        return [] if expr in known_names else [f"{where}: unknown item or event {expr!r}"]
    if not isinstance(expr, dict) or len(expr.keys() - {"count"}) != 1:
        return [f"{where}: malformed rule expression {expr!r}"]
    (key,) = expr.keys() - {"count"}
    if key in ("all", "any"):
        if not isinstance(expr[key], list):
            return [f"{where}: {key!r} needs a list"]
        return [p for child in expr[key] for p in rule_problems(child, known_names, known_groups, where)]
    if key == "has":
        return [] if expr["has"] in known_names else [f"{where}: unknown item or event {expr['has']!r}"]
    if key == "group":
        return [] if expr["group"] in known_groups else [f"{where}: unknown item group {expr['group']!r}"]
    return [f"{where}: unknown rule keyword {key!r}"]


def items_always_required(expr: Any) -> set[str]:
    """Names every way of satisfying a rule expression needs (``any`` and ``group`` force no single item).

    Malformed expressions give an empty set; ``rule_problems`` reports them."""
    if isinstance(expr, str):
        return {expr}
    if not isinstance(expr, dict) or len(expr.keys() - {"count"}) != 1:
        return set()
    (key,) = expr.keys() - {"count"}
    if key == "has" and isinstance(expr["has"], str):
        return {expr["has"]}
    if key == "all" and isinstance(expr["all"], list):
        return set().union(*(items_always_required(child) for child in expr["all"]))
    return set()


MAX_EVENT_FLAG = 0xFFF
"""Event flags are 12-bit numbers (the game masks them with 0xFFF)."""


def _neutralize_problems(loc: LocationDef, tables: GameTables, versions: Collection[str]) -> list[str]:
    entry = loc.neutralize or {}
    try:
        scripts = [_int(n, "script") for n in entry["scripts"]]
        by_version = entry.get("by_version", {})
        scripts += [_int(n, "script") for numbers in by_version.values() for n in numbers]
        opcodes = [int(op, 16) for op in entry["opcodes"]]
        unknown = sorted(set(by_version) - set(versions))
    except (KeyError, TypeError, ValueError, AttributeError, DataError) as exc:
        return [f"location {loc.name!r}: invalid 'neutralize' entry ({exc})"]
    if not scripts or not opcodes:
        return [f"location {loc.name!r}: 'neutralize' needs at least one script and one opcode"]
    if unknown:
        return [f"location {loc.name!r}: 'neutralize' by_version names unknown game versions {unknown}"]
    if len(set(scripts)) != len(scripts):
        return [f"location {loc.name!r}: 'neutralize' lists a script twice (also across 'scripts' and 'by_version')"]
    if any(not 0 <= n <= MAX_EVENT_FLAG for n in scripts):
        return [f"location {loc.name!r}: 'neutralize' script numbers must be between 0 and {MAX_EVENT_FLAG}"]
    if any(not 0 <= op < len(tables.opcode_lengths) or op == tables.variable_length_opcode for op in opcodes):
        return [f"location {loc.name!r}: 'neutralize' opcodes must be fixed-length script opcodes"]
    return []


def _region_problems(loc: LocationDef, areas: tuple[Area, ...]) -> list[str]:
    by_name = {area.name: area for area in areas}
    if loc.region not in by_name:
        return [f"location {loc.name!r} has unknown region {loc.region!r}"]
    if loc.area in by_name and by_name[loc.region].index < by_name[loc.area].index:
        return [f"location {loc.name!r}: region {loc.region!r} lies before the area {loc.area!r} of its map"]
    return []


def detect_problems(detect: Mapping[str, Any] | None, memory_map: MemoryMap, where: str) -> list[str]:
    """Check a ``detect`` entry: ``flag`` (a raw bit of a table), ``event`` (an event's done flag),
    ``event_value`` (an event's 3-bit value reaching ``value``), ``byte_at_least`` (one byte of a table reaching
    ``value``, such as the chapter counter) or ``all`` (every detection in ``of`` holds)."""
    if detect is None:
        return []
    kind = detect.get("type")
    if kind == "all":
        parts = detect.get("of")
        if not isinstance(parts, list) or not parts or not all(isinstance(part, Mapping) for part in parts):
            return [f"{where}: an 'all' detection needs a non-empty list 'of' of detections"]
        return [problem for i, part in enumerate(parts, 1)
                for problem in detect_problems(part, memory_map, f"{where}, part {i}")]
    if kind == "flag":
        if detect.get("table") not in memory_map.tables or not isinstance(detect.get("bit"), int):
            return [f"{where}: a 'flag' detection needs a known 'table' and an integer 'bit'"]
        return []
    if kind in ("event", "event_value"):
        if not isinstance(detect.get("flag"), int) or not 0 <= detect["flag"] <= MAX_EVENT_FLAG:
            return [f"{where}: an {kind!r} detection needs an event 'flag' between 0 and {MAX_EVENT_FLAG}"]
        if kind == "event_value" and detect.get("value") not in range(1, 8):
            return [f"{where}: an 'event_value' detection needs a 'value' between 1 and 7"]
        return []
    if kind == "byte_at_least":
        ref = memory_map.tables.get(detect.get("table"))
        if ref is None or not isinstance(detect.get("offset"), int) or not 0 <= detect["offset"] < ref.size:
            return [f"{where}: a 'byte_at_least' detection needs a known 'table' and an 'offset' inside it"]
        if not isinstance(detect.get("value"), int) or not 0 < detect["value"] < 256:
            return [f"{where}: a 'byte_at_least' detection needs a 'value' between 1 and 255"]
        return []
    return [f"{where}: unknown detection type {kind!r}"]


def _memory_map_problems(memory_map: MemoryMap) -> list[str]:
    problems = []
    for section in ("tables", "state", "optional_tables"):
        for name, entry in getattr(memory_map, section).items():
            for ref in (entry, *entry.also) if entry is not None else ():
                where = f"memory map {section}.{name}"
                if ref.kind not in ("bitfield", "bytes", "records", "u8", "u16", "u32"):
                    problems.append(f"{where}: unknown kind {ref.kind!r}")
                if ref.stride < 1 or ref.size % ref.stride:
                    problems.append(f"{where}: size must be a multiple of a stride of at least 1")
                if ref.kind == "records" and (not ref.record_size or ref.size % ref.record_size):
                    problems.append(f"{where}: a records table needs a record_size that divides its size")
    return problems


def _duplicates(values: Iterable[Any]) -> list[Any]:
    return sorted((value for value, count in Counter(values).items() if count > 1), key=str)


def _never_in_pool(data: WorldData, item: ItemDef) -> bool:
    """True for an item the pool never contains: version-exclusive, or a part or medal on the pool exclusion lists."""
    if item.version_exclusive is not None:
        return True
    if item.kind == KIND_PART:
        return item.data["bot"] in data.pool_exclusions["bots"]
    if item.kind == KIND_MEDAL:
        return data.tables.medals[item.data["medal_id"]] in data.pool_exclusions["medals"]
    return False


def validate(data: WorldData) -> list[str]:
    """Return a list of human readable problems (empty when the data is consistent)."""
    problems: list[str] = []
    tables = data.tables

    # Tables
    if len(tables.parts) != len(tables.bots):
        problems.append(f"parts has {len(tables.parts)} rows but bots has {len(tables.bots)} entries")
    if any(len(row) != len(PART_SLOTS) for row in tables.parts):
        problems.append(f"every parts row must have exactly {len(PART_SLOTS)} columns")
    if not 0 <= tables.variable_length_opcode < len(tables.opcode_lengths):
        problems.append("variable_length_opcode is outside the opcode length table")
    if any(length < 1 for length in tables.opcode_lengths):
        problems.append("script_opcode_lengths contains a length below 1")
    problems += [f"duplicate bot name {name!r}" for name in _duplicates(tables.bots)]
    if tables.bot_genders is not None:
        if len(tables.bot_genders) != len(tables.bots):
            problems.append(f"bot_genders has {len(tables.bot_genders)} entries but bots has {len(tables.bots)}")
        problems += [f"bot_genders: unknown gender {g!r} (use {' or '.join(GENDERS)})"
                     for g in sorted(set(tables.bot_genders) - set(GENDERS))]
    if tables.starting_tinpet_gender not in GENDERS:
        problems.append(f"starting_tinpet_gender must be one of {GENDERS}")

    # ROM versions
    for version in data.rom.versions:
        if len(version.header_id) != data.rom.header_length:
            problems.append(f"{version.id}: header_id must be {data.rom.header_length} characters")
    problems += [f"duplicate ROM header id {dup!r}" for dup in _duplicates(v.header_id for v in data.rom.versions)]
    problems += [f"duplicate ROM version id {dup!r}" for dup in _duplicates(v.id for v in data.rom.versions)]
    for name, fix in data.rom.bug_fixes.items():
        if not fix.pattern or len(fix.pattern) != len(fix.replacement):
            problems.append(f"bug fix {name!r}: 'find' and 'replace' must be non-empty and of the same length")
        elif fix.pattern == fix.replacement:
            problems.append(f"bug fix {name!r}: 'replace' changes nothing")

    # Areas: unique names, known parents declared earlier, a single root, every map owned exactly once
    names = [area.name for area in data.areas]
    problems += [f"duplicate area {dup!r}" for dup in _duplicates(names)]
    roots = [area.name for area in data.areas if area.parent is None]
    if len(roots) != 1:
        problems.append(f"expected exactly one start area, found {roots}")
    for area in data.areas:
        if area.parent is None:
            continue
        if area.parent not in names:
            problems.append(f"area {area.name!r} has unknown parent {area.parent!r}")
        elif names.index(area.parent) >= area.index:
            problems.append(f"area {area.name!r} must be listed after its parent {area.parent!r}")
    for map_name in tables.maps:
        owners = [area.name for area in data.areas if area.owns_map(map_name)]
        if len(owners) != 1:
            problems.append(f"map {map_name!r} is owned by {len(owners)} areas ({owners}); expected exactly 1")
    if not data.goal_event:
        problems.append("regions.json must define goal_event")

    # Items
    problems += [f"duplicate item id {dup}" for dup in _duplicates(item.id for item in data.items)]
    problems += [f"duplicate item name {dup!r}" for dup in _duplicates(item.name for item in data.items)]
    for group, excluded in data.pool_exclusions.items():
        known = tables.medals if group == "medals" else tables.bots
        problems += [f"pool_exclusions[{group}] references unknown name {name!r}"
                     for name in excluded if name not in known]

    # Locations
    categories = set(data.location_categories)
    problems += [f"duplicate location id {dup}" for dup in _duplicates(loc.id for loc in data.locations)]
    problems += [f"duplicate location name {dup!r}" for dup in _duplicates(loc.name for loc in data.locations)]
    for loc in data.locations:
        if loc.map_name not in tables.maps:
            problems.append(f"location {loc.name!r} references unknown map {loc.map_name!r}")
        problems += _region_problems(loc, data.areas)
        if loc.category not in categories:
            problems.append(f"location {loc.name!r} has unknown category {loc.category!r}")
        if loc.status not in (STATUS_CANDIDATE, STATUS_VERIFIED, STATUS_ABSENT):
            problems.append(f"location {loc.name!r} has unknown status {loc.status!r}")
        if loc.verified and not loc.detect:
            problems.append(f"location {loc.name!r} is verified but has no 'detect' entry")
        problems += detect_problems(loc.detect, data.memory_map, f"location {loc.name!r}")
        if loc.neutralize:
            problems += _neutralize_problems(loc, tables, {v.version for v in data.rom.versions})
        if loc.category == CATEGORY_WITHOUT_REWARD and loc.neutralize:
            problems.append(f"location {loc.name!r}: a trainer Robattle has no scripted reward, "
                            f"so it must not have 'neutralize'")
        if loc.verified and loc.category != CATEGORY_WITHOUT_REWARD and not loc.neutralize:
            problems.append(f"location {loc.name!r} is verified but has no 'neutralize' entry")

    names_for_rules = {item.name for item in data.items} | {area.clear_event for area in data.areas}
    names_for_rules.add(data.goal_event)
    groups_for_rules = {group for item in data.items for group in item.groups}
    for loc in data.locations:
        problems += rule_problems(loc.requires, names_for_rules, groups_for_rules, f"location {loc.name!r}")
        problems += [f"location {loc.name!r} requires {name!r}, which is never in the item pool"
                     for name in sorted(items_always_required(loc.requires))
                     if name in data.item_by_name and _never_in_pool(data, data.item_by_name[name])]

    # Traps must only require memory entries that exist in the memory map schema
    for item in data.items:
        for path in item.data.get("requires", ()) if item.kind == KIND_TRAP else ():
            try:
                data.memory_map.resolve(path)
            except DataError:
                problems.append(f"trap {item.name!r} requires unknown memory map entry {path!r}")

    problems += detect_problems(data.goal_detect, data.memory_map, "regions.json goal_detect")
    if data.goal_status not in (STATUS_CANDIDATE, STATUS_VERIFIED):
        problems.append(f"regions.json goal_status must be {STATUS_CANDIDATE!r} or {STATUS_VERIFIED!r}")

    # Memory map
    problems += _memory_map_problems(data.memory_map)
    if data.memory_map.verified and data.memory_map.missing:
        problems.append(f"memory map is marked verified but is missing {data.memory_map.missing}")
    return problems


# ---------------------------------------------------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------------------------------------------------
def load_world_data(source: DataSource | None = None) -> WorldData:
    """Read, assemble and validate all game data. Raises DataError describing every problem found."""
    source = source or PackageDataSource()
    raw_bytes = {name: source.read(name) for name in DATA_FILES}
    try:
        raw = {name: json.loads(blob) for name, blob in raw_bytes.items()}
    except json.JSONDecodeError as exc:
        raise DataError(f"Invalid JSON in a data file: {exc}") from exc

    tables = _parse_tables(raw["game_tables"])
    areas = _parse_areas(raw["regions"])
    exclusions = raw["items"].get("pool_exclusions", {})
    data = WorldData(
        tables=tables,
        rom=_parse_rom(raw["rom_versions"]),
        areas=areas,
        goal_event=raw["regions"]["goal_event"],
        goal_detect=raw["regions"].get("goal_detect"),
        goal_status=raw["regions"].get("goal_status", STATUS_CANDIDATE),
        locations=_build_locations(areas, raw["locations"]),
        location_categories=dict(raw["locations"]["categories"]),
        items=_build_items(tables, raw["items"]),
        memory_map=_parse_memory_map(raw["memory_map"]),
        rules=raw["rules"],
        pool_exclusions={"medals": tuple(exclusions.get("medals", ())), "bots": tuple(exclusions.get("bots", ()))},
        content_hash=hashlib.sha256(b"".join(raw_bytes[name] for name in DATA_FILES)).hexdigest(),
    )
    problems = validate(data)
    if problems:
        raise DataError("Medabots RPG game data is inconsistent:\n  - " + "\n  - ".join(problems))
    return data


@lru_cache(maxsize=1)
def get_world_data() -> WorldData:
    """The data bundled with this APWorld, loaded once."""
    return load_world_data()
