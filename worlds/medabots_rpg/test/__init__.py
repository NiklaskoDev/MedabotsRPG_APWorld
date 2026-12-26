"""Shared test base. Tests run against the data shipped with the world with default options, except that missable
locations may hold important items: with the default (filler only) the right locker trade is not reserved a Spreader, so
AP's own "everything is reachable with every item" suite could not reach it."""
from test.bases import WorldTestBase

from ..constants import GAME_NAME


class MedabotsTestBase(WorldTestBase):
    game = GAME_NAME
    options = {"include_missable_locations": True}
