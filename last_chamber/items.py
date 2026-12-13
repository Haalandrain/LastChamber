"""Item definitions shared by rules, AI, and UI."""

from dataclasses import dataclass
from enum import IntEnum


class Item(IntEnum):
    LENS = 0
    CIGARETTE = 1
    BEER = 2
    CUFFS = 3
    SAW = 4
    INVERTER = 5


@dataclass(frozen=True)
class ItemInfo:
    name: str
    summary: str
    description: str
    color: str


ITEMS = {
    Item.LENS: ItemInfo("放大镜", "私下查看膛内", "查看下一发。只有使用者能看到结果。", "#87b6b2"),
    Item.CIGARETTE: ItemInfo("香烟", "恢复 1 点生命", "恢复 1 点生命，生命已满时无法使用。", "#bca483"),
    Item.BEER: ItemInfo("啤酒", "弹出膛内弹药", "公开弹出下一发。弹出最后一发后立即装填，仍由你行动。", "#cead69"),
    Item.CUFFS: ItemInfo("手铐", "跳过对手行动", "跳过对手的下一次接手机会。已生效时无法叠加。", "#9ea8b7"),
    Item.SAW: ItemInfo("手锯", "下发实弹伤害 +1", "你的下一发实弹造成 2 点伤害。空包弹和退弹不会消耗增伤。", "#e37f69"),
    Item.INVERTER: ItemInfo("逆转器", "反转下一发", "将下一发实弹变为空包弹，反之亦然。结果向双方公开。", "#ba9bca"),
}

SUPPLY_CAPACITY = 7
ITEM_CAPACITY = 2
