"""Client game logic: location detection, item delivery, traps and their safety properties."""
import unittest

from ..data_loader import WorldData, get_world_data, part_item_name
from ..effects import (
    MAX_DELIVERIES_PER_TICK,
    TRAP_TIMEOUT_SECONDS,
    ClientState,
    Received,
    Snapshot,
    collection_goal_reached,
    detect_checked_locations,
    event_flag_bit,
    new_medal_record,
    plan_step,
    readable_tables,
    story_complete,
)
from .support import (
    ARMOR_SCALE,
    BATTLE_SCENE,
    CHAPTER_BYTE,
    ENCOUNTER_AREA,
    FLAG_BIT_MEDAL_ROOM,
    FLAG_BIT_SQUIDGUTS,
    FLAG_BIT_STORY_COMPLETE,
    FLAGS,
    FORCE_ENCOUNTER,
    IN_BATTLE,
    MEDAL_DISABLE,
    MEDALS,
    MEDIUM_POUCH,
    MONEY,
    PARTS,
    RAM_BASE,
    SAFE,
    SHAPED_ENCOUNTER,
    SHAPED_ENCOUNTER_AREA,
    SHAPED_FLAGS,
    SHAPED_MEDALS,
    SHAPED_MODE,
    SHAPED_MONEY,
    SHAPED_PARTS,
    SHAPED_SAFE,
    SHAPED_SCENE,
    SMALL_POUCH,
    FakeMemory,
    medal_table,
    shaped_data,
    verified_data,
)

SELF = "Ash"


def snapshot_of(data: WorldData, memory: FakeMemory) -> Snapshot:
    raw = {path: memory.read(ref.address, ref.size) for path, ref in readable_tables(data.memory_map)}
    return Snapshot(data.memory_map, raw)


class Harness:
    """Runs plan_step against a fake memory exactly like the client does: plan, guard-check, write, adopt state."""

    def __init__(self, data: WorldData | None = None, medal_table: bytes | None = None):
        self.data = data or verified_data()
        self.medal_table = medal_table
        self.memory = FakeMemory()
        self.state = ClientState()
        self.clock = 1000.0
        self.last = None

    def step(self, received=(), *, repair=False, strength="normal", mode="all", advance=0.0):
        self.clock += advance
        plan = plan_step(self.data, snapshot_of(self.data, self.memory), list(received), self.state, own_name=SELF,
                         strength=strength, message_mode=mode, now=self.clock, repair=repair,
                         medal_table=self.medal_table)
        for (address, expected), (_, new) in zip(plan.guards, plan.writes, strict=True):
            assert self.memory.read(address, len(expected)) == expected, "guard would fail"
            self.memory.write(address, new)
        self.state = plan.state
        self.last = plan
        return plan

    def receive(self, *names, sender=SELF, advancement=False):
        return [Received(name, sender, advancement) for name in names]


class TestDetection(unittest.TestCase):
    data = verified_data()

    def test_checked_locations_are_found_by_their_flag(self):
        memory = FakeMemory()
        wanted = {loc.id for loc in self.data.locations}
        self.assertEqual(detect_checked_locations(self.data, snapshot_of(self.data, memory), wanted), set())
        memory.set_bit(FLAGS, FLAG_BIT_SQUIDGUTS)
        self.assertEqual(detect_checked_locations(self.data, snapshot_of(self.data, memory), wanted), {20003})
        memory.set_bit(FLAGS, FLAG_BIT_MEDAL_ROOM)
        self.assertEqual(detect_checked_locations(self.data, snapshot_of(self.data, memory), wanted), {20001, 20003})

    def test_only_wanted_locations_are_reported(self):
        memory = FakeMemory()
        memory.set_bit(FLAGS, FLAG_BIT_SQUIDGUTS)
        self.assertEqual(detect_checked_locations(self.data, snapshot_of(self.data, memory), {20001}), set())

    def test_unverified_locations_without_detection_are_ignored(self):
        shipped = get_world_data()
        snapshot = Snapshot(shipped.memory_map, {})
        self.assertEqual(detect_checked_locations(shipped, snapshot, {loc.id for loc in shipped.locations}), set())

    def test_story_complete_flag(self):
        memory = FakeMemory()
        self.assertFalse(story_complete(self.data, snapshot_of(self.data, memory)))
        memory.set_bit(FLAGS, FLAG_BIT_STORY_COMPLETE)
        self.assertTrue(story_complete(self.data, snapshot_of(self.data, memory)))

    def test_collection_goals_count_unique_items(self):
        medals = [f"Medal: {name}" for name in ("Kuwagata", "Kabuto", "Bear")]
        self.assertFalse(collection_goal_reached(self.data, medals, "collect_medals", 4, 0))
        self.assertFalse(collection_goal_reached(self.data, medals + medals[:1], "collect_medals", 4, 0))
        self.assertTrue(collection_goal_reached(self.data, medals + ["Medal: Cat"], "collect_medals", 4, 0))
        self.assertFalse(collection_goal_reached(self.data, medals, "story_complete", 1, 1))
        self.assertFalse(collection_goal_reached(self.data, [], "collect_medaparts", 0, 0), "needs at least one")


class TestDelivery(unittest.TestCase):
    def test_a_part_sets_its_ownership_bit_model_major(self):
        harness = Harness()
        harness.step(harness.receive(part_item_name(harness.data.tables, 3, 2)))
        self.assertTrue(harness.memory.bit(PARTS, 3 * 4 + 2))
        self.assertEqual(harness.state.applied_index, 1)

    def test_a_part_sets_its_ownership_bit_slot_major(self):
        harness = Harness(verified_data(parts_layout="slot_major"))
        harness.step(harness.receive(part_item_name(harness.data.tables, 3, 2)))
        self.assertTrue(harness.memory.bit(PARTS, 2 * 120 + 3))

    def test_a_medal_sets_its_bit(self):
        harness = Harness()
        harness.step(harness.receive("Medal: Kabuto"))
        self.assertTrue(harness.memory.bit(MEDALS, 1))

    def test_money_is_added_and_clamped_to_the_maximum(self):
        harness = Harness()
        harness.memory.set_u32(MONEY, 1000)
        harness.step(harness.receive("Money Pouch (Medium)"))
        self.assertEqual(harness.memory.u32(MONEY), 1000 + MEDIUM_POUCH)
        harness.memory.set_u32(MONEY, 998_000)
        harness.step(harness.receive("Money Pouch (Medium)", "Money Pouch (Large)"))  # only the second is new
        self.assertEqual(harness.memory.u32(MONEY), 999_999)

    def test_nothing_is_delivered_twice(self):
        harness = Harness()
        received = harness.receive("Money Pouch (Small)", part_item_name(harness.data.tables, 0, 0))
        harness.step(received)
        harness.step(received)
        harness.step(received, repair=True)
        self.assertEqual(harness.memory.u32(MONEY), SMALL_POUCH)
        self.assertEqual(harness.state.applied_index, 2)

    def test_nothing_happens_in_an_unsafe_state(self):
        harness = Harness()
        harness.memory.set_byte(SAFE, 1)
        harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual(harness.memory.u32(MONEY), 0)
        self.assertEqual(harness.state.applied_index, 0)
        harness.memory.set_byte(SAFE, 0)
        harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual(harness.memory.u32(MONEY), SMALL_POUCH)

    def test_nothing_happens_when_the_safe_state_address_is_unknown(self):
        shipped = get_world_data()  # memory map without any address: the client must not guess
        plan = plan_step(shipped, Snapshot(shipped.memory_map, {}), [Received("Money Pouch (Small)", SELF, False)],
                         ClientState(), own_name=SELF, strength="normal", message_mode="all", now=0, repair=True)
        self.assertEqual((plan.writes, plan.state.applied_index), ([], 0))

    def test_deliveries_are_rationed_per_tick(self):
        harness = Harness()
        harness.step(harness.receive(*["Money Pouch (Small)"] * 10))
        self.assertEqual(harness.state.applied_index, MAX_DELIVERIES_PER_TICK)
        harness.step(harness.receive(*["Money Pouch (Small)"] * 10))
        harness.step(harness.receive(*["Money Pouch (Small)"] * 10))
        self.assertEqual(harness.state.applied_index, 10)
        self.assertEqual(harness.memory.u32(MONEY), 10 * SMALL_POUCH)

    def test_unknown_item_names_are_skipped_not_stuck_on(self):
        harness = Harness()
        harness.step(harness.receive("Item From The Future", "Money Pouch (Small)"))
        self.assertEqual(harness.state.applied_index, 2)
        self.assertEqual(harness.memory.u32(MONEY), SMALL_POUCH)

    def test_loading_an_older_save_is_repaired(self):
        harness = Harness()
        received = harness.receive(part_item_name(harness.data.tables, 5, 1), "Medal: Cat")
        harness.step(received)
        harness.memory.ram[:] = bytes(len(harness.memory.ram))  # "load an older save": everything gone
        harness.step(received, repair=False)
        self.assertFalse(harness.memory.bit(PARTS, 5 * 4 + 1))
        plan = harness.step(received, repair=True)
        self.assertTrue(harness.memory.bit(PARTS, 5 * 4 + 1))
        self.assertTrue(harness.memory.bit(MEDALS, 26))
        self.assertEqual(plan.announcements, [], "repairs are silent")

    def test_repair_never_removes_anything(self):
        harness = Harness()
        harness.memory.set_bit(PARTS, 17)  # a part the player found in the game itself
        harness.step(harness.receive(part_item_name(harness.data.tables, 0, 0)), repair=True)
        self.assertTrue(harness.memory.bit(PARTS, 17))

    def test_writes_are_guarded_by_the_exact_bytes_that_were_read(self):
        harness = Harness()
        harness.memory.set_u32(MONEY, 1234)
        plan = harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual(plan.guards, [(MONEY, (1234).to_bytes(4, "little"))])
        self.assertEqual(plan.writes, [(MONEY, (1234 + SMALL_POUCH).to_bytes(4, "little"))])

    def test_an_item_that_cannot_be_delivered_blocks_without_losing_it(self):
        data = verified_data()
        harness = Harness(data)
        # make the money table vanish from the snapshot: the pouch cannot be delivered, so it must stay pending
        snapshot = snapshot_of(data, harness.memory)
        del snapshot.raw["tables.money"]
        plan = plan_step(data, snapshot, harness.receive("Money Pouch (Small)"), ClientState(), own_name=SELF,
                         strength="normal", message_mode="all", now=0, repair=False)
        self.assertEqual((plan.state.applied_index, plan.writes), (0, []))


class TestAnnouncements(unittest.TestCase):
    def texts(self, mode, *received):
        harness = Harness()
        return harness.step(list(received), mode=mode).announcements

    def test_modes(self):
        own = Received("Medal: Cat", SELF, True)
        other = Received("Money Pouch (Small)", "Misty", False)
        self.assertEqual(self.texts("all", own, other), ["Found Medal: Cat", "Received Money Pouch (Small) from Misty"])
        self.assertEqual(self.texts("progression_only", own, other), ["Found Medal: Cat"])
        self.assertEqual(self.texts("none", own, other), [])


class TestTraps(unittest.TestCase):
    def trap_harness(self):
        harness = Harness()
        harness.memory.set_u32(MONEY, 1000)
        harness.memory.set_byte(ARMOR_SCALE, 100)
        return harness

    def test_money_drain_takes_a_share_and_never_goes_below_zero(self):
        for strength, expected in (("mild", 900), ("normal", 750), ("harsh", 500)):
            harness = self.trap_harness()
            harness.step(harness.receive("Money Drain Trap"), strength=strength)
            self.assertEqual(harness.memory.u32(MONEY), expected, strength)
        harness = Harness()
        harness.step(harness.receive("Money Drain Trap"))
        self.assertEqual(harness.memory.u32(MONEY), 0)

    def test_rusty_armor_lasts_exactly_one_battle(self):
        harness = self.trap_harness()
        harness.step(harness.receive("Rusty Armor Trap"))
        self.assertEqual(harness.memory.byte(ARMOR_SCALE), 60)
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.step(harness.receive("Rusty Armor Trap"))
        self.assertEqual(harness.memory.byte(ARMOR_SCALE), 60, "still active during the battle")
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.step(harness.receive("Rusty Armor Trap"))
        self.assertEqual(harness.memory.byte(ARMOR_SCALE), 100, "restored when the battle is over")
        self.assertEqual(harness.state.traps, [])

    def test_medal_nap_harsh_lasts_two_battles(self):
        harness = self.trap_harness()
        received = harness.receive("Medal Nap Trap")
        harness.step(received, strength="harsh")
        self.assertEqual(harness.memory.byte(MEDAL_DISABLE), 1)
        for battle in (1, 2):
            harness.memory.set_byte(IN_BATTLE, 1)
            harness.step(received, strength="harsh")
            harness.memory.set_byte(IN_BATTLE, 0)
            harness.step(received, strength="harsh")
            self.assertEqual(harness.memory.byte(MEDAL_DISABLE), 1 if battle == 1 else 0)

    def test_ambush_is_re_armed_between_battles_for_a_series(self):
        harness = self.trap_harness()
        received = harness.receive("Ambush Trap")
        harness.step(received, strength="harsh")
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)
        harness.memory.set_byte(FORCE_ENCOUNTER, 0)  # the game consumed the flag and started a battle
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.step(received, strength="harsh")
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1, "second ambush of the series")
        self.assertEqual(len(harness.state.traps), 1)

    def test_ambush_waits_for_a_map_with_random_encounters(self):
        """Written anywhere else, the counter is reset by the next map load and the trap is lost (play-test TR-5)."""
        harness = self.trap_harness()
        harness.memory.set_byte(ENCOUNTER_AREA, 0)  # a town
        harness.step(harness.receive("Ambush Trap", "Money Pouch (Small)"))
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 0, "not armed in town")
        self.assertEqual(harness.state.applied_index, 2, "the items after it still arrive")
        self.assertEqual(harness.memory.u32(MONEY), 1000 + SMALL_POUCH)
        harness.step(harness.receive("Ambush Trap", "Money Pouch (Small)"), advance=TRAP_TIMEOUT_SECONDS * 10)
        self.assertEqual(len(harness.state.traps), 1, "no timeout while it waits")
        harness.memory.set_byte(ENCOUNTER_AREA, 1)  # walked onto a route
        harness.step(harness.receive("Ambush Trap", "Money Pouch (Small)"))
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)

    def test_ambush_is_taken_back_when_the_player_leaves_before_it_fires(self):
        harness = self.trap_harness()
        received = harness.receive("Ambush Trap")
        harness.step(received)
        self.assertTrue(harness.state.traps[0].armed)
        harness.memory.set_byte(FORCE_ENCOUNTER, 0)  # the map load reset the counter
        harness.memory.set_byte(ENCOUNTER_AREA, 0)
        harness.step(received, advance=1.0)  # the client sees the new map within a poll
        harness.step(received, advance=TRAP_TIMEOUT_SECONDS * 10)
        self.assertEqual((len(harness.state.traps), harness.state.traps[0].armed), (1, False), "waiting again")
        harness.memory.set_byte(ENCOUNTER_AREA, 1)
        harness.step(received)
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1, "armed again on the next encounter map")

    def test_a_waiting_ambush_is_not_used_up_by_a_story_battle(self):
        harness = self.trap_harness()
        harness.memory.set_byte(ENCOUNTER_AREA, 0)
        received = harness.receive("Ambush Trap")
        harness.step(received)
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.step(received)
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.step(received)
        self.assertEqual(len(harness.state.traps), 1)
        harness.memory.set_byte(ENCOUNTER_AREA, 1)
        harness.step(received)
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)

    def test_ambush_is_never_armed_in_an_unsafe_state(self):
        harness = self.trap_harness()
        harness.memory.set_byte(ENCOUNTER_AREA, 0)
        received = harness.receive("Ambush Trap")
        harness.step(received)
        harness.memory.set_byte(ENCOUNTER_AREA, 1)
        harness.memory.set_byte(SAFE, 1)  # a dialogue on the route
        harness.step(received)
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 0)
        harness.memory.set_byte(SAFE, 0)
        harness.step(received)
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)

    def test_the_next_ambush_of_a_series_also_waits_for_an_encounter_map(self):
        harness = self.trap_harness()
        received = harness.receive("Ambush Trap")
        harness.step(received, strength="harsh")
        harness.memory.set_byte(FORCE_ENCOUNTER, 0)
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.memory.set_byte(ENCOUNTER_AREA, 0)  # the battle ended on a map without encounters
        harness.step(received, strength="harsh")
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 0)
        harness.memory.set_byte(ENCOUNTER_AREA, 1)
        harness.step(received, strength="harsh")
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)

    def test_without_the_encounter_area_an_ambush_is_armed_at_once(self):
        harness = Harness(verified_data(with_encounter_area=False))
        harness.memory.set_byte(ENCOUNTER_AREA, 0)  # not read: the memory map does not know the address
        harness.step(harness.receive("Ambush Trap"))
        self.assertEqual(harness.memory.byte(FORCE_ENCOUNTER), 1)

    def test_closing_a_menu_that_looks_like_a_battle_does_not_use_up_a_trap(self):
        harness = self.trap_harness()
        received = harness.receive("Ambush Trap")
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.memory.set_byte(BATTLE_SCENE, 3)  # the B menu's Medabots screen satisfies in_battle as well
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.step(received, strength="harsh")
        self.assertEqual((harness.state.traps[0].battles_left, harness.state.traps[0].armed), (2, True))

    def test_without_the_battle_scene_every_battle_state_counts(self):
        harness = Harness(verified_data(with_battle_scene=False))
        received = harness.receive("Ambush Trap")
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 1)
        harness.memory.set_byte(BATTLE_SCENE, 3)  # not read: the memory map does not know the address
        harness.step(received, strength="harsh")
        harness.memory.set_byte(IN_BATTLE, 0)
        harness.step(received, strength="harsh")
        self.assertEqual(harness.state.traps[0].battles_left, 1)

    def test_every_trap_is_lifted_after_a_timeout_even_if_no_battle_is_ever_reported(self):
        harness = self.trap_harness()
        harness.step(harness.receive("Rusty Armor Trap"))
        harness.step(harness.receive("Rusty Armor Trap"), advance=TRAP_TIMEOUT_SECONDS + 1)
        self.assertEqual(harness.memory.byte(ARMOR_SCALE), 100)
        self.assertEqual(harness.state.traps, [])

    def test_traps_do_not_stack(self):
        harness = self.trap_harness()
        harness.step(harness.receive("Rusty Armor Trap", "Rusty Armor Trap"))
        self.assertEqual(len(harness.state.traps), 1)

    def test_traps_never_fire_in_an_unsafe_state(self):
        harness = self.trap_harness()
        harness.memory.set_byte(SAFE, 1)
        harness.step(harness.receive("Money Drain Trap", "Rusty Armor Trap"))
        self.assertEqual((harness.memory.u32(MONEY), harness.memory.byte(ARMOR_SCALE)), (1000, 100))
        self.assertEqual(harness.state.applied_index, 0, "deferred, not dropped")

    def test_trap_without_its_memory_entry_fizzles_instead_of_guessing(self):
        harness = Harness(verified_data(with_optional=False))
        harness.step(harness.receive("Rusty Armor Trap"))
        self.assertEqual(harness.state.applied_index, 1)
        self.assertEqual(harness.state.traps, [])
        self.assertEqual(harness.memory.writes, [])


class TestCalibratedShapes(unittest.TestCase):
    """The table shapes calibration found in the real game: nibble event flags, two-byte part counts and the medal
    case of 64-byte records."""

    data = shaped_data()

    def harness(self):
        harness = Harness(self.data, medal_table=medal_table())
        harness.memory.set_byte(SHAPED_MODE, 1)  # the field
        harness.memory.set_byte(SHAPED_ENCOUNTER_AREA, 1)  # on a map with random encounters
        return harness

    def snapshot(self, memory):
        return snapshot_of(self.data, memory)

    def field_memory(self) -> FakeMemory:
        """A fake game in the field: the main mode is 1, the only place checks and the goal are read."""
        memory = FakeMemory()
        memory.set_byte(SHAPED_MODE, 1)
        return memory

    def set_event(self, memory, flag, value=0, done=True):
        nibble = (8 if done else 0) | value
        address = SHAPED_FLAGS + (flag >> 1)
        shift = 4 if flag % 2 == 0 else 0
        memory.set_byte(address, (memory.byte(address) & ~(0xF << shift)) | (nibble << shift))

    def test_event_flags_share_a_byte(self):
        self.assertEqual(event_flag_bit(148), 74 * 8 + 7)
        self.assertEqual(event_flag_bit(1609), 804 * 8 + 3)

    def test_locations_are_found_by_their_event_flag(self):
        memory = self.field_memory()
        wanted = {loc.id for loc in self.data.locations}
        self.set_event(memory, 1610)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20011})
        self.set_event(memory, 1611)  # the neighbour in the same byte
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20011, 20012})

    def test_event_value_detection(self):
        memory = self.field_memory()
        wanted = {20006}
        self.set_event(memory, 606, value=0, done=True)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "done alone")
        self.set_event(memory, 606, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20006})

    def test_water_maze_spots_that_set_no_done_flag_are_found_by_the_value_of_their_event(self):
        """Scripts 1766 and 1767 only raise their event's value to 1 (plan 010 stage 2), 1768 sets the done flag."""
        memory = self.field_memory()
        wanted = {20042, 20043, 20044}
        self.set_event(memory, 1766, value=0, done=True)
        self.set_event(memory, 1767, value=0, done=True)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "done alone")
        self.set_event(memory, 1766, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20042})
        self.set_event(memory, 1767, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20042, 20044})
        self.set_event(memory, 1768)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20042, 20043, 20044})

    def test_kannies_boxes_are_found_only_once_the_scene_value_of_event_399_is_there(self):
        """Script 104 sets both done bits early in chapter 2, before the player has chosen anything; 397 clears them
        and sets event 399 to 3 (plan 010 stage 3)."""
        memory = self.field_memory()
        wanted = {20059, 20062}
        self.set_event(memory, 402)
        self.set_event(memory, 403)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "both bits early")
        self.set_event(memory, 399, value=2, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "value 2")
        self.set_event(memory, 403, done=False)
        self.set_event(memory, 399, value=3, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20059}, "big box taken")
        self.set_event(memory, 403)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20059, 20062})

    def test_the_small_box_is_not_found_by_the_value_the_big_box_writes_to_it(self):
        """Taking the big box (402) also writes value 1 to event 403 but never its done bit."""
        memory = self.field_memory()
        self.set_event(memory, 399, value=3, done=False)
        self.set_event(memory, 402)
        self.set_event(memory, 403, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20059, 20062}), {20059})

    def test_nae_gift_is_found_by_the_value_every_giver_writes_to_event_171(self):
        """Her four givers set event 171 to 1 to 4 (218, 219 or 220, 221); their own done bits are scene dependent."""
        memory = self.field_memory()
        self.set_event(memory, 218)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20060}), set(), "done bit alone")
        for value in (1, 2, 3, 4):
            self.set_event(memory, 171, value=value, done=False)
            self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20060}), {20060}, value)

    def test_the_right_side_medal_is_found_by_the_value_not_by_the_done_bit(self):
        """Script 104 sets the done bit of 2101 and 305 clears it; only the pickup sets the value 1."""
        memory = self.field_memory()
        self.set_event(memory, 2101, value=0, done=True)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20061}), set(), "done alone")
        self.set_event(memory, 2101, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20061}), {20061})

    def test_a_trainer_robattle_is_found_only_after_the_won_fight(self):
        """Plan 011: script 63 and 407 set only the value 1 after the win (the done bit alone is no check), 324 sets its
        done bit after the win. A lost fight is a game over and leaves the event at 0, so nothing is read."""
        memory = self.field_memory()
        wanted = {20201, 20202, 20208}
        self.set_event(memory, 63, value=0, done=True)
        self.set_event(memory, 407, value=0, done=True)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "done bit only")
        self.set_event(memory, 63, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20201})
        self.set_event(memory, 324)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20201, 20202})
        self.set_event(memory, 407, value=1, done=False)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20201, 20202, 20208})

    def test_the_ninja_park_prize_needs_a_finished_tour(self):
        memory = self.field_memory()
        wanted = {20013}
        self.set_event(memory, 1971)  # what the ending's script 157 leaves behind
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "ending only")
        self.set_event(memory, 1971, done=False)
        self.set_event(memory, 2018)  # the tour has started
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), set(), "tour under way")
        self.set_event(memory, 1971)
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), wanted), {20013}, "tour finished")

    def test_the_ninja_park_prize_ignores_neighbouring_events(self):
        memory = self.field_memory()
        self.set_event(memory, 1970)  # shares 1971's byte
        self.set_event(memory, 2019)  # shares 2018's byte
        self.assertEqual(detect_checked_locations(self.data, self.snapshot(memory), {20013}), set())

    def test_all_detection_needs_every_part(self):
        detect = {"type": "all", "of": [{"type": "event", "flag": 1608},
                                        {"type": "event_value", "flag": 606, "value": 1}]}
        memory = self.field_memory()
        self.assertFalse(self.snapshot(memory).detected(detect), "neither")
        self.set_event(memory, 1608)
        self.assertFalse(self.snapshot(memory).detected(detect), "first part only")
        self.set_event(memory, 1608, done=False)
        self.set_event(memory, 606, value=1)
        self.assertFalse(self.snapshot(memory).detected(detect), "second part only")
        self.set_event(memory, 1608)
        self.assertTrue(self.snapshot(memory).detected(detect), "both")

    def test_story_complete_is_the_ending_event(self):
        memory = self.field_memory()
        memory.set_byte(SHAPED_FLAGS + CHAPTER_BYTE, 9)
        self.set_event(memory, 146)  # the neighbour in the same byte
        self.assertFalse(story_complete(self.data, self.snapshot(memory)), "the last chapter alone is not the end")
        self.set_event(memory, 147)
        self.assertTrue(story_complete(self.data, self.snapshot(memory)))

    def test_checks_and_the_goal_are_only_read_in_the_field(self):
        memory = self.field_memory()
        self.set_event(memory, 1610)
        self.set_event(memory, 147)
        wanted = {loc.id for loc in self.data.locations}
        for mode in (0, 2, 3, 0xFF):  # a Robattle or the B menu, a scene change, the title screen, a wiped mode byte
            memory.set_byte(SHAPED_MODE, mode)
            snapshot = self.snapshot(memory)
            self.assertEqual(detect_checked_locations(self.data, snapshot, wanted), set(), f"mode {mode}")
            self.assertFalse(story_complete(self.data, snapshot), f"mode {mode}")
        memory.set_byte(SHAPED_MODE, 1)
        snapshot = self.snapshot(memory)
        self.assertEqual(detect_checked_locations(self.data, snapshot, wanted), {20011})
        self.assertTrue(story_complete(self.data, snapshot))

    def test_a_wiped_flag_table_is_not_a_game_in_progress(self):
        """Choosing New Game fills RAM with 0xFF: every flag reads as set, which must not read as every check made."""
        memory = self.field_memory()
        memory.ram[SHAPED_FLAGS - RAM_BASE:SHAPED_FLAGS - RAM_BASE + 2048] = b"\xFF" * 2048
        snapshot = self.snapshot(memory)
        self.assertFalse(snapshot.game_is_running())
        self.assertEqual(detect_checked_locations(self.data, snapshot, {loc.id for loc in self.data.locations}), set())
        self.assertFalse(story_complete(self.data, snapshot))
        memory.ram[SHAPED_FLAGS - RAM_BASE:SHAPED_FLAGS - RAM_BASE + 2048] = bytes(2048)  # the new game's clean flags
        self.assertTrue(self.snapshot(memory).game_is_running())

    def test_an_unknown_mode_is_not_held_against_the_game_but_a_wipe_still_is(self):
        shipped = get_world_data().memory_map
        self.assertTrue(Snapshot(shipped, {"tables.game_flags": bytes(2048)}).game_is_running(), "mode not read")
        self.assertFalse(Snapshot(shipped, {"tables.game_flags": b"\xFF" * 2048}).game_is_running())

    def test_byte_detection_reads_one_byte(self):
        memory = FakeMemory()
        detect = {"type": "byte_at_least", "table": "game_flags", "offset": CHAPTER_BYTE, "value": 9}
        for chapter, done in ((0, False), (8, False), (9, True), (10, True)):
            memory.set_byte(SHAPED_FLAGS + CHAPTER_BYTE, chapter)
            self.assertEqual(self.snapshot(memory).detected(detect), done, chapter)

    def test_ambush_sets_the_encounter_counter_to_its_trigger_value(self):
        harness = self.harness()
        harness.step(harness.receive("Ambush Trap"))
        self.assertEqual(harness.memory.byte(SHAPED_ENCOUNTER), 32)

    def test_the_medabots_screen_is_no_battle_for_a_trap_but_a_robattle_is(self):
        """The B menu's Medabots (3) and Medaparts (5) screens share sub-scenes with a Robattle (play-test)."""
        harness = self.harness()
        received = harness.receive("Ambush Trap")
        harness.step(received, strength="harsh")
        for mode, scene in ((0, 3), (0, 5), (1, 0)):  # into the Medabots and Medaparts screens and back to the field
            harness.memory.set_byte(SHAPED_MODE, mode)
            harness.memory.set_byte(SHAPED_SCENE, scene)
            harness.step(received, strength="harsh")
        self.assertEqual(harness.state.traps[0].battles_left, 2, "a menu visit is not a battle")
        harness.memory.set_byte(SHAPED_ENCOUNTER, 0)  # the game starts the Robattle and resets the counter
        for mode, scene in ((0, 6), (0, 7), (0, 3), (0, 5), (1, 0)):  # setup, turns, the shared scenes, the field
            harness.memory.set_byte(SHAPED_MODE, mode)
            harness.memory.set_byte(SHAPED_SCENE, scene)
            harness.step(received, strength="harsh")
        self.assertEqual(harness.state.traps[0].battles_left, 1, "the Robattle counts once")
        self.assertEqual(harness.memory.byte(SHAPED_ENCOUNTER), 32, "the second Ambush of the series is armed")

    def test_a_part_raises_its_count_from_zero_only(self):
        harness = self.harness()
        name = part_item_name(self.data.tables, 39, 3)
        harness.step(harness.receive(name))
        address = SHAPED_PARTS + 3 * 240 + 39 * 2
        self.assertEqual((harness.memory.byte(address), harness.memory.byte(address + 1)), (1, 0))
        harness.memory.set_byte(address, 5)
        harness.step(harness.receive(name), repair=True)
        self.assertEqual(harness.memory.byte(address), 5, "owning more is left alone")

    def test_a_medal_becomes_a_record_like_the_game_makes(self):
        harness = self.harness()
        harness.memory.set_byte(SHAPED_MEDALS + 64, 0x01)  # the game keeps a slot number in the low bits
        harness.memory.write(SHAPED_MEDALS, new_medal_record(2, medal_table()[32:48], [0] * 30, 0, "Tortoise", 64))
        harness.step(harness.receive("Medal: Bat"))
        record = harness.memory.read(SHAPED_MEDALS + 64, 64)
        self.assertEqual(record[:10], bytes([0x81, 15, 100, 0, 15, 0, 1, 7, 0, 0]))
        self.assertEqual(record[0x0A:0x18], bytes([2, 1, 20]) + bytes([0xFE]) * 11, "BAT, padded")
        self.assertEqual(record[0x20:0x28], bytes([8, 0, 8, 0, 0, 0, 6, 6]))

    def test_a_medal_is_not_added_twice(self):
        harness = self.harness()
        harness.step(harness.receive("Medal: Bat"))
        harness.step(harness.receive("Medal: Bat"), repair=True)
        used = [harness.memory.byte(SHAPED_MEDALS + 64 * i) & 0x80 for i in range(30)]
        self.assertEqual(sum(1 for flag in used if flag), 1)

    def test_new_medals_start_between_the_best_and_the_fourth_best(self):
        record = new_medal_record(5, medal_table()[80:96], [40, 30, 20, 10] + [0] * 26, 0, "Spider", 64)
        self.assertEqual(record[5], 25)
        self.assertEqual(int.from_bytes(record[2:4], "little"), 2600)
        self.assertEqual(record[8], 0, "level 25 is below the first threshold of 30")
        self.assertEqual(record[0x20], 24, "base 8 times (25 // 10 + 1)")

    def test_medals_wait_without_the_rom_medal_table(self):
        harness = Harness(self.data)
        harness.step(harness.receive("Medal: Bat"))
        self.assertEqual(harness.state.applied_index, 0)
        self.assertEqual(harness.memory.writes, [])

    def test_nothing_is_delivered_during_a_battle(self):
        harness = self.harness()
        harness.memory.set_byte(SHAPED_MODE, 0)
        harness.memory.set_byte(SHAPED_SCENE, 7)
        snapshot = snapshot_of(self.data, harness.memory)
        self.assertEqual((snapshot.state_is_set("in_battle"), snapshot.state_is_set("safe_to_deliver")), (True, False))
        harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual((harness.memory.u32(SHAPED_MONEY), harness.state.applied_index), (0, 0))
        harness.memory.set_byte(SHAPED_MODE, 1)
        harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual(harness.memory.u32(SHAPED_MONEY), SMALL_POUCH)

    def test_the_menu_and_the_title_screen_are_neither_safe_nor_a_battle(self):
        harness = self.harness()
        for mode, scene in ((0, 1), (0, 2), (3, 0)):  # B menu, Medawatch screen, title screen
            harness.memory.set_byte(SHAPED_MODE, mode)
            harness.memory.set_byte(SHAPED_SCENE, scene)
            snapshot = snapshot_of(self.data, harness.memory)
            self.assertEqual((snapshot.state_is_set("safe_to_deliver"), snapshot.state_is_set("in_battle")),
                             (False, False), (mode, scene))

    def test_nothing_is_delivered_while_a_script_runs(self):
        harness = self.harness()
        harness.memory.set_byte(SHAPED_SAFE, 1)
        harness.step(harness.receive("Money Pouch (Small)"))
        self.assertEqual(harness.state.applied_index, 0)
