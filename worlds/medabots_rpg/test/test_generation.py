"""Whole-world generation for different option sets. Each class also runs Archipelago's standard suite."""
import dataclasses
import io
import itertools
import json
import os
import sys
import tempfile
import unittest
import zipfile
from collections import Counter
from unittest import mock

from BaseClasses import CollectionState, ItemClassification, LocationProgressType
from Fill import distribute_items_restrictive
from Options import OptionError

from .. import MedabotsRPGWorld
from ..constants import GAME_NAME
from ..data_loader import get_world_data
from ..items import MedabotsItem
from ..items import item_name_groups as build_item_name_groups
from ..locations import CATEGORY_OPTIONS, progress_type, select_locations
from ..options import OPTION_PRESETS, MedabotsOptions
from ..rules import part_gate_thresholds
from . import MedabotsTestBase
from .support import (
    AFTER_ENDING_IDS,
    MISSABLE_IDS,
    TRAINER_ROBATTLE_IDS,
    genderless_data,
    make_options,
    unverified_data,
)

NO_LOCATIONS = {
    "shuffle_medal_pickups": False, "shuffle_chests_and_pickups": False, "shuffle_npc_gifts": False,
    "shuffle_boss_rewards": False,
}
ALL_LOCATIONS = {"shopsanity": True, "shuffle_minigame_prizes": True, "trainer_robattles": True}


SPREADER = "Head: Spreader (Churlybear)"
SPREADER_LOCATION = "Medabot Island - Surprise Site Right Locker"
NINJA = "Ninja Park - Warehouse Rubberobo Chase Reward"


def item_names(world_test):
    return [item.name for item in world_test.multiworld.itempool]


class TestDefaults(MedabotsTestBase):
    def test_one_item_per_location(self):
        real = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(len(self.multiworld.itempool), len(real))
        # the default categories (every verified row except the two mini-game prizes): 9 rows of the first calibration,
        # 13 of the fourth, 9 of the fifth and 15 of the sixth
        self.assertEqual(len(real), 46)
        self.assertEqual(len(real), len(select_locations(self.world.data, self.world.options)))

    def test_the_story_chain_is_beatable_only_with_everything(self):
        self.assertBeatable(False)
        self.collect_all_but([])
        self.assertBeatable(True)

    def test_story_events_are_locked_to_their_event_locations(self):
        events = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is None]
        self.assertEqual(len(events), len(self.world.data.areas))
        self.assertTrue(all(loc.item and loc.locked and loc.item.advancement for loc in events))

    def test_parts_are_progression_while_battle_logic_is_on(self):
        part = next(i for i in self.world.data.items if i.kind == "part")
        self.assertEqual(self.world.create_item(part.name).classification, ItemClassification.progression)
        medal = next(i for i in self.world.data.items if i.kind == "medal")
        self.assertEqual(self.world.create_item(medal.name).classification, ItemClassification.useful)
        self.assertEqual(self.world.create_item("Money Pouch (Small)").classification, ItemClassification.filler)
        self.assertEqual(self.world.create_item("Ambush Trap").classification, ItemClassification.trap)

    def test_slot_data_is_json_and_complete(self):
        slot_data = json.loads(json.dumps(self.world.fill_slot_data()))
        self.assertEqual(slot_data["goal"], "story_complete")
        self.assertEqual(slot_data["data_hash"], self.world.data.content_hash)
        self.assertFalse(slot_data["unverified_build"])
        for key in ("world_version", "seed_name", "area_part_gates", "trap_strength", "receive_item_messages"):
            self.assertIn(key, slot_data)

    def test_spoiler_lists_the_part_requirements(self):
        handle = io.StringIO()
        self.world.write_spoiler(handle)
        self.assertIn("male medaparts (they fit Ikki's first Tinpet) needed to enter an area", handle.getvalue())

    def test_patch_file_is_written(self):
        with tempfile.TemporaryDirectory() as folder:
            self.world.generate_output(folder)
            (name,) = os.listdir(folder)
            self.assertTrue(name.endswith(".apmedabots"))
            with zipfile.ZipFile(os.path.join(folder, name)) as archive:
                meta = json.loads(archive.read("meta.json"))
        self.assertFalse(meta["allow_unverified"])
        self.assertEqual(meta["data_hash"], self.world.data.content_hash)
        self.assertEqual(meta["format"], 3)
        self.assertEqual([fix["name"] for fix in meta["bug_fixes"]], ["ninja_park_warehouse"])

    def test_the_renamed_location_keeps_its_id(self):
        self.assertEqual(self.world.location_name_to_id[NINJA], 20013)

    def test_filler_item_is_a_money_pouch(self):
        self.assertTrue(self.world.get_filler_item_name().startswith("Money Pouch"))

    def test_generation_is_deterministic(self):
        first = item_names(self)
        self.world_setup(seed=self.multiworld.seed)
        self.assertEqual(first, item_names(self))


class TestEveryLocationCategory(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "battle_logic": "standard"}

    def test_every_existing_location_is_created(self):
        real = {loc.name for loc in self.multiworld.get_locations(self.player) if loc.address is not None}
        expected = {loc.name for loc in self.world.data.locations if not loc.absent}
        self.assertEqual(real, expected)
        self.assertTrue(any(loc.absent for loc in self.world.data.locations), "absent rows exist but are skipped")


class TestSingleLocation(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_boss_rewards": True}


class TestNoBattleLogic(MedabotsTestBase):
    options = {**MedabotsTestBase.options, "battle_logic": "off"}

    def test_no_gates_and_parts_are_merely_useful(self):
        self.assertEqual(self.world.gates, {})
        part = next(i for i in self.world.data.items if i.kind == "part")
        self.assertEqual(self.world.create_item(part.name).classification, ItemClassification.useful)

    def test_without_gates_the_story_needs_no_items(self):
        """Areas only depend on the previous area's cleared event, so with no gates nothing can be missing."""
        self.assertBeatable(True)


class TestStandardBattleLogic(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "battle_logic": "standard"}

    def test_late_areas_need_parts(self):
        self.assertTrue(self.world.gates)
        late = self.world.data.areas[-1].name
        self.assertGreater(self.world.gates[late], 0)
        parts = [i.name for i in self.multiworld.itempool if i.name in self.world.item_name_groups["Medaparts"]]
        self.collect_all_but(parts)
        self.assertFalse(self.can_reach_region(late))
        self.collect_by_name(parts)
        self.assertTrue(self.can_reach_region(late))


class TestBattleLogicCountsOnlyUsableParts(MedabotsTestBase):
    """Ikki's first Tinpet is male and cannot fit female parts (play-test), so those never open an area."""

    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "battle_logic": "standard",
               "part_weight": 100, "medal_weight": 0, "money_weight": 0, "trap_percentage": 0}

    def parts(self, gender):
        return [i for i in self.world.data.items if i.kind == "part" and i.data["gender"] == gender]

    def test_no_genders_warning(self):
        with self.assertNoLogs(level="WARNING"):
            self.world_setup(seed=self.multiworld.seed)

    def test_spoiler_names_the_male_parts(self):
        handle = io.StringIO()
        self.world.write_spoiler(handle)
        self.assertIn("male medaparts (they fit Ikki's first Tinpet) needed to enter an area", handle.getvalue())

    def test_gates_are_sized_by_the_usable_parts_in_the_pool(self):
        usable = sum(1 for i in self.multiworld.itempool if i.name in self.world.item_name_groups["Usable Medaparts"])
        open_locations = [loc for loc in self.world.active_locations
                          if progress_type(loc, self.world.options) is not LocationProgressType.EXCLUDED]
        per_area = Counter(loc.region for loc in open_locations)
        self.assertEqual(self.world.gates, part_gate_thresholds(self.world.data, "standard", usable, per_area))

    def test_parts_of_the_other_gender_do_not_open_an_area(self):
        late = self.world.data.areas[-1].name
        needed = self.world.gates[late]
        all_parts = self.world.item_name_groups["Medaparts"]
        self.collect_all_but([i.name for i in self.multiworld.itempool if i.name in all_parts])
        for part in self.parts("female")[:needed]:  # even if they were progression
            self.multiworld.state.collect(MedabotsItem(part.name, ItemClassification.progression, part.id, self.player))
        self.assertFalse(self.can_reach_region(late))
        for part in self.parts("male")[:needed]:
            self.multiworld.state.collect(self.world.create_item(part.name))
        self.assertTrue(self.can_reach_region(late))


class TestBattleLogicWithoutKnownGenders(MedabotsTestBase):
    """With the genders unknown (null in the data) every part counts, generation warns and the spoiler says so."""

    options = {**MedabotsTestBase.options, "battle_logic": "standard"}

    def setUp(self):
        data = genderless_data()
        for name, value in (("data", data), ("item_name_groups", build_item_name_groups(data))):
            patcher = mock.patch.object(MedabotsRPGWorld, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        with self.assertLogs(level="WARNING") as logs:
            super().setUp()
        self.warnings = " ".join(logs.output)

    def test_generation_warns_that_the_genders_are_missing(self):
        self.assertIn("genders are not in the world's data", self.warnings)

    def test_the_spoiler_says_every_part_counts(self):
        handle = io.StringIO()
        self.world.write_spoiler(handle)
        self.assertIn("medaparts needed to enter an area", handle.getvalue())
        self.assertNotIn("Tinpet", handle.getvalue())


class TestCollectMedalsGoal(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "goal": "collect_medals", "goal_medal_count": 6}

    def test_the_goal_needs_exactly_those_medals(self):
        medals = [i.name for i in self.multiworld.itempool if i.name.startswith("Medal: ")]
        self.assertGreaterEqual(len(medals), 6)
        self.collect_all_but(medals)
        self.assertBeatable(False)
        self.collect(self.get_items_by_name(medals[:5]))
        self.assertBeatable(False)
        self.collect(self.get_items_by_name(medals[5:6]))
        self.assertBeatable(True)

    def test_medals_are_progression(self):
        self.assertEqual(self.world.create_item("Medal: Kabuto").classification, ItemClassification.progression)

    def test_the_ninja_park_prize_may_hold_anything(self):
        prize = self.multiworld.get_location(NINJA, self.player)
        self.assertIs(prize.progress_type, LocationProgressType.DEFAULT)


class TestCollectPartsGoal(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "goal": "collect_medaparts", "goal_part_count": 8,
               "battle_logic": "off"}

    def test_the_goal_needs_those_parts(self):
        parts = [i.name for i in self.multiworld.itempool if i.name in self.world.item_name_groups["Medaparts"]]
        self.assertGreaterEqual(len(parts), 8)
        self.collect_all_but(parts)
        self.assertBeatable(False)
        self.collect(self.get_items_by_name(parts[:8]))
        self.assertBeatable(True)

    def test_the_ninja_park_prize_may_hold_anything(self):
        prize = self.multiworld.get_location(NINJA, self.player)
        self.assertIs(prize.progress_type, LocationProgressType.DEFAULT)


class TestImpossibleCollectionGoalIsLowered(MedabotsTestBase):
    # Chests and pickups only: with every category the pool holds more free slots than there are medals to ask for.
    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_chests_and_pickups": True,
               "goal": "collect_medals", "goal_medal_count": 28}

    def test_goal_fits_the_pool(self):
        # The spots that only take filler (missable ones, the after-ending ones only with the story goal) and the
        # Spreader's slot are no goal medals: the rest of the pool is.
        spots = select_locations(self.world.data, self.world.options)
        filler_only = [loc for loc in spots if progress_type(loc, self.world.options) is LocationProgressType.EXCLUDED]
        self.assertTrue(filler_only)
        free = len(spots) - len(filler_only) - len(self.world.required_items)
        self.assertEqual(self.world.pool.goal_medal_count, free)
        self.assertLess(self.world.pool.goal_medal_count, 28)
        self.collect_all_but([])
        self.assertBeatable(True)


class TestTrapsEverywhere(MedabotsTestBase):
    options = {**MedabotsTestBase.options, "money_weight": 100, "part_weight": 0, "medal_weight": 0,
               "trap_percentage": 100}

    def test_all_filler_became_traps(self):
        # The one exception: the Spreader the right locker trade needs is always in the pool.
        self.assertTrue(all(name.endswith("Trap") for name in item_names(self) if name != SPREADER))
        self.assertEqual(item_names(self).count(SPREADER), 1)


class TestMoneyOnlyPool(MedabotsTestBase):
    options = {**MedabotsTestBase.options, "money_weight": 100, "part_weight": 0, "medal_weight": 0,
               "trap_percentage": 0, "battle_logic": "off"}


class TestVersionExclusivesAllowed(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "include_version_exclusives": True,
               "part_weight": 100, "medal_weight": 0, "money_weight": 0}


class TestPresetsGenerate(MedabotsTestBase):
    """Every WebHost preset must produce a playable-looking seed."""

    def test_each_preset(self):
        for name, values in OPTION_PRESETS.items():
            with self.subTest(preset=name):
                self.options = {**MedabotsTestBase.options, **values}
                self.world_setup()
                self.collect_all_but([])
                self.assertBeatable(True)


class TestVerificationGate(MedabotsTestBase):
    """Invariant G1: unverified data must never be generated by accident."""

    auto_construct = False
    run_default_tests = False

    def test_verified_data_needs_no_opt_in(self):
        self.world_setup()
        self.assertFalse(self.world.options.allow_unverified_build)

    def test_refuses_unverified_data_without_opt_in(self):
        with mock.patch.object(MedabotsRPGWorld, "data", unverified_data()), self.assertRaises(OptionError) as caught:
            self.world_setup()
        message = str(caught.exception)
        self.assertIn("allow_unverified_build", message)
        self.assertIn("not been verified", message)

    def test_unverified_data_generates_with_opt_in_and_a_warning(self):
        self.options = {"allow_unverified_build": True}
        with mock.patch.object(MedabotsRPGWorld, "data", unverified_data()), self.assertLogs(level="WARNING") as logs:
            self.world_setup()
            self.assertTrue(self.world.fill_slot_data()["unverified_build"])
        self.assertIn("story goal candidate", "\n".join(logs.output))

    def test_default_options_do_not_opt_in(self):
        self.assertFalse(make_options().allow_unverified_build)


class TestNoLocationsIsAnError(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **NO_LOCATIONS}
    auto_construct = False
    run_default_tests = False

    def test_clear_error_message(self):
        with self.assertRaisesRegex(OptionError, "no locations"):
            self.world_setup()

    def test_shop_purchases_alone_leave_no_locations(self):
        """Every shop row is absent (a purchase sets no flag), so the category adds nothing (play-test NG-4)."""
        self.options = {**NO_LOCATIONS, "shopsanity": True}
        with self.assertRaisesRegex(OptionError, "no locations"):
            self.world_setup()


class TestLocationProgressTypes(MedabotsTestBase):
    def test_missable_locations_only_hold_filler_unless_opted_in(self):
        missable = dataclasses.replace(self.world.data.locations[0], missable=True)
        cautious, reckless = make_options(), make_options(include_missable_locations=True)
        self.assertIs(progress_type(missable, cautious), LocationProgressType.EXCLUDED)
        self.assertIs(progress_type(missable, reckless), LocationProgressType.DEFAULT)
        self.assertIs(progress_type(self.world.data.locations[0], cautious), LocationProgressType.DEFAULT)

    def test_after_the_goal_only_filler_with_the_story_goal(self):
        after = dataclasses.replace(self.world.data.locations[0], after_goal=True)
        self.assertIs(progress_type(after, make_options()), LocationProgressType.EXCLUDED)
        for goal in ("collect_medals", "collect_medaparts"):
            with self.subTest(goal=goal):
                self.assertIs(progress_type(after, make_options(goal=goal)), LocationProgressType.DEFAULT)
        both = dataclasses.replace(after, missable=True)
        self.assertIs(progress_type(both, make_options(include_missable_locations=True)),
                      LocationProgressType.EXCLUDED)


class TestOnlyMedalPickups(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_medal_pickups": True}

    def test_the_five_medal_spots_exist_and_three_of_them_only_hold_filler(self):
        """The castle medal and the right side medal are missable, the Ball Room medal exists after the ending only."""
        spots = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(sorted(loc.name for loc in spots),
                         ["Castle - Deep Cellar Medal", "Kodine Kingdom - Ball Room Medal",
                          "Mt. Odori - Right Side Medal", "Research Center - Nae's Medal Room Medal",
                          "Riverview - Old Factory Medal"])
        for loc in spots:
            expected = (LocationProgressType.EXCLUDED if loc.address in MISSABLE_IDS | AFTER_ENDING_IDS
                        else LocationProgressType.DEFAULT)
            self.assertIs(loc.progress_type, expected, loc.name)
        self.assertEqual({loc.address for loc in spots if loc.progress_type is LocationProgressType.EXCLUDED},
                         {20038, 20053, 20061})


class AccessibilityMixin:
    """After a real fill every location is reachable ("full" accessibility, as Generate.py checks) and the game is
    beatable. AP's ``fulfills_accessibility`` raises a ``FillError`` naming what could not be reached."""

    def assertFillsAndBeatable(self, seed):
        self.world_setup(seed=seed)
        distribute_items_restrictive(self.multiworld)
        self.multiworld.fulfills_accessibility()
        self.assertTrue(self.multiworld.can_beat_game(CollectionState(self.multiworld)))


class TestOnlyGifts(AccessibilityMixin, MedabotsTestBase):
    """Gifts from characters have three spots (Kannie's two boxes and Nae's Medabot), all missable. Alone they still
    make a seed: with the missable spots closed the pool is only filler, with them open they are ordinary spots."""

    options = {**NO_LOCATIONS, "shuffle_npc_gifts": True}
    gifts = ["Mt. Odori - Kannie's Big Box", "Mt. Odori - Kannie's Small Box", "Research Center - Nae's Medabot Gift"]

    def gift_spots(self):
        spots = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(sorted(loc.name for loc in spots), sorted(self.gifts))
        return spots

    def test_by_default_all_three_hold_only_filler(self):
        for loc in self.gift_spots():
            self.assertIs(loc.progress_type, LocationProgressType.EXCLUDED, loc.name)
        self.assertTrue(all(item.classification is ItemClassification.filler for item in self.multiworld.itempool))

    def test_they_fill_and_the_game_is_beatable(self):
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)

    def test_with_the_missable_spots_open_they_are_ordinary_spots_and_fill_too(self):
        self.options = {**NO_LOCATIONS, "shuffle_npc_gifts": True, "include_missable_locations": True}
        self.world_setup(seed=2)
        for loc in self.gift_spots():
            self.assertIs(loc.progress_type, LocationProgressType.DEFAULT, loc.name)
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)


class TestOnlyTrainerRobattles(AccessibilityMixin, MedabotsTestBase):
    """Eight fights (plan 011): four always reachable, the one up from the old woman's house missable (water only) and
    the three in the Docks Warehouse after the ending. Alone they still make a seed."""

    options = {**NO_LOCATIONS, "trainer_robattles": True}
    names = ["Mt. Odori - Left Side Robattle 1", "Mt. Odori - Left Side Robattle 2", "Mt. Odori - Left Side Robattle 3",
             "Mt. Odori - Up From Old Woman House Robattle", "Riverview - Docks Warehouse Robattle 1",
             "Riverview - Docks Warehouse Robattle 2", "Riverview - Docks Warehouse Robattle 3",
             "Riverview - School Ground Left Classroom Robattle"]

    def spots(self):
        spots = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(sorted(loc.name for loc in spots), self.names)
        self.assertEqual({loc.address for loc in spots}, TRAINER_ROBATTLE_IDS)
        return spots

    def excluded(self):
        return {loc.address for loc in self.spots() if loc.progress_type is LocationProgressType.EXCLUDED}

    def test_by_default_only_the_missable_and_the_after_ending_spots_hold_filler(self):
        self.assertEqual(self.excluded(), {20205, 20206, 20207, 20208})

    def test_they_fill_and_the_game_is_beatable(self):
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)

    def test_with_the_missable_spots_open_only_the_warehouse_stays_closed(self):
        self.options = {**self.options, "include_missable_locations": True}
        self.world_setup(seed=2)
        self.assertEqual(self.excluded(), {20205, 20206, 20207})
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)

    def test_a_collection_goal_opens_the_warehouse_and_lowers_the_goal_to_the_open_spots(self):
        """Seven spots can hold a part (the missable one stays closed), so a goal of eight is lowered to seven."""
        self.options = {**self.options, "goal": "collect_medaparts", "goal_part_count": 8, "battle_logic": "off"}
        self.world_setup(seed=2)
        self.assertEqual(self.excluded(), {20208})
        self.assertEqual(self.world.pool.goal_part_count, 7)
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)


class TestChaosPreset(MedabotsTestBase):
    """The Chaos preset has the option on, so it now holds the eight trainer Robattles (0.5.0: 48 locations)."""

    options = {**MedabotsTestBase.options, **OPTION_PRESETS["Chaos"]}

    def test_every_check_is_open_and_the_part_goal_fits_the_pool(self):
        real = [loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None]
        self.assertEqual(len(real), 56)
        self.assertEqual({loc.progress_type for loc in real}, {LocationProgressType.DEFAULT})
        self.assertEqual(self.world.pool.goal_part_count, 55, "the Spreader takes one slot")


class TestDefaultOptionsFillCompletely(AccessibilityMixin, MedabotsTestBase):
    """A YAML with only default options: the right locker trade is missable (filler only) but must stay reachable."""

    def test_several_seeds(self):
        for seed in range(1, 6):
            with self.subTest(seed=seed):
                self.assertFillsAndBeatable(seed)

    def test_every_goal_small_and_large(self):
        goals = ({"goal": "story_complete"},
                 {"goal": "collect_medals", "goal_medal_count": 2}, {"goal": "collect_medals", "goal_medal_count": 28},
                 {"goal": "collect_medaparts", "goal_part_count": 8},
                 {"goal": "collect_medaparts", "goal_part_count": 300})
        for goal in goals:
            for logic in ("off", "standard"):
                with self.subTest(goal=goal, battle_logic=logic):
                    self.options = {**goal, "battle_logic": logic}
                    self.assertFillsAndBeatable(7)


class TestEveryCategorySelectionFills(AccessibilityMixin, MedabotsTestBase):
    auto_construct = False
    run_default_tests = False

    def test_with_missable_spots_closed_and_open(self):
        names = list(CATEGORY_OPTIONS.values())
        for missable in (False, True):
            for chosen in itertools.product((False, True), repeat=len(names)):
                selection = dict(zip(names, chosen, strict=True))
                self.options = {**selection, "include_missable_locations": missable, "battle_logic": "standard"}
                with self.subTest(missable=missable, **selection):
                    if not select_locations(get_world_data(), make_options(**self.options)):
                        with self.assertRaisesRegex(OptionError, "no locations"):
                            self.world_setup(seed=3)
                        continue
                    self.assertFillsAndBeatable(3)


class TestMissableSpotsHoldFiller(MedabotsTestBase):
    """With the default option a spot that can be left behind never holds anything that is needed."""

    options = {**ALL_LOCATIONS, "include_missable_locations": False}

    def test_exactly_the_missable_and_after_goal_spots_are_excluded(self):
        excluded = {loc.address for loc in self.multiworld.get_locations(self.player)
                    if loc.address is not None and loc.progress_type is LocationProgressType.EXCLUDED}
        ids = {loc.id for loc in self.world.data.locations if loc.missable or loc.after_goal}
        self.assertEqual(excluded, ids)
        self.assertEqual(ids, MISSABLE_IDS | AFTER_ENDING_IDS)
        self.assertEqual((len(MISSABLE_IDS), len(AFTER_ENDING_IDS)), (17, 17))

    def test_they_only_receive_filler_in_a_real_fill(self):
        for seed in range(3):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                distribute_items_restrictive(self.multiworld)
                for loc in self.multiworld.get_locations(self.player):
                    if loc.progress_type is LocationProgressType.EXCLUDED:
                        self.assertFalse(loc.item.advancement, loc.name)

    def test_the_excluded_trade_still_gets_its_spreader_on_an_open_spot(self):
        """The trade only holds filler, but its rule needs the Spreader and "full" accessibility reaches every spot."""
        self.assertEqual(self.world.required_items, frozenset({SPREADER}))
        self.assertEqual(item_names(self).count(SPREADER), 1)
        trade = self.multiworld.get_location(SPREADER_LOCATION, self.player)
        self.assertIs(trade.progress_type, LocationProgressType.EXCLUDED)
        distribute_items_restrictive(self.multiworld)
        self.assertEqual(sum(1 for loc in self.multiworld.get_locations(self.player)
                             if loc.item and loc.item.name == SPREADER and loc.progress_type is
                             LocationProgressType.DEFAULT), 1)


class TestSpotsAfterTheEnding(MedabotsTestBase):
    """The base entrance, the water maze, the Docks Warehouse, the Ball Room, the Ninja House and the Ninja Park exist
    only after the ending (plan 010 stages 2 and 3). With the story goal nothing placed there can be collected in
    time, so they only hold filler; a collection goal makes them real checks, like the park's prize."""

    options = {**ALL_LOCATIONS}
    after_ending = sorted(AFTER_ENDING_IDS)

    def after_ending_spots(self):
        spots = [loc for loc in self.multiworld.get_locations(self.player) if loc.address in AFTER_ENDING_IDS]
        self.assertEqual(sorted(loc.address for loc in spots), self.after_ending)
        return spots

    def test_with_the_story_goal_they_only_hold_filler(self):
        for seed in range(3):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                distribute_items_restrictive(self.multiworld)
                for loc in self.after_ending_spots():
                    self.assertIs(loc.progress_type, LocationProgressType.EXCLUDED, loc.name)
                    self.assertFalse(loc.item.advancement, loc.name)
                    self.assertFalse(loc.item.useful, loc.name)

    def test_a_collection_goal_makes_them_real_checks_even_without_the_missable_spots(self):
        for goal in ({"goal": "collect_medals", "goal_medal_count": 6},
                     {"goal": "collect_medaparts", "goal_part_count": 8}):
            for missable in (False, True):
                with self.subTest(missable=missable, **goal):
                    self.options = {**ALL_LOCATIONS, **goal, "include_missable_locations": missable}
                    self.world_setup(seed=5)
                    for loc in self.after_ending_spots():
                        self.assertIs(loc.progress_type, LocationProgressType.DEFAULT, loc.name)
                    distribute_items_restrictive(self.multiworld)
                    self.multiworld.fulfills_accessibility()
                    self.assertTrue(self.multiworld.can_beat_game(CollectionState(self.multiworld)))

    def test_with_the_default_options_missable_and_after_ending_spots_are_excluded(self):
        self.options = {}
        self.world_setup(seed=1)
        excluded = {loc.address for loc in self.multiworld.get_locations(self.player)
                    if loc.address is not None and loc.progress_type is LocationProgressType.EXCLUDED}
        # the trainer Robattles are off by default, so their rows do not exist here
        self.assertEqual(excluded & AFTER_ENDING_IDS, AFTER_ENDING_IDS - {20013} - TRAINER_ROBATTLE_IDS)
        self.assertEqual(excluded - AFTER_ENDING_IDS, MISSABLE_IDS - {20004} - TRAINER_ROBATTLE_IDS)


class TestLateSpotsHaveTheirOwnAreas(MedabotsTestBase):
    """Fort Fiyun's and the Castle's maps are entered early, but some spots there exist only in chapter 7 and 8 (plan
    010), so they sit in the map-less areas that come after the Kodine Kingdom."""

    options = {**MedabotsTestBase.options, **ALL_LOCATIONS, "battle_logic": "standard"}
    spots = {"Fort Fiyun - Factory Pickup": "Fort Fiyun Return", "Fort Fiyun - Maze Pickup 2": "Fort Fiyun Return",
             "Castle - Deep Cellar Pickup 1": "Castle Finale", "Castle - Deep Cellar Pickup 7": "Castle Finale",
             "Castle - Cellar Battle Reward": "Castle Finale", "Castle - Deep Cellar Battle Reward": "Castle Finale",
             "Research Center - Nae's Medabot Gift": "Medaropolis",
             "Fort Fiyun - Big Cave Maze Battle Reward (Gillgirl)": "Fort Fiyun",
             "Fort Fiyun - Four Chest Room Chest 1": "Fort Fiyun", "Ninja Park - Warehouse Rubberobo Chase Reward":
             "Ninja Park"}

    def test_every_spot_is_placed_in_its_region(self):
        for name, region in self.spots.items():
            with self.subTest(name=name):
                self.assertEqual(self.multiworld.get_location(name, self.player).parent_region.name, region)

    def test_the_areas_are_entered_in_story_order(self):
        order = [area.name for area in self.world.data.areas]
        self.assertEqual(order[-3:], ["Fort Fiyun Return", "Castle Finale", "Ninja Park"])
        for name, parent in zip(order[1:], order, strict=False):
            entrance = self.multiworld.get_entrance(f"Travel to {name}", self.player)
            self.assertEqual(entrance.parent_region.name, parent)

    def test_the_late_areas_need_the_story_and_the_parts_of_the_gate(self):
        late = ["Fort Fiyun Return", "Castle Finale"]
        parts = [i.name for i in self.multiworld.itempool if i.name in self.world.item_name_groups["Medaparts"]]
        self.collect_all_but(parts)
        for region in late:
            self.assertFalse(self.can_reach_region(region), region)
        self.collect_by_name(parts)
        for region in late:
            self.assertTrue(self.can_reach_region(region), region)


class TestSmallSeedsWithBattleLogic(MedabotsTestBase):
    """A seed with few locations must not get a gate its earlier areas cannot fill."""

    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_medal_pickups": True, "battle_logic": "standard"}


class TestChestsOnlyWithBattleLogic(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_chests_and_pickups": True,
               "battle_logic": "standard"}


class TestSmallSeedsWithCollectionGoals(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **NO_LOCATIONS, "shuffle_medal_pickups": True, "battle_logic": "relaxed",
               "goal": "collect_medaparts", "goal_part_count": 8}


class TestGateSizes(unittest.TestCase):
    def test_no_gate_exceeds_half_the_open_locations_of_the_earlier_areas_for_any_category_choice(self):
        data = get_world_data()
        share = data.rules["max_gate_share_of_prior_locations"]
        options = list(CATEGORY_OPTIONS.values())
        for chosen in itertools.product((False, True), repeat=len(options)):
            settings = make_options(**dict(zip(options, chosen, strict=True)))
            open_locations = [loc for loc in select_locations(data, settings)
                              if progress_type(loc, settings) is not LocationProgressType.EXCLUDED]
            per_area = Counter(loc.region for loc in open_locations)
            for mode in data.rules["battle_logic"]:
                gates = part_gate_thresholds(data, mode, 376, per_area)
                earlier = 0
                for area in data.areas:
                    if area.name in gates:
                        self.assertLessEqual(gates[area.name], int(earlier * share), (chosen, mode, area.name))
                    earlier += per_area.get(area.name, 0)

    def test_a_spot_counts_toward_its_region_and_not_toward_the_area_of_its_map(self):
        data = get_world_data()
        active = select_locations(data, make_options(**dict.fromkeys(CATEGORY_OPTIONS.values(), True)))
        by_region = Counter(loc.region for loc in active)
        by_map = Counter(loc.area for loc in active)
        self.assertEqual(by_region["Castle Finale"], 10)
        self.assertEqual(by_region["Fort Fiyun Return"], 3)
        self.assertEqual(by_map["Castle Finale"], 0)
        self.assertEqual(by_map["Castle"] - by_region["Castle"], 10)


class TestGatesIgnoreSpotsAfterTheEnding(MedabotsTestBase):
    """With a collection goal the spots after the ending are open, but they need the goal event, which needs every
    gate passed: the parts of a gate can never lie there (the Docks Warehouse is in the very first area)."""

    options = {"goal": "collect_medaparts", "goal_part_count": 300, "battle_logic": "standard",
               "include_missable_locations": True}

    def test_no_gate_counts_a_spot_after_the_ending_as_a_place_for_its_parts(self):
        share = self.world.data.rules["max_gate_share_of_prior_locations"]
        reachable = Counter(loc.region for loc in self.world.active_locations
                            if progress_type(loc, self.world.options) is not LocationProgressType.EXCLUDED
                            and not loc.after_goal)
        self.assertTrue(self.world.gates)
        self.assertTrue(any(loc.after_goal and progress_type(loc, self.world.options)
                            is not LocationProgressType.EXCLUDED for loc in self.world.active_locations))
        earlier = 0
        for area in self.world.data.areas:
            if area.name in self.world.gates:
                self.assertLessEqual(self.world.gates[area.name], int(earlier * share), area.name)
            earlier += reachable.get(area.name, 0)

    def test_the_seed_fills_and_is_beatable(self):
        for seed in range(1, 4):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                distribute_items_restrictive(self.multiworld)
                self.multiworld.fulfills_accessibility()
                self.assertTrue(self.multiworld.can_beat_game(CollectionState(self.multiworld)))


class TestNinjaParkWithStoryGoal(MedabotsTestBase):
    options = {**MedabotsTestBase.options, **ALL_LOCATIONS}

    def test_the_prize_exists_but_only_holds_filler(self):
        prize = self.multiworld.get_location(NINJA, self.player)
        self.assertIs(prize.progress_type, LocationProgressType.EXCLUDED)
        for seed in range(3):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                distribute_items_restrictive(self.multiworld)
                placed = self.multiworld.get_location(NINJA, self.player).item
                self.assertIsNotNone(placed)
                self.assertFalse(placed.advancement)
                self.assertFalse(placed.useful)

    def test_the_pool_has_filler_for_it(self):
        excluded = [loc for loc in self.multiworld.get_locations(self.player)
                    if loc.progress_type is LocationProgressType.EXCLUDED]
        self.assertGreaterEqual(len(excluded), 1)
        filler = sum(1 for name in self.world.pool.item_names
                     if name in self.world.item_name_groups["Money Pouches"]
                     or name in self.world.item_name_groups["Traps"])
        self.assertGreaterEqual(filler, len(excluded))


class TestWorldRegistration(MedabotsTestBase):
    def test_game_name_and_ids(self):
        self.assertEqual(self.world.game, GAME_NAME)
        self.assertEqual(set(self.world.item_name_to_id), {i.name for i in self.world.data.items})
        self.assertEqual(len(set(self.world.location_name_to_id.values())), len(self.world.location_name_to_id))

    def test_groups_cover_the_item_and_location_pools(self):
        for group in ("Medaparts", "Medals", "Money Pouches", "Traps", "Head Parts", "Noctobat"):
            self.assertIn(group, self.world.item_name_groups)
        self.assertIn("Medabot Island", self.world.location_name_groups)
        self.assertEqual(len(self.world.item_name_groups["Medaparts"]), 480)

    def test_options_dataclass(self):
        self.assertIs(self.world.options_dataclass, MedabotsOptions)


class TestSpreaderTrade(MedabotsTestBase):
    """The right locker trade only works for a player who owns a Spreader, so logic needs it and the pool has it."""

    def test_the_trade_needs_a_spreader(self):
        self.collect_all_but([SPREADER])
        self.assertFalse(self.multiworld.state.can_reach_location(SPREADER_LOCATION, self.player))
        self.collect_by_name(SPREADER)
        self.assertTrue(self.multiworld.state.can_reach_location(SPREADER_LOCATION, self.player))

    def test_the_spreader_is_in_the_pool_and_progression(self):
        self.assertEqual(item_names(self).count(SPREADER), 1)
        self.assertEqual(self.world.create_item(SPREADER).classification, ItemClassification.progression)

    def test_the_spreader_never_locks_itself(self):
        for seed in range(3):
            with self.subTest(seed=seed):
                self.world_setup(seed=seed)
                distribute_items_restrictive(self.multiworld)
                placed = self.multiworld.get_location(SPREADER_LOCATION, self.player).item
                self.assertIsNotNone(placed)
                self.assertNotEqual(placed.name, SPREADER)


class TestSpreaderTradeWithoutBattleLogic(MedabotsTestBase):
    options = {**MedabotsTestBase.options, "battle_logic": "off", "part_weight": 0, "money_weight": 100}

    def test_the_spreader_is_still_in_the_pool_and_progression(self):
        self.assertEqual(item_names(self).count(SPREADER), 1)
        self.assertEqual(self.world.create_item(SPREADER).classification, ItemClassification.progression)
        self.collect_all_but([SPREADER])
        self.assertFalse(self.multiworld.state.can_reach_location(SPREADER_LOCATION, self.player))


class TestNoChestsNoSpreader(MedabotsTestBase):
    options = {**MedabotsTestBase.options, "shuffle_chests_and_pickups": False}

    def test_nothing_is_required(self):
        self.assertEqual(self.world.required_items, frozenset())


class TestRequiredItemWithNoRoom(MedabotsTestBase):
    auto_construct = False
    run_default_tests = False

    def test_clear_error_message(self):
        """One open location that requires two different items cannot be satisfied."""
        module = sys.modules[MedabotsRPGWorld.__module__]
        only_the_trade = lambda loc, options: (  # noqa: E731
            LocationProgressType.DEFAULT if loc.name == SPREADER_LOCATION else LocationProgressType.EXCLUDED)
        with mock.patch.object(module, "progress_type", side_effect=only_the_trade), \
                mock.patch.object(module, "items_always_required", return_value={SPREADER, "Medal: Cat"}), \
                self.assertRaisesRegex(OptionError, "Head: Spreader \\(Churlybear\\), Medal: Cat must be placed"):
            self.world_setup()


class TestExcludedLocationsStillReserveWhatTheyNeed(MedabotsTestBase):
    auto_construct = False
    run_default_tests = False

    def test_an_excluded_trade_still_reserves_the_spreader(self):
        """Checks what the world reserves, not the pool: the pool is drawn at random and may hold a Spreader."""
        module = sys.modules[MedabotsRPGWorld.__module__]
        only_the_trade = lambda loc, options: (  # noqa: E731
            LocationProgressType.EXCLUDED if loc.name == SPREADER_LOCATION else LocationProgressType.DEFAULT)
        with mock.patch.object(module, "progress_type", side_effect=only_the_trade), \
                mock.patch.object(module, "build_item_pool", wraps=module.build_item_pool) as build_pool:
            self.world_setup()
        self.assertEqual(self.world.required_items, frozenset({SPREADER}))
        build_pool.assert_called_once()
        self.assertIn(SPREADER, build_pool.call_args.kwargs["required"])
