"""Private chamber order. Other modules work with aggregate counts."""

from collections import deque
from enum import Enum
from random import Random


class Shell(Enum):
    LIVE = "实弹"
    BLANK = "空包弹"

    def flipped(self) -> "Shell":
        return Shell.BLANK if self is Shell.LIVE else Shell.LIVE


class Magazine:
    def __init__(self, order):
        self._shells = deque(order)

    @classmethod
    def load(cls, rng: Random, minimum: int, maximum: int) -> "Magazine":
        size = rng.randint(minimum, maximum)
        live = rng.randint(max(1, (size - 1) // 2), min(size - 1, (size + 1) // 2))
        order = [Shell.LIVE] * live + [Shell.BLANK] * (size - live)
        rng.shuffle(order)
        return cls(order)

    def counts(self) -> tuple[int, int]:
        live = self._shells.count(Shell.LIVE)
        return live, len(self._shells) - live

    def peek(self) -> Shell:
        return self._shells[0]

    def take(self) -> Shell:
        return self._shells.popleft()

    def flip(self) -> None:
        self._shells[0] = self._shells[0].flipped()
