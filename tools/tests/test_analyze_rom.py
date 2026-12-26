import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import analyze_rom
from worlds.medabots_rpg.data_loader import get_world_data
from worlds.medabots_rpg.rom_info import RomError
from worlds.medabots_rpg.test.support import SCRIPT_START, TEST_SCRIPT, build_rom

DATA = get_world_data()
BATTLES = next(v for v in DATA.rom.versions if v.id == "metabee_us").battles_offset
RECORDS = BATTLES - 0x3000


def battle_record(character, bots):
    record = bytearray(40)
    record[0], record[2] = character, len(bots)
    for index, (head, right, left, legs, medal, level) in enumerate(bots):
        record[4 + index * 12:4 + index * 12 + 6] = bytes([head, right, left, legs, medal, level])
    return bytes(record)


def rom_with_content():
    # at script offset 0x1C: give medal 15, no-op, give medal 1; later a second 0x3C
    rom = bytearray(build_rom(scripts=bytes([0x3C, 0x0F, 0x00, 0x3C, 0x01, 0x00, 0x00, 0x3C, 0x1B])))
    # the battle table holds pointers; every battle points at the same record here
    record = battle_record(0x13, [(0, 0, 0, 0, 1, 5), (120, 120, 120, 120, 0, 9)])
    rom[RECORDS:RECORDS + 40] = record
    for index in range(245):
        rom[BATTLES + 4 * index:BATTLES + 4 * index + 4] = (0x08000000 + RECORDS).to_bytes(4, "little")
    return bytes(rom)


class TestAnalysis(unittest.TestCase):
    report = analyze_rom.analyze(rom_with_content())

    def test_version_and_tables(self):
        self.assertEqual(self.report["rom"]["id"], "metabee_us")
        self.assertEqual(self.report["tables"]["event_scripts"], hex(SCRIPT_START).upper().replace("0X", "0x"))
        self.assertIsNone(self.report["tables"]["part_table"])

    def test_give_medal_instructions_are_listed_with_names_and_offsets(self):
        found = [(m["script_offset"], m["medal"]) for m in self.report["scripts"]["give_medal"]]
        self.assertEqual(found, [("0x1C", "Bat"), ("0x1F", "Kabuto"), ("0x23", "?")])

    def test_script_walk_completes_on_a_clean_region(self):
        scripts = self.report["scripts"]
        self.assertIsNone(scripts["stopped_early"])
        self.assertGreater(scripts["instruction_count"], 1000)
        self.assertEqual(scripts["opcode_histogram"]["0x3C"], 3)

    def test_reward_scripts_are_listed_by_script_number(self):
        rewards = analyze_rom.analyze(build_rom(scripts=bytes([0x3C, 0x0F, 0x3A, 0x01, 0xF4, 0x13, 0x00, 0x01])))
        listed = rewards["reward_scripts"]
        self.assertEqual(listed["count"], 3)
        self.assertEqual(listed["scripts"], [{"script": TEST_SCRIPT, "rewards": ["medal Bat", "money 5000"],
                                              "sets_flags": [1], "sets_own_flag": True}])

    def test_battles_are_decoded_with_names(self):
        first = self.report["battles"][0]
        self.assertEqual(first["character"], "Dr. Aki")
        self.assertEqual(first["bots"][0]["head"], "Psycho Missile")
        self.assertEqual(first["bots"][0]["medal"], "Kabuto")
        self.assertEqual(first["bots"][0]["medal_level"], 5)
        self.assertEqual(first["bots"][1]["head"], "(none)", "the 'no part' ID")
        self.assertEqual(len(self.report["battles"]), 245)

    def test_identity_block_and_blank_runs(self):
        self.assertTrue(self.report["identity_block"]["blank"])
        lengths = [int(run["length"], 16) for run in self.report["blank_runs"]]
        self.assertTrue(lengths)
        self.assertEqual(lengths, sorted(lengths, reverse=True))

    def test_a_used_identity_block_is_detected(self):
        rom = bytearray(rom_with_content())
        rom[DATA.memory_map.ap_block_offset + 3] = 0x12
        self.assertFalse(analyze_rom.analyze(bytes(rom))["identity_block"]["blank"])

    def test_watched_opcode_context(self):
        report = analyze_rom.analyze(rom_with_content(), watch_opcodes=(0x3C,))
        hit = report["scripts"]["watched"]["0x3C"][0]
        self.assertEqual((hit["script_offset"], hit["raw"], hit["after"][:2]), ("0x1C", "3c0f", "00"))

    def test_unparseable_scripts_are_reported_not_fatal(self):
        report = analyze_rom.analyze(build_rom(scripts=bytes([0xEE])))
        self.assertIn("0xEE", report["scripts"]["stopped_early"])

    def test_blank_run_finder(self):
        data = bytes([1]) + bytes(300) + bytes([2]) + bytes(10) + bytes([3]) + bytes(500)
        runs = analyze_rom.blank_runs(data, minimum=256)
        self.assertEqual([r["length"] for r in runs], ["0x1F4", "0x12C"])


class TestCommandLine(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = analyze_rom.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def test_summary_and_json_report(self):
        with tempfile.TemporaryDirectory() as folder:
            rom, report = Path(folder, "game.gba"), Path(folder, "report.json")
            rom.write_bytes(rom_with_content())
            code, output, _ = self.run_main(rom, "--json", report, "--opcode", "0x3C")
            saved = json.loads(report.read_text())
        self.assertEqual(code, 0)
        self.assertIn("Medabots: Metabee Version (USA)", output)
        self.assertIn("'Give medal' instructions: 3", output)
        self.assertIn("Opcode 0x3C: 3 occurrences", output)
        self.assertIn("blank, usable", output)
        self.assertEqual(saved["rom"]["id"], "metabee_us")

    def test_unsupported_rom_is_a_clean_error(self):
        with tempfile.TemporaryDirectory() as folder:
            rom = Path(folder, "other.gba")
            rom.write_bytes(build_rom("POKEMON EMERBPEE01"))
            code, _, error = self.run_main(rom)
        self.assertEqual(code, 1)
        self.assertIn("not a supported version", error)

    def test_missing_file_is_a_clean_error(self):
        code, _, error = self.run_main("/nonexistent/game.gba")
        self.assertEqual(code, 1)
        self.assertIn("error:", error)


PART_TABLE = 0x200000
FEMALE_MODELS = {m for m in range(1, len(DATA.tables.bots)) if m % 5 == 0} | {DATA.tables.bots.index("Aquacrown")}
"""Model 0 stays male: the table's signature starts with its first record, whose gender byte is 0."""


def rom_with_part_table(order="slot_major", odd_one_out=None):
    """A ROM whose part table gives gender 1 to FEMALE_MODELS and 0 to the rest, in the given record order."""
    bots, slots = len(DATA.tables.bots), 4
    rom = bytearray(build_rom())
    signature = DATA.rom.signatures["part_table"].pattern
    for model in range(bots):
        for slot in range(slots):
            index = model * slots + slot if order == "model_major" else slot * bots + model
            record = bytearray(16)
            record[analyze_rom.GENDER_BYTE] = 1 if model in FEMALE_MODELS else 0
            if (model, slot) == odd_one_out:
                record[analyze_rom.GENDER_BYTE] ^= 1
            rom[PART_TABLE + 16 * index:PART_TABLE + 16 * index + 16] = record
    rom[PART_TABLE:PART_TABLE + len(signature)] = signature
    return bytes(rom)


class TestPartGenders(unittest.TestCase):
    def expected(self):
        return ["female" if m in FEMALE_MODELS else "male" for m in range(len(DATA.tables.bots))]

    def test_genders_are_read_in_either_record_order(self):
        for order in ("model_major", "slot_major"):
            genders = analyze_rom.part_genders(rom_with_part_table(order), DATA)
            self.assertEqual(genders["order"], order)
            self.assertEqual(genders["bot_genders"], self.expected())
            self.assertEqual(genders["references"]["Aquacrown"], {"found": "female", "expected": "female"})

    def test_a_model_whose_parts_disagree_is_reported_not_guessed(self):
        metabee = DATA.tables.bots.index("Metabee")
        genders = analyze_rom.part_genders(rom_with_part_table(odd_one_out=(metabee, 2)), DATA)
        self.assertNotIn("bot_genders", genders)
        self.assertIn("Metabee", genders["error"])

    def test_a_missing_table_is_reported(self):
        genders = analyze_rom.analyze(rom_with_content())["part_genders"]
        self.assertEqual(genders, {"table": None, "error": "the part table was not found"})

    def test_the_summary_prints_the_list_to_paste(self):
        report = analyze_rom.analyze(rom_with_part_table())
        summary = analyze_rom.render_summary(report)
        self.assertIn("slot major order", summary)
        self.assertIn(json.dumps(self.expected()), summary)
        self.assertIn("Aquacrown female", summary)
        self.assertNotIn("EXPECTED", summary)


VERSION = next(v for v in DATA.rom.versions if v.id == "metabee_us")
EMPTY_LIST = 0x500000
LISTS = 0x500100
STEP, FLAG_13 = 0x8000, 0x2000


def object_record(x, y, word, mask):
    return bytes([x, y]) + word.to_bytes(2, "little") + bytes(2) + mask.to_bytes(2, "little")


def rom_with_objects(lists, **kwargs):
    """A ROM whose 190 object lists are empty except for ``lists`` (map number -> records, ending in ``0xFF``)."""
    rom = bytearray(build_rom(**kwargs))
    rom[EMPTY_LIST] = 0xFF
    pointers = {map_index: 0x08000000 + EMPTY_LIST for map_index in range(analyze_rom.OBJECT_LISTS)}
    for position, (map_index, records) in enumerate(lists.items()):
        start = LISTS + 0x100 * position
        rom[start:start + 8 * len(records) + 1] = b"".join(records) + b"\xFF"
        pointers[map_index] = 0x08000000 + start
    for map_index, pointer in pointers.items():
        at = VERSION.object_table_offset + 4 * map_index
        rom[at:at + 4] = pointer.to_bytes(4, "little")
    return bytes(rom)


class TestMapObjects(unittest.TestCase):
    def test_objects_are_decoded_by_script_number(self):
        rom = rom_with_objects({
            5: [object_record(3, 4, STEP | 267, 0b1000000110), object_record(9, 9, 300, 0b1)],
            7: [object_record(1, 2, 267, 0b11)],
        })
        found = analyze_rom.map_objects(rom, DATA, VERSION)
        self.assertEqual(sorted(found), [267, 300])
        self.assertEqual(found[267], [
            {"map": 5, "map_name": DATA.tables.maps[5], "x": 3, "y": 4, "step": True, "chapters": [1, 2, 9]},
            {"map": 7, "map_name": DATA.tables.maps[7], "x": 1, "y": 2, "step": False, "chapters": [0, 1]},
        ])

    def test_an_object_flag_is_not_part_of_the_script_number(self):
        """The six Nae medals (scripts 236-241) carry 0x2000 in the game."""
        found = analyze_rom.map_objects(rom_with_objects({5: [object_record(1, 1, FLAG_13 | 236, 1)]}), DATA, VERSION)
        self.assertEqual(list(found), [236])
        self.assertFalse(found[236][0]["step"])

    def test_a_pointer_outside_the_rom_means_a_wrong_table_offset(self):
        rom = bytearray(rom_with_objects({}))
        at = VERSION.object_table_offset + 4 * 3
        rom[at:at + 4] = (0x0A000000).to_bytes(4, "little")
        with self.assertRaisesRegex(RomError, "object list of map 3.*metabee_us"):
            analyze_rom.map_objects(bytes(rom), DATA, VERSION)

    def test_a_list_that_runs_off_the_end_of_the_file_is_an_error_not_an_index_error(self):
        """The list of map 3 starts near the end of the file: whole records without an end marker, or a cut-off one."""
        for tail in (object_record(1, 1, 5, 1), object_record(1, 1, 5, 1)[:5]):
            with self.subTest(tail_bytes=len(tail)):
                rom = bytearray(rom_with_objects({}))
                at = VERSION.object_table_offset + 4 * 3
                rom[at:at + 4] = (analyze_rom.ROM_BASE + len(rom)).to_bytes(4, "little")
                with self.assertRaisesRegex(RomError, "map 3.*runs past the end of the file"):
                    analyze_rom.map_objects(bytes(rom) + tail, DATA, VERSION)

    def test_the_shipped_offsets_are_hex_strings_for_every_version(self):
        self.assertEqual({v.id: v.object_table_offset for v in DATA.rom.versions},
                         {"metabee_us": 0x483780, "metabee_eu": 0x483234, "rokusho_us": 0x4837A0,
                          "rokusho_eu": 0x483254})


SETS_OWN_FLAG = bytes([0x3A, 0x00, 0x0A, 0x13, 0x00, 0x01, 0x06])
EXTRA = (
    bytes([0x13, 0x00, 0x01, 0x06]),                                  # 3: sets flag 1
    bytes([0x12, 0x00, 0x01, 0x06]),                                  # 4: clears flag 1
    bytes([0x4B, 0x29, 0x00, 0x19, 0x3C, 0x02, 0x06]),                # 5: item test, then a medal
    bytes([0x3B, 0x00, 0x0A, 0x6B, 0x03, 0x13, 0x00, 0x07, 0x17, 0x00, 0x09, 0x02, 0x06]),  # 6: money, chapter, flags
    bytes([0x2E, 0x0D, 0x00, 0x19, 0x38, 0x0F, 0x00, 0x01, 0x4C, 0x01, 0x02, 0x03, 0x06]),  # 7: part tests
    bytes([0xEE]),                                                    # 8: does not parse
    bytes([0x06]),                                                    # 9: the last script (the one before ends here)
)


def report_rom(lists=None):
    return rom_with_objects(lists or {29: [object_record(7, 7, TEST_SCRIPT, 0b11)]}, scripts=SETS_OWN_FLAG,
                            extra_scripts=EXTRA)


class TestLocationReport(unittest.TestCase):
    report = {entry["script"]: entry for entry in analyze_rom.location_report(report_rom(), DATA, range(1, 10))}

    def test_a_plain_pickup(self):
        entry = self.report[TEST_SCRIPT]
        self.assertTrue(entry["parses"])
        self.assertEqual(entry["rewards"], [{"opcode": "0x3A", "operands": "000a", "description": "money 100"}])
        self.assertEqual(entry["conditions"], [])
        self.assertTrue(entry["sets_own_flag"])
        self.assertEqual(entry["objects"][0]["map_name"], DATA.tables.maps[29])
        self.assertEqual(entry["objects"][0]["chapters"], [0, 1])
        self.assertEqual(entry["problems"], [])

    def test_other_scripts_that_set_or_clear_the_flag_are_listed(self):
        entry = self.report[TEST_SCRIPT]
        self.assertEqual(entry["set_by"], [3])
        self.assertEqual(entry["cleared_by"], [4])

    def test_a_test_before_the_reward_is_listed(self):
        """Script 534 of the game is a trade: it tests item 0x29 and only then pays out."""
        self.assertEqual(self.report[5]["conditions"], [{"kind": "item", "opcode": "0x4B", "raw": "4b290019"}])
        self.assertEqual(self.report[5]["rewards"][0]["description"], "medal Tortoise")

    def test_part_tests_are_listed_and_tests_after_the_reward_are_not(self):
        self.assertEqual([c["raw"] for c in self.report[7]["conditions"]], ["2e0d0019"])
        self.assertEqual(self.report[7]["conditions"][0]["kind"], "part")

    def test_other_flags_money_and_chapter(self):
        entry = self.report[6]
        self.assertTrue(entry["takes_money"])
        self.assertTrue(entry["sets_chapter"])
        self.assertEqual(entry["other_flags"], [7, 9])
        self.assertEqual(self.report[TEST_SCRIPT]["other_flags"], [])

    def test_a_value_set_by_opcode_0x17_counts_as_setting_the_flag(self):
        values = analyze_rom.location_report(report_rom(), DATA, [9])
        self.assertEqual(values[0]["set_by"], [6])
        self.assertEqual(values[0]["own_values"], [])

    def test_a_script_that_does_not_parse_is_reported(self):
        self.assertFalse(self.report[8]["parses"])
        self.assertEqual(self.report[8]["problems"], ["the script does not parse"])

    def test_an_expected_reward_opcode_that_does_not_occur_is_reported(self):
        entries = analyze_rom.location_report(report_rom(), DATA, [TEST_SCRIPT], {TEST_SCRIPT: {0x3A, 0x3C, 0x38}})
        self.assertEqual(entries[0]["problems"], ["missing reward opcode 0x38", "missing reward opcode 0x3C"])

    def test_a_script_that_does_not_exist_is_reported(self):
        entries = analyze_rom.location_report(report_rom(), DATA, [4000])
        self.assertEqual(entries, [{"script": 4000, "parses": False, "problems": ["there is no script 4000"]}])

    def test_nothing_to_report_needs_no_script_bank(self):
        self.assertEqual(analyze_rom.location_report(b"", DATA, []), [])

    def test_every_script_a_row_blanks_is_expected_with_its_opcodes(self):
        wanted = analyze_rom.location_scripts(DATA, VERSION)
        self.assertEqual(wanted[1971], {0x3A, 0x38})
        self.assertEqual({n: wanted[n] for n in range(236, 242)}, dict.fromkeys(range(236, 242), {0x3C}))
        self.assertTrue({267, 304, 349, 1804, 2032, 2034, 865, 866, 875, 878, 879, 880, 881} <= wanted.keys())

    def test_a_script_that_only_one_game_version_rewards_is_expected_in_that_version_only(self):
        """Nae's givers: 218 holds the part reward in Metabee only, 219 in Rokusho only; 220 and 221 in both."""
        rokusho = next(v for v in DATA.rom.versions if v.version == "rokusho")
        metabee_wants, rokusho_wants = (analyze_rom.location_scripts(DATA, v) for v in (VERSION, rokusho))
        self.assertEqual([n in metabee_wants for n in (218, 219, 220, 221)], [True, False, True, True])
        self.assertEqual([n in rokusho_wants for n in (218, 219, 220, 221)], [False, True, True, True])
        self.assertEqual(metabee_wants[218], {0x38})


class TestLocationReportCommandLine(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = analyze_rom.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def run_on_rom(self, *args):
        with tempfile.TemporaryDirectory() as folder:
            rom = Path(folder, "game.gba")
            rom.write_bytes(report_rom())
            return self.run_main(rom, *args)

    def test_scripts_are_printed_with_their_tests_and_objects(self):
        code, output, _ = self.run_on_rom("--scripts", "1,5")
        self.assertEqual(code, 0)
        self.assertIn("Script report (2 scripts)", output)
        self.assertIn("tests before the reward: item 4b290019", output)
        self.assertIn("tests before the reward: none", output)
        self.assertIn(f"object on map 29 ({DATA.tables.maps[29]}) at (7,7), chapters 0-1", output)

    def test_locations_check_every_blanked_script(self):
        code, output, _ = self.run_on_rom("--locations")
        self.assertEqual(code, 0)
        self.assertIn("there is no script 236", output, "the synthetic ROM holds only a few scripts")

    def test_the_json_report_holds_the_script_entries(self):
        with tempfile.TemporaryDirectory() as folder:
            rom, report = Path(folder, "game.gba"), Path(folder, "report.json")
            rom.write_bytes(report_rom())
            self.run_main(rom, "--scripts", "5", "--json", report)
            saved = json.loads(report.read_text())
        self.assertEqual(saved["locations"][0]["conditions"][0]["raw"], "4b290019")

    def test_a_bad_script_list_is_a_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            analyze_rom.main(["game.gba", "--scripts", "12,x"])

    def test_a_wrong_object_table_is_a_clean_error(self):
        with tempfile.TemporaryDirectory() as folder:
            rom = Path(folder, "game.gba")
            rom.write_bytes(build_rom(scripts=SETS_OWN_FLAG))  # no object lists at all: pointers read as 0
            code, _, error = self.run_main(rom, "--scripts", "1")
        self.assertEqual(code, 1)
        self.assertIn("object list of map 0", error)
