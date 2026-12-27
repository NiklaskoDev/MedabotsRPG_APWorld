"""ROM identification, the seed identity block and the patch container (with all of its refusals)."""
import dataclasses
import os
import tempfile
import unittest
from unittest import mock

from .. import rom as rom_module
from ..data_loader import get_world_data
from ..rom import ApIdentity, MedabotsRPGProcedurePatch, collect_bug_fixes, collect_rewrites, write_patch
from ..rom_info import RomError, identify_header, identify_rom
from .support import BUG_FIX_AREA, SCRIPT_START, TEST_SCRIPT, build_rom, unverified_data, verified_data

SHIPPED = get_world_data()
UNVERIFIED = unverified_data()
VERIFIED = verified_data()
BLOCK = VERIFIED.memory_map.ap_block_offset
BLOCK_SIZE = VERIFIED.memory_map.ap_block_size


def apply_patch(rom: bytes, *, build_data=VERIFIED, installed_data=VERIFIED, allow_unverified=False,
                locations=()) -> bytes:
    """Build a patch for ``build_data``, then apply it to ``rom`` as if ``installed_data`` were installed."""
    patch = MedabotsRPGProcedurePatch(player=1, player_name="Ash")
    write_patch(patch, data=build_data, seed_name="seed-1", slot=1, player_name="Ash",
                allow_unverified=allow_unverified, locations=list(locations))
    with tempfile.TemporaryDirectory() as folder:
        patch_path, output_path = os.path.join(folder, "p.apmedabots"), os.path.join(folder, "out.gba")
        patch.write(patch_path)
        reader = MedabotsRPGProcedurePatch(patch_path)
        with mock.patch.object(MedabotsRPGProcedurePatch, "get_source_data_with_cache", classmethod(lambda cls: rom)), \
                mock.patch.object(rom_module, "get_world_data", return_value=installed_data):
            reader.patch(output_path)
        with open(output_path, "rb") as result:
            return result.read()


class TestIdentification(unittest.TestCase):
    def test_all_four_versions_are_recognised(self):
        for version in SHIPPED.rom.versions:
            rom = build_rom(version.header_id)
            self.assertEqual(identify_rom(rom, SHIPPED), version)

    def test_japanese_rom_gets_a_specific_message(self):
        with self.assertRaisesRegex(RomError, "Japanese"):
            identify_header(b"MEDACOREKBTV2222E9", SHIPPED)

    def test_medabots_ax_gets_a_specific_message(self):
        with self.assertRaisesRegex(RomError, "Medabots AX"):
            identify_header(b"MEDABOTSAXRKSVAAAA", SHIPPED)

    def test_unknown_rom_lists_supported_versions(self):
        with self.assertRaisesRegex(RomError, "Metabee Version \\(USA\\)"):
            identify_header(b"POKEMON EMER" + b"BPEE01", SHIPPED)

    def test_tiny_file(self):
        with self.assertRaisesRegex(RomError, "too small"):
            identify_rom(b"\0" * 10, SHIPPED)


class TestIdentityBlock(unittest.TestCase):
    identity = ApIdentity(3, ApIdentity.digest_seed("seed"), ApIdentity.digest_data(SHIPPED.content_hash), False, "Ash")

    def test_round_trip(self):
        raw = self.identity.pack(BLOCK_SIZE)
        self.assertEqual(len(raw), BLOCK_SIZE)
        self.assertEqual(ApIdentity.unpack(raw), self.identity)

    def test_unicode_name(self):
        identity = dataclasses.replace(self.identity, player_name="Métabée ★")
        self.assertEqual(ApIdentity.unpack(identity.pack(BLOCK_SIZE)).player_name, "Métabée ★")

    def test_unverified_flag_survives(self):
        identity = dataclasses.replace(self.identity, unverified=True)
        self.assertTrue(ApIdentity.unpack(identity.pack(BLOCK_SIZE)).unverified)

    def test_blank_memory_is_not_an_identity(self):
        self.assertIsNone(ApIdentity.unpack(bytes(BLOCK_SIZE)))
        self.assertIsNone(ApIdentity.unpack(b"\xFF" * BLOCK_SIZE))
        self.assertIsNone(ApIdentity.unpack(b""))

    def test_too_long_name_is_refused(self):
        with self.assertRaises(RomError):
            dataclasses.replace(self.identity, player_name="x" * 65).pack(BLOCK_SIZE)

    def test_digests_differ_per_seed(self):
        self.assertNotEqual(ApIdentity.digest_seed("a"), ApIdentity.digest_seed("b"))


class TestApplyingPatches(unittest.TestCase):
    def test_only_the_identity_block_and_the_bug_fix_change(self):
        rom = build_rom()
        patched = apply_patch(rom)
        changed = [i for i, (a, b) in enumerate(zip(rom, patched, strict=True)) if a != b]
        self.assertEqual(changed[0], BUG_FIX_AREA + 2)
        in_block = changed[1:]
        self.assertTrue(in_block)
        self.assertGreaterEqual(in_block[0], BLOCK)
        self.assertLess(in_block[-1], BLOCK + BLOCK_SIZE)
        identity = ApIdentity.unpack(patched[BLOCK:BLOCK + BLOCK_SIZE])
        self.assertEqual((identity.slot, identity.player_name, identity.unverified), (1, "Ash", False))
        self.assertEqual(identity.seed_digest, ApIdentity.digest_seed("seed-1"))

    def test_every_supported_version_can_be_patched(self):
        for version in SHIPPED.rom.versions:
            self.assertIsNotNone(ApIdentity.unpack(apply_patch(build_rom(version.header_id))[BLOCK:]))

    def test_already_patched_rom_is_refused(self):
        with self.assertRaisesRegex(RomError, "already has data"):
            apply_patch(apply_patch(build_rom()))

    def test_modified_memory_at_the_target_is_refused(self):
        rom = bytearray(build_rom())
        rom[BLOCK + 10] = 0x12
        with self.assertRaisesRegex(RomError, "already has data"):
            apply_patch(bytes(rom))

    def test_unsupported_rom_is_refused(self):
        with self.assertRaisesRegex(RomError, "not a supported version"):
            apply_patch(build_rom("POKEMON EMERBPEE01"))

    def test_patch_from_other_data_version_is_refused(self):
        with self.assertRaisesRegex(RomError, "Install the matching version"):
            apply_patch(build_rom(), build_data=UNVERIFIED, installed_data=VERIFIED, allow_unverified=True)

    def test_unverified_build_will_not_patch_without_opt_in(self):
        with self.assertRaisesRegex(RomError, "not been verified"):
            apply_patch(build_rom(), build_data=UNVERIFIED, installed_data=UNVERIFIED, allow_unverified=False)

    def test_unverified_build_patches_with_opt_in_and_says_so(self):
        patched = apply_patch(build_rom(), build_data=UNVERIFIED, installed_data=UNVERIFIED, allow_unverified=True)
        self.assertTrue(ApIdentity.unpack(patched[BLOCK:BLOCK + BLOCK_SIZE]).unverified)


class TestScriptRewrites(unittest.TestCase):
    """Vanilla rewards are blanked out by script number, and only where the script holds such an instruction."""

    def location(self, scripts=(TEST_SCRIPT,), opcodes=("3C",), name=None, by_version=None):
        neutralize = {"scripts": list(scripts), "opcodes": list(opcodes)}
        if by_version:
            neutralize["by_version"] = by_version
        location = dataclasses.replace(VERIFIED.locations[0], neutralize=neutralize)
        return dataclasses.replace(location, name=name) if name else location

    def rom_with_rewards(self):
        # script TEST_SCRIPT: give medal 15, a one-byte no-op, give 500 money, give medal 1
        return build_rom(scripts=bytes([0x3C, 0x0F, 0x00, 0x3A, 0x00, 0x32, 0x3C, 0x01]))

    def test_matching_instructions_are_blanked_with_no_ops(self):
        rom = self.rom_with_rewards()
        patched = apply_patch(rom, locations=[self.location()])
        start = SCRIPT_START + 0x1C
        self.assertEqual(patched[start:start + 8], bytes([0, 0, 0x00, 0x3A, 0x00, 0x32, 0, 0]))
        changed = [i for i, (a, b) in enumerate(zip(rom, patched, strict=True)) if a != b and i < BLOCK]
        self.assertEqual(changed, [BUG_FIX_AREA + 2, start, start + 1, start + 6, start + 7])

    def test_several_opcodes_and_scripts(self):
        patched = apply_patch(self.rom_with_rewards(), locations=[self.location(opcodes=("3C", "3A"))])
        self.assertEqual(patched[SCRIPT_START + 0x1C:SCRIPT_START + 0x24], bytes(8))

    def test_a_script_without_such_a_reward_stops_the_patch(self):
        with self.assertRaisesRegex(RomError, "no reward instruction"):
            apply_patch(self.rom_with_rewards(), locations=[self.location(opcodes=("38",))])

    def test_an_unknown_script_stops_the_patch(self):
        with self.assertRaisesRegex(RomError, "no event script number 7"):
            apply_patch(self.rom_with_rewards(), locations=[self.location(scripts=(7,))])

    def test_a_script_that_does_not_parse_stops_the_patch(self):
        with self.assertRaisesRegex(RomError, "Unknown opcode 0xEE.*stopped before it could damage"):
            apply_patch(build_rom(scripts=bytes([0x3C, 0x0F, 0xEE])), locations=[self.location()])

    def test_two_locations_rewriting_one_script_are_refused(self):
        with self.assertRaisesRegex(RomError, "Two locations rewrite event script 1"):
            collect_rewrites([self.location(), self.location(name="other")])

    def test_the_shipped_locations_rewrite_each_script_once(self):
        """No script is blanked by two rows, and every verified row names the scripts it blanks."""
        rewrites = collect_rewrites(list(SHIPPED.locations))
        verified = {number for loc in SHIPPED.locations if loc.verified for number, _ in loc.neutralized_scripts()}
        self.assertEqual({r["script"] for r in rewrites}, verified)
        self.assertGreaterEqual({r["script"] for r in rewrites},
                                {267, 304, 349, 1804, 2032, 2034, 865, 866, 875, 878, 879, 880, 881,
                                 893, 1503, 1509, 1549, 1550, 1552, 1736, 1766, 1767, 1768,
                                 218, 219, 220, 221, 284, 285, 286, 287, 402, 403, 780, 877, 1627, 1705, 1779, 1992,
                                 1994, 2101})

    def test_the_trainer_robattles_are_never_rewritten(self):
        """A trainer Robattle has no scripted reward (plan 011): their scripts stay vanilla and a row without
        'neutralize' adds no rewrite."""
        rewritten = {r["script"] for r in collect_rewrites(list(SHIPPED.locations))}
        self.assertEqual(rewritten & {63, 289, 290, 291, 324, 326, 328, 407}, set())
        battles = [loc for loc in SHIPPED.locations if loc.category == "battle"]
        self.assertEqual(len(battles), 8)
        self.assertEqual(collect_rewrites(battles), [])
        self.assertEqual([loc for loc in battles if loc.neutralized_scripts()], [])

    def test_nae_gift_is_blanked_in_each_game_version_where_the_giver_holds_a_reward(self):
        """218 gives nothing in Rokusho and 219 nothing in Metabee; the patch stops on a script without a reward."""
        rewrites = {r["script"]: r for r in collect_rewrites(list(SHIPPED.locations))}
        self.assertEqual(rewrites[218], {"script": 218, "opcodes": [0x38], "version": "metabee"})
        self.assertEqual(rewrites[219], {"script": 219, "opcodes": [0x38], "version": "rokusho"})
        self.assertEqual(rewrites[220], {"script": 220, "opcodes": [0x38]})
        self.assertEqual(rewrites[221], {"script": 221, "opcodes": [0x38]})

    def test_a_rewrite_for_the_other_game_version_is_skipped(self):
        """Script 1 holds a reward in this ROM, but its row says only Rokusho has one: a Metabee ROM stays as it is."""
        location = self.location(scripts=(), by_version={"rokusho": [TEST_SCRIPT]})
        metabee, rokusho = (version for version in VERIFIED.rom.versions if version.id in ("metabee_us", "rokusho_us"))
        rom = build_rom(metabee.header_id, scripts=bytes([0x3C, 0x0F]))
        self.assertEqual(apply_patch(rom, locations=[location])[SCRIPT_START:SCRIPT_START + 0x20],
                         rom[SCRIPT_START:SCRIPT_START + 0x20])
        rom = build_rom(rokusho.header_id, scripts=bytes([0x3C, 0x0F]))
        start = SCRIPT_START + 0x1C
        self.assertEqual(apply_patch(rom, locations=[location])[start:start + 2], bytes(2))

    def test_the_script_check_still_holds_for_the_game_version_it_is_listed_for(self):
        location = self.location(scripts=(), by_version={"metabee": [TEST_SCRIPT]}, opcodes=("38",))
        with self.assertRaisesRegex(RomError, "no reward instruction"):
            apply_patch(self.rom_with_rewards(), locations=[location])

    def test_a_script_of_the_other_version_is_not_even_looked_up(self):
        """A script number that does not exist is only a problem on the version that lists it."""
        location = self.location(scripts=(), by_version={"rokusho": [7]})
        self.assertIsNotNone(ApIdentity.unpack(apply_patch(self.rom_with_rewards(), locations=[location])[BLOCK:]))

    def test_one_script_in_two_rows_is_refused_also_for_a_game_version(self):
        with self.assertRaisesRegex(RomError, "Two locations rewrite event script 1"):
            collect_rewrites([self.location(), self.location(scripts=(), by_version={"rokusho": [1]}, name="other")])

    def test_the_medal_room_chest_and_the_scene_that_takes_its_money_back_are_both_blanked(self):
        """1549 gives $100 (3A) and 1552 takes it back (3B); blanking only the gift would cost the player $100."""
        rewrites = {r["script"]: r["opcodes"] for r in collect_rewrites(list(SHIPPED.locations))}
        self.assertEqual(rewrites[1549], [0x3A, 0x3B])
        self.assertEqual(rewrites[1552], [0x3A, 0x3B])

    def test_no_rewrites_means_no_script_lookup(self):
        """ROMs without a findable script bank can still be patched when nothing needs rewriting."""
        rom = bytearray(build_rom())
        rom[SCRIPT_START:SCRIPT_START + 10] = bytes(10)  # destroy the signature
        self.assertIsNotNone(ApIdentity.unpack(apply_patch(bytes(rom))[BLOCK:BLOCK + BLOCK_SIZE]))

    def test_a_missing_script_bank_stops_the_patch(self):
        rom = bytearray(self.rom_with_rewards())
        rom[SCRIPT_START - 0x8000] = 0x12  # break the bank header
        with self.assertRaisesRegex(RomError, "bank header"):
            apply_patch(bytes(rom), locations=[self.location()])


class TestBugFixes(unittest.TestCase):
    """Bugs of the English releases are repaired by replacing bytes that occur exactly once."""

    fix = SHIPPED.rom.bug_fixes["ninja_park_warehouse"]

    def assertRepaired(self, patched: bytes):
        self.assertEqual(patched[BUG_FIX_AREA:BUG_FIX_AREA + len(self.fix.replacement)], self.fix.replacement)

    def test_the_shipped_warehouse_fix_points_the_rubberobo_at_script_1964(self):
        pattern, replacement = self.fix.pattern, self.fix.replacement
        self.assertEqual(pattern, bytes.fromhex("0306AB4710100002"))
        self.assertEqual(replacement, bytes.fromhex("0306AC4710100002"))
        self.assertEqual(int.from_bytes(pattern[2:4], "little"), 0x4000 | 1963)
        self.assertEqual(int.from_bytes(replacement[2:4], "little"), 0x4000 | 1964)
        self.assertEqual([i for i, (a, b) in enumerate(zip(pattern, replacement, strict=True)) if a != b], [2])

    def test_the_warehouse_rubberobo_is_repaired(self):
        self.assertRepaired(apply_patch(build_rom()))

    def test_every_supported_version_is_repaired(self):
        for version in SHIPPED.rom.versions:
            with self.subTest(version=version.id):
                self.assertRepaired(apply_patch(build_rom(version.header_id)))

    def test_repair_and_reward_rewrites_together(self):
        rewards = TestScriptRewrites()
        patched = apply_patch(rewards.rom_with_rewards(), locations=[rewards.location()])
        start = SCRIPT_START + 0x1C
        self.assertEqual(patched[start:start + 8], bytes([0, 0, 0x00, 0x3A, 0x00, 0x32, 0, 0]))
        self.assertRepaired(patched)

    def test_missing_bytes_stop_the_patch(self):
        with self.assertRaisesRegex(RomError, "bug fix 'ninja_park_warehouse' repairs were not found.*"
                                              "stopped before it could damage"):
            apply_patch(build_rom(bug_fixes=False))

    def test_bytes_found_twice_stop_the_patch(self):
        rom = bytearray(build_rom())
        rom[BUG_FIX_AREA + 0x100:BUG_FIX_AREA + 0x100 + len(self.fix.pattern)] = self.fix.pattern
        with self.assertRaisesRegex(RomError, "occur more than once"):
            apply_patch(bytes(rom))

    def test_an_already_repaired_rom_is_refused(self):
        rom = bytearray(build_rom())
        rom[BUG_FIX_AREA:BUG_FIX_AREA + len(self.fix.replacement)] = self.fix.replacement
        with self.assertRaisesRegex(RomError, "not found"):
            apply_patch(bytes(rom))

    def test_data_without_bug_fixes_leaves_the_rom_alone(self):
        data = dataclasses.replace(VERIFIED, rom=dataclasses.replace(VERIFIED.rom, bug_fixes={}))
        rom = build_rom(bug_fixes=False)
        patched = apply_patch(rom, build_data=data, installed_data=data)
        changed = [i for i, (a, b) in enumerate(zip(rom, patched, strict=True)) if a != b]
        self.assertTrue(changed)
        self.assertGreaterEqual(changed[0], BLOCK)
        self.assertLess(changed[-1], BLOCK + BLOCK_SIZE)

    def test_collect_bug_fixes_lists_hex(self):
        self.assertEqual(collect_bug_fixes(SHIPPED.rom), [
            {"name": "ninja_park_warehouse", "find": "0306AB4710100002", "replace": "0306AC4710100002"}])

