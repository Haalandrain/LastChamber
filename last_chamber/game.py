"""Match state, legal actions, and deterministic rules for a known shell."""

from dataclasses import dataclass, replace
from enum import Enum
from random import Random

from .ammunition import Magazine, Shell
from .items import ITEMS, ITEM_CAPACITY, SUPPLY_CAPACITY, Item
from .player import Player, Side


@dataclass(frozen=True)
class Mode:
    name: str
    hp: int
    minimum_shells: int
    maximum_shells: int
    supply: int


MODES = {
    "quick": Mode("短局", 3, 4, 5, 2),
    "standard": Mode("标准", 4, 5, 7, 3),
    "endurance": Mode("耐久", 6, 6, 8, 4),
}


class Shot(Enum):
    OPPONENT = "对准庄家"
    SELF = "对准自己"


Action = Item | Shot
CHAMBER_ACTIONS = frozenset((Shot.OPPONENT, Shot.SELF, Item.LENS, Item.BEER, Item.INVERTER))


@dataclass(frozen=True)
class Position:
    players: tuple[Player, Player]
    actor: Side
    live: int
    blank: int
    round_number: int
    public_shell: Shell | None = None
    private_shell: Shell | None = None

    @property
    def winner(self) -> Side | None:
        for side in Side:
            if self.players[side].hp == 0:
                return side.other
        return None

    @property
    def total(self) -> int:
        return self.live + self.blank

    @property
    def known_shell(self) -> Shell | None:
        if not self.total:
            return None
        if not self.blank:
            return Shell.LIVE
        if not self.live:
            return Shell.BLANK
        return self.public_shell or self.private_shell

    @property
    def live_probability(self) -> float | None:
        if not self.total:
            return None
        if self.known_shell is not None:
            return float(self.known_shell is Shell.LIVE)
        return self.live / self.total

    def invalid_reason(self, action: Action) -> str:
        if self.winner is not None:
            return "对局已结束"
        if not self.total:
            return "正在装填"
        if isinstance(action, Shot):
            return ""
        player = self.players[self.actor]
        if not player.stock[action]:
            return "库存为零"
        if action is Item.LENS and self.known_shell is not None:
            return "已知下一发类型"
        if action is Item.CIGARETTE and player.hp >= player.maximum:
            return "生命值已满"
        if action is Item.CUFFS and self.players[self.actor.other].cuffed:
            return "对手已被限制"
        if action is Item.SAW and player.boosted:
            return "增伤已经生效"
        return ""

    def legal_actions(self) -> tuple[Action, ...]:
        return tuple(action for action in (*Shot, *Item) if not self.invalid_reason(action))


@dataclass(frozen=True)
class Event:
    kind: str
    title: str
    detail: str
    actor: Side | None = None
    target: Side | None = None
    shell: Shell | None = None
    damage: int = 0
    item: Item | None = None

    def for_viewer(self, viewer: Side) -> "Event":
        if self.item is Item.LENS and self.actor is not viewer:
            return replace(self, detail=f"{self.actor.label}私下查看了下一发", shell=None)
        return self


@dataclass(frozen=True)
class Outcome:
    position: Position
    events: tuple[Event, ...]


def resolve(position: Position, action: Action, shell: Shell | None) -> Outcome:
    """Apply one legal action. Empty magazines are reloaded by Match."""
    side = position.actor
    opponent = side.other
    players = list(position.players)
    events = []
    next_side = side

    if isinstance(action, Shot):
        target = side if action is Shot.SELF else opponent
        damage = 0
        if shell is Shell.LIVE:
            damage = 2 if players[side].boosted else 1
            players[side] = replace(players[side], boosted=False)
            players[target] = players[target].hurt(damage)
        retained = action is Shot.SELF and shell is Shell.BLANK
        next_side = side if retained else opponent
        target_label = "自己" if target is side else ("你" if target is Side.PLAYER else "庄家")
        detail = f"{side.label}向{target_label}射击"
        if damage:
            detail += f"，造成 {damage} 点伤害"
        elif retained:
            detail += "，继续行动"
        else:
            detail += "，交出行动权"
        events.append(Event("shot", shell.value, detail, side, target, shell, damage))
        position = _consume(position, shell)
    else:
        players[side] = players[side].add_item(action, -1)
        detail = f"{side.label}使用了{ITEMS[action].name}"
        target = None
        if action is Item.LENS:
            position = replace(position, private_shell=shell)
            detail = f"{side.label}看到下一发为{shell.value}"
        elif action is Item.CIGARETTE:
            players[side] = players[side].heal()
            target = side
            detail = f"{side.label}恢复 1 点生命"
        elif action is Item.BEER:
            position = _consume(position, shell)
            detail = f"{side.label}弹出一发{shell.value}"
        elif action is Item.CUFFS:
            players[opponent] = replace(players[opponent], cuffed=True)
            target = opponent
            detail = f"{opponent.label}的下次行动将被跳过"
        elif action is Item.SAW:
            players[side] = replace(players[side], boosted=True)
            detail = f"{side.label}的下一发实弹将造成 2 点伤害"
        elif action is Item.INVERTER:
            shell = shell.flipped()
            position = replace(
                position, live=position.live + (1 if shell is Shell.LIVE else -1),
                blank=position.blank + (1 if shell is Shell.BLANK else -1),
                public_shell=shell, private_shell=None,
            )
            detail = f"下一发已逆转为{shell.value}"
        events.append(Event("item", ITEMS[action].name, detail, side, target, shell, item=action))

    if players[opponent].hp and players[side].hp and next_side is opponent and players[opponent].cuffed:
        players[opponent] = replace(players[opponent], cuffed=False)
        next_side = side
        events.append(Event("skip", "回合跳过", f"{opponent.label}被手铐限制，{side.label}继续行动", side, opponent))

    position = replace(position, players=tuple(players), actor=next_side)
    if position.winner is not None:
        winner = position.winner
        detail = "你赢得了这场对局" if winner is Side.PLAYER else "庄家赢得了这场对局"
        events.append(Event("finish", "对局结束", detail, winner))
    return Outcome(position, tuple(events))


def _consume(position: Position, shell: Shell) -> Position:
    return replace(
        position, live=position.live - (shell is Shell.LIVE),
        blank=position.blank - (shell is Shell.BLANK), public_shell=None, private_shell=None,
    )


@dataclass
class MatchTotals:
    shots: int = 0
    live_shots: int = 0
    items_used: int = 0
    dealt: int = 0
    received: int = 0


class Match:
    def __init__(self, mode: Mode, rng: Random | None = None):
        self.mode = mode
        self._rng = rng if rng is not None else Random()
        self._position = Position((Player(mode.hp, mode.hp), Player(mode.hp, mode.hp)), Side.PLAYER, 0, 0, 0)
        self.totals = MatchTotals()
        self._history = [self._reload()]

    def view(self, viewer: Side) -> Position:
        position = self._position
        if position.actor is not viewer and position.private_shell is not None:
            return replace(position, private_shell=None)
        return position

    def history(self, viewer: Side, limit: int | None = 20) -> tuple[Event, ...]:
        records = self._history
        if limit is not None:
            records = records[-limit:] if limit > 0 else ()
        return tuple(event.for_viewer(viewer) for event in records)

    def act(self, side: Side, action: Action) -> tuple[Event, ...]:
        if side is not self._position.actor:
            raise ValueError("尚未轮到该玩家")
        if not isinstance(action, (Item, Shot)):
            raise ValueError("未知操作")
        reason = self._position.invalid_reason(action)
        if reason:
            raise ValueError(reason)
        shell = self._magazine.peek() if action in CHAMBER_ACTIONS else None
        result = resolve(self._position, action, shell)
        if isinstance(action, Shot):
            hit = result.events[0]
            lost = self._position.players[hit.target].hp - result.position.players[hit.target].hp
            if hit.target is Side.PLAYER:
                self.totals.received += lost
            elif side is Side.PLAYER:
                self.totals.dealt += lost
        if isinstance(action, Shot) or action is Item.BEER:
            self._magazine.take()
        elif action is Item.INVERTER:
            self._magazine.flip()
        if side is Side.PLAYER:
            if isinstance(action, Shot):
                self.totals.shots += 1
                self.totals.live_shots += shell is Shell.LIVE
            else:
                self.totals.items_used += 1
        self._position = result.position
        events = result.events
        if not self._position.total and self._position.winner is None:
            events += (self._reload(),)
        self._history.extend(events)
        return events

    def _reload(self) -> Event:
        mode = self.mode
        self._magazine = Magazine.load(self._rng, mode.minimum_shells, mode.maximum_shells)
        live, blank = self._magazine.counts()
        players = []
        for player in self._position.players:
            for _ in range(min(mode.supply, SUPPLY_CAPACITY - sum(player.stock))):
                available = [item for item in Item if player.stock[item] < ITEM_CAPACITY]
                player = player.add_item(self._rng.choice(available), 1)
            players.append(player)
        number = self._position.round_number + 1
        self._position = replace(
            self._position, players=tuple(players), live=live, blank=blank,
            round_number=number, public_shell=None, private_shell=None,
        )
        return Event("reload", f"第 {number} 轮装填", f"实弹 {live} · 空包弹 {blank}，双方已补给")
