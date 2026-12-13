from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from last_chamber.statistics import Profile, ProfileStore


class ProfileTests(unittest.TestCase):
    def test_profile_round_trip_and_streak_rollover(self):
        with TemporaryDirectory() as temp:
            store = ProfileStore(Path(temp) / "data" / "profile.json")
            profile = store.load()
            self.assertEqual(profile, Profile())
            profile.settings.sound = False
            profile.settings.reduced_motion = True
            profile.settings.mode = "endurance"
            for won in (True, True, False, True):
                profile.stats.record(won)
            store.save(profile)
            self.assertEqual(store.load(), profile)
            self.assertEqual((profile.stats.wins, profile.stats.losses, profile.stats.best_streak, profile.stats.current_streak), (3, 1, 2, 1))
            self.assertEqual(list(store.path.parent.iterdir()), [store.path])

    def test_malformed_profile_falls_back_to_defaults(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            for text in ('{"settings":', '[]', '{"settings":{"mode":[],"sound":"false"},"stats":{"wins":-1}}'):
                path.write_text(text, encoding="utf-8")
                self.assertEqual(ProfileStore(path).load(), Profile())
