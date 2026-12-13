"""Immutable player values shared by the real match and AI branches."""

from dataclasses import dataclass, replace
from enum import IntEnum

from .items import Item


class Side(IntEnum):
    PLAYER = 0
    DEALER = 1

    @property
    def other(self) -> "Side":
        return Side.DEALER if self is Side.PLAYER else Side.PLAYER

    @property
    def label(self) -> str:
        return "你" if self is Side.PLAYER else "庄家"


@dataclass(frozen=True)
class Player:
    hp: int
    maximum: int
    stock: tuple[int, ...] = (0,) * len(Item)
    cuffed: bool = False
    boosted: bool = False

    def add_item(self, item: Item, change: int) -> "Player":
        stock = list(self.stock)
        stock[item] += change
        return replace(self, stock=tuple(stock))

    def heal(self) -> "Player":
        return replace(self, hp=min(self.maximum, self.hp + 1))

    def hurt(self, damage: int) -> "Player":
        return replace(self, hp=max(0, self.hp - damage))
