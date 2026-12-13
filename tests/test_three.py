import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from random import Random

from last_chamber.game import Match, MODES, Position, Shot
from last_chamber.ammunition import Magazine, Shell
from last_chamber.player import Player, Side
from last_chamber.statistics import ProfileStore


class ThreeTests(unittest.TestCase):
    def test_previous_settings_have_new_defaults(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            path.write_text('{"settings":{"sound":false,"mode":"quick"},"stats":{"wins":7}}')
            profile = ProfileStore(path).load()
            self.assertEqual(profile.stats.wins, 7)
            self.assertEqual(profile.settings.mode, "quick")
            self.assertFalse(profile.settings.sound)
            self.assertTrue(profile.settings.probability)
            self.assertEqual(profile.settings.quality, "medium")

    def test_graphics_settings_round_trip(self):
        with TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp) / "profile.json")
            profile = store.load()
            profile.settings.quality = "low"
            profile.settings.probability = False
            profile.settings.resolution = "1920x1080"
            store.save(profile)
            self.assertEqual(store.load(), profile)

    def test_damage_totals_use_actual_lost_hp(self):
        match = Match(MODES["standard"], Random(191))
        match._magazine = Magazine([Shell.LIVE] * 3)
        match._position = Position((Player(4, 4, boosted=True), Player(1, 4)), Side.PLAYER, 3, 0, 1)
        match.act(Side.PLAYER, Shot.OPPONENT)
        self.assertEqual(match.totals.dealt, 1)
        self.assertEqual(match.totals.received, 0)

    def test_self_damage_is_not_dealt_damage(self):
        match = Match(MODES["standard"], Random(190))
        match._magazine = Magazine([Shell.LIVE] * 3)
        match._position = Position((Player(4, 4), Player(4, 4)), Side.PLAYER, 3, 0, 1)
        match.act(Side.PLAYER, Shot.SELF)
        match.act(Side.DEALER, Shot.SELF)
        self.assertEqual(match.totals.dealt, 0)
        self.assertEqual(match.totals.received, 1)
