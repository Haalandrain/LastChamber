"""Local settings and match statistics, written via atomic replacement."""

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from tempfile import NamedTemporaryFile

from .dealer_ai import Difficulty
from .game import MODES


@dataclass
class Settings:
    sound: bool = True
    reduced_motion: bool = False
    fullscreen: bool = False
    mode: str = "standard"
    difficulty: str = "NORMAL"
    quality: str = "medium"
    probability: bool = True
    resolution: str = "1280x720"


@dataclass
class Statistics:
    wins: int = 0
    losses: int = 0
    current_streak: int = 0
    best_streak: int = 0

    @property
    def completed(self) -> int:
        return self.wins + self.losses

    def record(self, won: bool) -> None:
        if won:
            self.wins += 1
            self.current_streak += 1
            self.best_streak = max(self.best_streak, self.current_streak)
        else:
            self.losses += 1
            self.current_streak = 0


@dataclass
class Profile:
    settings: Settings = field(default_factory=Settings)
    stats: Statistics = field(default_factory=Statistics)


class ProfileStore:
    def __init__(self, path: Path | None = None):
        data_root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
        self.path = path if path is not None else data_root / "LastChamber" / "profile.json"

    def load(self) -> Profile:
        profile = Profile()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return profile
        if not isinstance(data, dict):
            return profile
        saved_settings = data.get("settings")
        if isinstance(saved_settings, dict):
            for key in ("sound", "reduced_motion", "fullscreen", "probability"):
                if type(saved_settings.get(key)) is bool:
                    setattr(profile.settings, key, saved_settings[key])
            mode = saved_settings.get("mode")
            difficulty = saved_settings.get("difficulty")
            if isinstance(mode, str) and mode in MODES:
                profile.settings.mode = mode
            if isinstance(difficulty, str) and difficulty in Difficulty.__members__:
                profile.settings.difficulty = difficulty
            if saved_settings.get("quality") in ("low", "medium", "high"):
                profile.settings.quality = saved_settings["quality"]
            if saved_settings.get("resolution") in ("1280x720", "1600x900", "1920x1080", "2560x1440"):
                profile.settings.resolution = saved_settings["resolution"]
        saved_stats = data.get("stats")
        if isinstance(saved_stats, dict):
            for stat in fields(Statistics):
                value = saved_stats.get(stat.name)
                if type(value) is int and value >= 0:
                    setattr(profile.stats, stat.name, value)
            profile.stats.current_streak = min(profile.stats.current_streak, profile.stats.wins)
            profile.stats.best_streak = min(
                profile.stats.wins, max(profile.stats.current_streak, profile.stats.best_streak),
            )
        return profile

    def save(self, profile: Profile) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        pending = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent, delete=False) as file:
                pending = Path(file.name)
                json.dump(asdict(profile), file, ensure_ascii=False, indent=2)
            os.replace(pending, self.path)
        finally:
            if pending is not None and pending.exists():
                pending.unlink()
