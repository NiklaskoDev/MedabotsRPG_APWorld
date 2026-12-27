"""The shipped game data must be consistent and its permanent IDs must never change."""
import copy
import unittest
from collections import Counter

from ..data_loader import DataError, DictDataSource, get_world_data, load_world_data
from ..items import item_name_groups
from .support import (
    AFTER_ENDING_IDS,
    LARGE_POUCH,
    MEDIUM_POUCH,
    MISSABLE_IDS,
    SMALL_POUCH,
    TRAINER_ROBATTLE_IDS,
    genderless_data,
    raw_data,
)


class TestShippedData(unittest.TestCase):
    data = get_world_data()

    def test_documented_table_sizes(self):
        tables = self.data.tables
        self.assertEqual(len(tables.bots), 120)
        self.assertEqual(len(tables.parts), 120)
        self.assertEqual(len(tables.medals), 30)
        self.assertEqual(len(tables.maps), 192)
        self.assertEqual(len(tables.characters), 96)
        self.assertEqual(len(tables.opcode_lengths), 137)
        self.assertEqual(tables.opcode_lengths[0x3C], 2)  # "give medal"

    def test_the_right_locker_trade_needs_a_spreader(self):
        """Script 606 only trades for a Spreader (Churlybear head, model 13 slot 0) and takes it (play-test)."""
        location = next(loc for loc in self.data.locations if loc.id == 20006)
        self.assertEqual(location.requires, "Head: Spreader (Churlybear)")
        spreader = self.data.item_by_name[location.requires]
        self.assertEqual((spreader.data["model"], spreader.data["slot"]), (13, 0))

    def test_the_ninja_park_prize_waits_for_a_finished_tour(self):
        """Script 157 (the ending) marks event 1971 done, only a tour also sets 2018 (play-test D3)."""
        prize = next(loc for loc in self.data.locations if loc.id == 20013)
        self.assertEqual(prize.detect, {"type": "all", "of": [{"type": "event", "flag": 2018},
                                                              {"type": "event", "flag": 1971}]})
        self.assertEqual(prize.requires, "Story Complete")
        self.assertTrue(prize.after_goal)

    def test_the_spots_after_the_ending_are_exactly_those_the_story_opens_late(self):
        """20013 (the park exists in chapter 9 only), the base entrance (a guard wants the rally badge of chapter 9, the
        statue stays shut before), the water maze (open water, no Periscope before), the Docks Warehouse (the sailor
        leaves in chapter 9), the Ball Room and the Ninja House (both objects exist in chapter 9 only)."""
        after = {loc.id for loc in self.data.locations if loc.after_goal}
        self.assertEqual(after, AFTER_ENDING_IDS)
        for loc in self.data.locations:
            self.assertEqual(loc.after_goal, loc.requires == "Story Complete", loc.name)

    def test_item_counts(self):
        kinds = [item.kind for item in self.data.items]
        self.assertEqual(kinds.count("part"), 480)
        self.assertEqual(kinds.count("medal"), 30)

    def test_permanent_ids_do_not_change(self):
        """These IDs are baked into multiworlds and player saves. Renumbering one breaks every existing seed."""
        by_name = self.data.item_by_name
        self.assertEqual(by_name["Head: Psycho Missile (Noctobat)"].id, 10000)
        self.assertEqual(by_name["Right Arm: Electo Missile (Noctobat)"].id, 10001)
        self.assertEqual(by_name["Medal: Kuwagata"].id, 11000)
        self.assertEqual(by_name["Medal: Kabuto"].id, 11001)
        self.assertEqual(by_name["Money Pouch (Small)"].id, 12001)
        self.assertEqual(by_name["Money Drain Trap"].id, 13001)
        self.assertEqual(self.data.location_by_name["Research Center - Nae's Medal Room Medal"].id, 20001)
        self.assertEqual(self.data.location_by_name["Odoro Marsh - Squidguts Battle Reward"].id, 20003)
        self.assertEqual(self.data.location_by_name["Riverview - Old Factory Medal"].id, 20014)
        self.assertEqual(self.data.location_by_name["Castle - Deep Cellar Pickup 1"].id, 20030)
        self.assertEqual(self.data.location_by_name["Rubberobo Base - Entrance Pickup 1"].id, 20024)
        self.assertEqual(self.data.location_by_name["Castle - Deep Cellar Medal"].id, 20038)
        self.assertEqual(self.data.location_by_name["Kodine Kingdom - Water Maze Pickup 3"].id, 20044)
        self.assertEqual(self.data.location_by_name["Riverview - Docks Warehouse Pickup 1"].id, 20015)
        self.assertEqual(self.data.location_by_name["Fort Fiyun - Big Cave Maze Battle Reward (Gillgirl)"].id, 20056)
        self.assertEqual(self.data.location_by_name["Mt. Odori - Kannie's Big Box"].id, 20059)
        self.assertEqual(self.data.location_by_name["Mt. Odori - Kannie's Small Box"].id, 20062)
        self.assertEqual(self.data.location_by_name["Riverview - School Ground Left Classroom Robattle"].id, 20201)
        self.assertEqual(self.data.location_by_name["Mt. Odori - Up From Old Woman House Robattle"].id, 20208)

    def test_ids_of_dropped_candidates_stay_unused(self):
        """20019, 20022, 20029 and 20037 hold parts that other scripts test, 20023 is a trade for a chapter 9 item and
        20045-20050 and 20052 are items that other scripts test or take, or that cannot be detected or made up
        (plan 010)."""
        used = {loc.id for loc in self.data.locations}
        reserved = {20019, 20022, 20023, 20029, 20037, *range(20045, 20051), 20052}
        self.assertEqual(used & reserved, set())

    def test_verified_locations_per_category(self):
        """Fails when a row silently moves category or a verified row is added without updating the count."""
        verified = Counter(loc.category for loc in self.data.locations if loc.verified)
        self.assertEqual(dict(verified), {"medal": 5, "chest": 34, "boss": 4, "minigame": 2,
                                    "npc_gift": 3, "battle": 8})

    def test_the_missable_locations_are_exactly_those_that_can_be_left_behind(self):
        """Chapter mask of the map object (analyze_rom.py --locations): 20002 chapter 2, 20004 chapters 3 and 9, 20006
        chapter 3, 20008-20012 chapter 5. 20020 is reached by a ferry of chapter 2 (later only with the Periscope of
        chapter 8). 20038 exists in chapter 8 only (a step trigger that can be passed by), 20039 and 20040 in chapter
        5 only (the medal room chests). 20059 and 20062 (Kannie's boxes, chapters 2 to 8) and 20060 (Nae's gift,
        chapters 4 and 8) cannot be counted on either, and 20061 lies on 20020's island. 20208 (a trainer Robattle)
        lies on the land part of a map that is reached only by water, like 20020. The rest exist until the ending or
        are forced by the story."""
        missable = {loc.id for loc in self.data.locations if loc.missable}
        self.assertEqual(missable, MISSABLE_IDS)
        self.assertEqual(len(missable), 17)

    def test_the_late_game_spots_sit_in_the_areas_of_their_chapter(self):
        """Their maps lie in the Fort Fiyun and Castle areas, but the objects exist from chapter 7 and 8 on. The
        battle in the castle's cellar and the one in the deep cellar are chapter 8 as well; Nae's gift starts in
        chapter 4, in Medaropolis, while its map lies in Riverview."""
        regions = {loc.id: (loc.area, loc.region) for loc in self.data.locations if loc.region != loc.area}
        fort = ("Fort Fiyun", "Fort Fiyun Return")
        castle = ("Castle", "Castle Finale")
        self.assertEqual(regions, {20026: fort, 20027: fort, 20028: fort, **dict.fromkeys(range(20030, 20037), castle),
                                   20038: castle, 20057: castle, 20058: castle, 20060: ("Riverview", "Medaropolis")})

    def test_a_location_without_a_region_sits_in_the_area_of_its_map(self):
        locker = self.data.location_by_name["Medabot Island - Surprise Site Right Locker"]
        self.assertEqual((locker.area, locker.region), ("Medabot Island", "Medabot Island"))

    def test_the_water_maze_spots_without_a_done_flag_are_detected_by_the_events_value(self):
        """Scripts 1766 and 1767 set no done flag, only the value 1 of their event (measured, plan 010 stage 2)."""
        for location_id, script in ((20042, 1766), (20044, 1767)):
            loc = next(loc for loc in self.data.locations if loc.id == location_id)
            self.assertEqual(loc.detect, {"type": "event_value", "flag": script, "value": 1})
            self.assertEqual(loc.neutralize, {"scripts": [script], "opcodes": ["38"]})

    def test_the_pickups_that_set_no_done_flag_are_detected_by_the_events_value(self):
        """1779, 1705, 1994 and 2101 only raise their event's value to 1 (measured, plan 010 stage 3)."""
        for location_id, script in ((20051, 1779), (20053, 1705), (20054, 1994), (20061, 2101)):
            loc = next(loc for loc in self.data.locations if loc.id == location_id)
            self.assertEqual(loc.detect, {"type": "event_value", "flag": script, "value": 1}, loc.name)
            self.assertEqual(loc.neutralize["scripts"], [script], loc.name)

    def test_the_ball_room_medal_blanks_only_the_medal_and_leaves_the_fiyun_stone_alone(self):
        """1705 tests the stone and takes it (opcodes 4B and 37). Only 3C is blanked: the stone stays vanilla, and the
        exception to the rule against trades holds because script 1948 offers the stone in chapters 7 to 9 (D11)."""
        medal = next(loc for loc in self.data.locations if loc.id == 20053)
        self.assertEqual(medal.neutralize, {"scripts": [1705], "opcodes": ["3C"]})

    def test_the_boss_rewards_are_detected_by_their_own_done_flag_and_blank_the_part(self):
        for location_id, script in ((20056, 1627), (20057, 780), (20058, 877)):
            loc = next(loc for loc in self.data.locations if loc.id == location_id)
            self.assertEqual(loc.category, "boss", loc.name)
            self.assertEqual(loc.detect, {"type": "event", "flag": script}, loc.name)
            self.assertEqual(loc.neutralize, {"scripts": [script], "opcodes": ["38"]}, loc.name)

    def test_kannies_boxes_need_the_done_bit_and_the_scene_value_of_event_399(self):
        """Script 104 sets both done bits before the scene and 397 clears them and sets 399 to 3: the done bit alone
        would report a false check early in chapter 2. The small box holds no part, so it blanks no 38."""
        big, small = (next(loc for loc in self.data.locations if loc.id == i) for i in (20059, 20062))
        for loc, box in ((big, 402), (small, 403)):
            self.assertEqual(loc.detect, {"type": "all", "of": [{"type": "event", "flag": box},
                                                                {"type": "event_value", "flag": 399, "value": 3}]})
            self.assertEqual(loc.category, "npc_gift", loc.name)
        self.assertEqual(big.neutralize, {"scripts": [402], "opcodes": ["3D", "38", "3A"]})
        self.assertEqual(small.neutralize, {"scripts": [403], "opcodes": ["3D", "3A"]})

    def test_nae_gift_is_detected_by_event_171_and_blanks_each_giver_in_the_version_that_has_one(self):
        """Every giver sets event 171 to its own value (1 to 4) and nothing else writes it. 218 gives nothing in
        Rokusho and 219 nothing in Metabee, so those two are blanked per game version."""
        gift = next(loc for loc in self.data.locations if loc.id == 20060)
        self.assertEqual(gift.detect, {"type": "event_value", "flag": 171, "value": 1})
        self.assertEqual(gift.neutralize, {"scripts": [220, 221], "by_version": {"metabee": [218], "rokusho": [219]},
                                           "opcodes": ["38"]})
        self.assertEqual(sorted(gift.neutralized_scripts(), key=str),
                         sorted([(220, None), (221, None), (218, "metabee"), (219, "rokusho")], key=str))

    def test_the_medal_room_chest_is_blanked_with_the_scene_that_takes_its_money_back(self):
        """Script 1549 gives $100 and arms the step scene 1552, which takes $100 back (opcode 3B). Blanking only the
        gift would let the scene take $100 of the player's own money."""
        chest = next(loc for loc in self.data.locations if loc.id == 20039)
        self.assertEqual(chest.neutralize, {"scripts": [1549, 1552], "opcodes": ["3A", "3B"]})
        self.assertEqual(chest.detect, {"type": "event", "flag": 1549})

    def test_an_event_detection_names_the_script_that_sets_the_flag(self):
        """Script n owns event n. Exception: 20001 (six medals share event 230). A trainer Robattle has no neutralize
        entry, so it names its own script."""
        raw_scripts = {row["id"]: row.get("script") for row in raw_data()["locations"]["locations"]}
        for loc in self.data.locations:
            if loc.verified and loc.id != 20001 and loc.detect["type"] == "event":
                scripts = [raw_scripts[loc.id]] if loc.category == "battle" else loc.neutralize["scripts"]
                self.assertIn(loc.detect["flag"], scripts, loc.name)

    def test_every_map_belongs_to_exactly_one_area(self):
        for map_name in self.data.tables.maps:
            owners = [a.name for a in self.data.areas if a.owns_map(map_name)]
            self.assertEqual(len(owners), 1, f"{map_name!r} -> {owners}")

    def test_names_are_clean(self):
        for name in [i.name for i in self.data.items] + [loc.name for loc in self.data.locations]:
            self.assertEqual(name, name.strip())
            self.assertNotIn("  ", name)
            self.assertLessEqual(len(name), 80, name)

    def test_money_pouches_match_the_games_own_rewards(self):
        """Money is stored in cents. Chests give $1 to $50, the best prize $200, and a scripted part sale costs $50 to
        $100 a part, so the pouches add $10, $50 and $200 (the wallet holds $999.99)."""
        amounts = {i.name: i.data["effect"]["amount"] for i in self.data.items if i.kind == "consumable"}
        self.assertEqual(amounts, {"Money Pouch (Small)": SMALL_POUCH, "Money Pouch (Medium)": MEDIUM_POUCH,
                                   "Money Pouch (Large)": LARGE_POUCH})
        self.assertEqual((SMALL_POUCH, MEDIUM_POUCH, LARGE_POUCH), (1000, 5000, 20000))
        self.assertLess(LARGE_POUCH, self.data.memory_map.tables["money"].maximum)

    def test_the_calibrated_world_is_verified(self):
        """Memory map, every existing location and the ending event are confirmed in the game."""
        self.assertTrue(self.data.memory_map.verified)
        self.assertTrue(all(loc.verified or loc.absent for loc in self.data.locations))
        self.assertEqual(dict(self.data.goal_detect), {"type": "event", "flag": 147})
        self.assertEqual(self.data.goal_status, "verified")
        self.assertTrue(self.data.is_verified)

    def test_a_candidate_goal_keeps_the_world_unverified(self):
        """The goal drives the generation gate like the locations do."""
        raw = copy.deepcopy(raw_data())
        raw["regions"]["goal_status"] = "candidate"
        self.assertFalse(load_world_data(DictDataSource(raw)).is_verified)

    def test_verified_locations_detect_and_neutralize(self):
        """Every verified location says how it is seen and which vanilla reward the patch removes. A trainer Robattle
        has no scripted reward, so it has no neutralize entry (and no other row may lack one)."""
        verified = [loc for loc in self.data.locations if loc.verified]
        self.assertTrue(verified)
        for loc in verified:
            self.assertIsNotNone(loc.detect, loc.name)
            if loc.category == "battle":
                self.assertIsNone(loc.neutralize, loc.name)
            else:
                self.assertIsNotNone(loc.neutralize, loc.name)

    def test_trainer_robattles_are_detected_by_their_own_event_and_blank_nothing(self):
        """Measured in plan 011: a won fight sets the event of its own script after the fight (63 and 407 only its value
        1, with no done bit); a loss is a game over and leaves it at 0."""
        battles = {loc.id: loc for loc in self.data.locations if loc.category == "battle"}
        raw_scripts = {row["id"]: row.get("script") for row in raw_data()["locations"]["locations"]}
        self.assertEqual(set(battles), TRAINER_ROBATTLE_IDS)
        scripts = {20201: 63, 20202: 324, 20203: 326, 20204: 328, 20205: 289, 20206: 290, 20207: 291, 20208: 407}
        for location_id, script in scripts.items():
            loc = battles[location_id]
            expected = ({"type": "event_value", "flag": script, "value": 1} if script in (63, 407)
                        else {"type": "event", "flag": script})
            self.assertEqual(loc.detect, expected, loc.name)
            self.assertEqual(raw_scripts[location_id], script, loc.name)
            self.assertIsNone(loc.neutralize, loc.name)
            self.assertTrue(loc.verified, loc.name)

    def test_the_trainer_robattles_are_open_missable_or_after_the_ending_as_measured(self):
        """20205-20207 stand behind the warehouse sailor (chapter 9), 20208 on the water-only part of its map; the
        other four exist from chapter 0 or 2 to the end."""
        battles = {loc.id: loc for loc in self.data.locations if loc.category == "battle"}
        self.assertEqual({i for i, loc in battles.items() if loc.after_goal}, {20205, 20206, 20207})
        self.assertEqual({i for i, loc in battles.items() if loc.missable}, {20208})
        self.assertEqual({i for i, loc in battles.items() if not loc.after_goal and not loc.missable},
                         {20201, 20202, 20203, 20204})

    def test_the_field_gate_reads_the_same_mode_byte_as_delivery(self):
        """Check detection and item delivery must agree on what "in the field" is."""
        state = self.data.memory_map.state
        field, safe, battle = state["in_field"], state["safe_to_deliver"], state["in_battle"]
        self.assertEqual((field.address, field.values), (0x0300178C, (1,)))
        self.assertEqual((field.address, field.values), (safe.also[0].address, safe.also[0].values))
        self.assertEqual(field.address, battle.address, "the same byte, where 0 means a Robattle or the B menu")

    def test_usable_parts_are_those_of_the_starting_tinpet_gender(self):
        """Every part while the genders are unknown, else only those of the starting Tinpet's gender."""
        for data in (self.data, genderless_data()):
            genders, tinpet = data.tables.bot_genders, data.tables.starting_tinpet_gender
            expected = {item.name for item in data.items if item.kind == "part"
                        and (genders is None or genders[item.data["model"]] == tinpet)}
            self.assertEqual(item_name_groups(data)["Usable Medaparts"], expected)
        self.assertEqual(len(item_name_groups(self.data)["Usable Medaparts"]), 376)
        self.assertEqual(len(item_name_groups(genderless_data())["Usable Medaparts"]), 480)

    def test_shipped_genders_match_the_rom_and_the_play_test(self):
        """Read from all four English ROMs: 26 of the 120 models are female; Metabee and Rokusho fit Ikki's Tinpet."""
        bots, genders = self.data.tables.bots, self.data.tables.bot_genders
        self.assertEqual(len(genders), len(bots))
        self.assertEqual(genders.count("female"), 26)
        self.assertEqual(genders[bots.index("Metabee")], "male")
        self.assertEqual(genders[bots.index("Rokusho")], "male")
        self.assertEqual(genders[bots.index("Aquacrown")], "female")

    def test_story_areas_form_one_chain(self):
        parents = [a.parent for a in self.data.areas]
        self.assertEqual(parents[0], None)
        self.assertEqual(parents[1:], [a.name for a in self.data.areas[:-1]])
        self.assertEqual(len(self.data.areas), 13)
        self.assertEqual([a.name for a in self.data.areas[-3:]], ["Fort Fiyun Return", "Castle Finale", "Ninja Park"],
                         "the two areas without maps sit between Kodine Kingdom and the Ninja Park")
        self.assertEqual(self.data.areas[-1].clear_event, self.data.goal_event)


class TestValidation(unittest.TestCase):
    """The validator must reject broken data with a message naming the problem."""

    def load(self, mutate):
        raw = copy.deepcopy(raw_data())
        mutate(raw)
        return load_world_data(DictDataSource(raw))

    def assertRejected(self, mutate, fragment):
        with self.assertRaises(DataError) as caught:
            self.load(mutate)
        self.assertIn(fragment, str(caught.exception))

    def test_unmodified_data_loads(self):
        self.load(lambda raw: None)

    def test_bug_fix_lengths_must_match(self):
        def shorter_replacement(raw):
            raw["rom_versions"]["bug_fixes"]["ninja_park_warehouse"]["replace"] = "0306AC47"

        def empty_pattern(raw):
            raw["rom_versions"]["bug_fixes"]["ninja_park_warehouse"].update({"find": "", "replace": ""})

        message = "bug fix 'ninja_park_warehouse': 'find' and 'replace' must be non-empty and of the same length"
        self.assertRejected(shorter_replacement, message)
        self.assertRejected(empty_pattern, message)

    def test_bug_fix_must_change_something(self):
        def mutate(raw):
            fix = raw["rom_versions"]["bug_fixes"]["ninja_park_warehouse"]
            fix["replace"] = fix["find"]
        self.assertRejected(mutate, "'replace' changes nothing")

    def test_bug_fix_needs_hex(self):
        def mutate(raw):
            raw["rom_versions"]["bug_fixes"]["ninja_park_warehouse"]["find"] = "zz"
        self.assertRejected(mutate, "bug_fixes.ninja_park_warehouse.find: expected a hex string")

    def test_data_without_bug_fixes_loads(self):
        data = self.load(lambda raw: raw["rom_versions"].pop("bug_fixes"))
        self.assertEqual(data.rom.bug_fixes, {})

    def test_duplicate_location_id(self):
        def mutate(raw):
            raw["locations"]["locations"][1]["id"] = raw["locations"]["locations"][0]["id"]
        self.assertRejected(mutate, "duplicate location id")

    def test_duplicate_location_name(self):
        def mutate(raw):
            raw["locations"]["locations"][1]["name"] = raw["locations"]["locations"][0]["name"]
        self.assertRejected(mutate, "duplicate location name")

    def test_unknown_map(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["map"] = "Nowhere"
        self.assertRejected(mutate, "belongs to no area")

    def test_unknown_category(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["category"] = "mystery"
        self.assertRejected(mutate, "unknown category")

    def test_a_verified_location_without_neutralize_is_rejected_unless_it_is_a_trainer_robattle(self):
        def mutate(raw):
            location = next(loc for loc in raw["locations"]["locations"] if loc["id"] == 20001)
            del location["neutralize"]
        self.assertRejected(mutate, "is verified but has no 'neutralize' entry")

    def test_a_candidate_location_may_lack_neutralize(self):
        def mutate(raw):
            location = next(loc for loc in raw["locations"]["locations"] if loc["id"] == 20001)
            location["status"] = "candidate"
            del location["neutralize"]
        self.assertEqual(self.load(mutate).location_by_name["Research Center - Nae's Medal Room Medal"].neutralize,
                         None)

    def test_a_trainer_robattle_with_neutralize_is_rejected(self):
        def mutate(raw):
            location = next(loc for loc in raw["locations"]["locations"] if loc["id"] == 20201)
            location["neutralize"] = {"scripts": [63], "opcodes": ["38"]}
        self.assertRejected(mutate, "a trainer Robattle has no scripted reward, so it must not have 'neutralize'")

    def test_a_verified_trainer_robattle_without_neutralize_loads(self):
        data = self.load(lambda raw: None)
        battle = data.location_by_name["Riverview - School Ground Left Classroom Robattle"]
        self.assertTrue(battle.verified)
        self.assertIsNone(battle.neutralize)

    def test_verified_location_needs_detect(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["status"] = "verified"
            raw["locations"]["locations"][0].pop("detect")
        self.assertRejected(mutate, "verified but has no 'detect'")

    def test_unknown_location_status(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["status"] = "maybe"
        self.assertRejected(mutate, "unknown status")

    def test_unknown_detection_type(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["detect"] = {"type": "vibes"}
        self.assertRejected(mutate, "unknown detection type")

    def test_event_detection_needs_a_valid_flag(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["detect"] = {"type": "event", "flag": 5000}
        self.assertRejected(mutate, "needs an event 'flag'")

    def test_event_value_detection_needs_a_value(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["detect"] = {"type": "event_value", "flag": 606}
        self.assertRejected(mutate, "needs a 'value'")

    def test_all_detection_needs_parts(self):
        for parts in ({"of": []}, {"of": "x"}, {}, {"of": ["event"]}):
            with self.subTest(parts=parts):
                def mutate(raw, parts=parts):
                    raw["locations"]["locations"][0]["detect"] = {"type": "all", **parts}
                self.assertRejected(mutate, "an 'all' detection needs a non-empty list")

    def test_all_detection_checks_each_part(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["detect"] = {
                "type": "all", "of": [{"type": "event", "flag": 1}, {"type": "event", "flag": 5000}]}
        self.assertRejected(mutate, "part 2: an 'event' detection needs an event 'flag'")

    def test_after_goal_follows_the_requirement(self):
        for requires, expected in (({"all": ["Story Complete", "Riverview Cleared"]}, True),
                                   ("Story Complete", True),
                                   ({"any": ["Story Complete", "Riverview Cleared"]}, False),
                                   ("Riverview Cleared", False),
                                   (None, False)):
            with self.subTest(requires=requires):
                def mutate(raw, requires=requires):
                    raw["locations"]["locations"][0]["requires"] = requires
                self.assertIs(self.load(mutate).locations[0].after_goal, expected)

    def test_verified_memory_map_must_be_complete(self):
        def mutate(raw):
            raw["memory_map"]["tables"]["money"] = None
        self.assertRejected(mutate, "marked verified but is missing")

    def test_bot_genders_must_name_every_bot_with_a_known_gender(self):
        def short(raw):
            raw["game_tables"]["bot_genders"] = ["male"] * 3

        def unknown(raw):
            raw["game_tables"]["bot_genders"] = ["robot"] * len(raw["game_tables"]["bots"])

        def tinpet(raw):
            raw["game_tables"]["starting_tinpet_gender"] = "robot"
        self.assertRejected(short, "bot_genders has 3 entries")
        self.assertRejected(unknown, "unknown gender 'robot'")
        self.assertRejected(tinpet, "starting_tinpet_gender")

    def test_verified_memory_map_must_define_the_field_state(self):
        """Without it the client would read check and goal flags out of memory that New Game has wiped."""
        def drop(raw):
            del raw["memory_map"]["state"]["in_field"]

        def blank(raw):
            raw["memory_map"]["state"]["in_field"] = None
        self.assertRejected(drop, "state.in_field")
        self.assertRejected(blank, "state.in_field")

    def test_byte_detection_must_stay_inside_its_table(self):
        def mutate(raw):
            raw["regions"]["goal_detect"] = {"type": "byte_at_least", "table": "game_flags", "offset": 4096, "value": 9}
        self.assertRejected(mutate, "an 'offset' inside it")

    def test_unknown_goal_status(self):
        def mutate(raw):
            raw["regions"]["goal_status"] = "probably"
        self.assertRejected(mutate, "goal_status must be")

    def test_records_table_needs_a_record_size(self):
        def mutate(raw):
            del raw["memory_map"]["tables"]["medals_owned"]["record_size"]
        self.assertRejected(mutate, "needs a record_size")

    def test_strided_table_must_hold_whole_entries(self):
        def mutate(raw):
            raw["memory_map"]["tables"]["parts_owned"]["size"] = 961
        self.assertRejected(mutate, "multiple of a stride")

    def test_unknown_region(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["region"] = "Atlantis"
        self.assertRejected(mutate, "has unknown region 'Atlantis'")

    def test_a_region_before_the_area_of_the_map_is_rejected(self):
        def mutate(raw):
            location = next(loc for loc in raw["locations"]["locations"] if loc["id"] == 20008)  # Rubberobo base
            location["region"] = "Medabot Island"
        self.assertRejected(mutate, "region 'Medabot Island' lies before the area 'Rubberobo Secret Base'")

    def test_the_region_of_the_map_itself_is_allowed(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["region"] = "Riverview"
        self.assertEqual(self.load(mutate).locations[0].region, "Riverview")

    def test_every_rom_version_needs_an_object_table_offset(self):
        def mutate(raw):
            raw["rom_versions"]["versions"][0].pop("object_table_offset")
        self.assertRejected(mutate, "metabee_us.object_table_offset: expected an integer or hex string")

    def test_unowned_map(self):
        def mutate(raw):
            raw["regions"]["areas"][0]["map_prefixes"].remove("Medabots Museum")
        self.assertRejected(mutate, "'Medabots Museum' is owned by 0 areas")

    def test_area_declared_before_its_parent(self):
        def mutate(raw):
            raw["regions"]["areas"][1]["from"] = "Ninja Park"
        self.assertRejected(mutate, "must be listed after its parent")

    def test_unknown_rule_item(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["requires"] = "No Such Item"
        self.assertRejected(mutate, "unknown item or event")

    def test_a_location_cannot_require_an_item_that_is_never_in_the_pool(self):
        for name in ("Head: Pan (Face Lantern)", "Medal: ?"):
            with self.subTest(item=name):
                def mutate(raw, name=name):
                    raw["locations"]["locations"][0]["requires"] = {"all": [name]}
                self.assertRejected(mutate, "never in the item pool")

    def test_malformed_rule(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["requires"] = {"all": "Story Complete"}
        self.assertRejected(mutate, "needs a list")

    def test_trap_with_unknown_requirement(self):
        def mutate(raw):
            raw["items"]["traps"][0]["requires"] = ["tables.nonsense"]
        self.assertRejected(mutate, "unknown memory map entry")

    def test_unknown_version_exclusive_bot(self):
        def mutate(raw):
            raw["items"]["version_exclusive"]["metabee"]["bots"].append("Knight Armor")
        self.assertRejected(mutate, "unknown bot")

    def test_neutralize_needs_scripts_and_opcodes(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [], "opcodes": ["3C"]}
        self.assertRejected(mutate, "at least one script and one opcode")

    def test_neutralize_refuses_the_variable_length_opcode(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [236], "opcodes": ["2F"]}
        self.assertRejected(mutate, "fixed-length script opcodes")

    def test_neutralize_by_version_must_name_a_game_version(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [236], "by_version": {"metabot": [237]},
                                                              "opcodes": ["3C"]}
        self.assertRejected(mutate, "unknown game versions ['metabot']")

    def test_neutralize_by_version_may_stand_alone_but_not_repeat_a_script(self):
        def alone(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [], "by_version": {"rokusho": [237]},
                                                              "opcodes": ["3C"]}

        def repeated(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [237], "by_version": {"rokusho": [237]},
                                                              "opcodes": ["3C"]}
        self.load(alone)
        self.assertRejected(repeated, "lists a script twice")

    def test_neutralize_by_version_scripts_follow_the_script_range(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"scripts": [236], "by_version": {"metabee": [5000]},
                                                              "opcodes": ["3C"]}
        self.assertRejected(mutate, "script numbers must be between")

    def test_neutralize_needs_the_new_format(self):
        def mutate(raw):
            raw["locations"]["locations"][0]["neutralize"] = {"offset": "0x10", "expect": "3c0f", "replace": "0000"}
        self.assertRejected(mutate, "invalid 'neutralize' entry")

    def test_invalid_json(self):
        class Broken(DictDataSource):
            def read(self, name):
                return b"{not json" if name == "rules" else super().read(name)
        with self.assertRaises(DataError):
            load_world_data(Broken(raw_data()))
