"""Dealer policies. All inputs are public state plus the dealer's own peek."""

from enum import Enum
from random import Random

from .ammunition import Shell
from .game import Action, CHAMBER_ACTIONS, Position, Shot, resolve
from .items import Item
from .player import Player, Side


class Difficulty(Enum):
    EASY = "简单"
    NORMAL = "普通"
    HARD = "困难"


ITEM_VALUE = (0.24, 0.39, 0.24, 0.42, 0.34, 0.34)


class DealerAI:
    def __init__(self, difficulty: Difficulty, rng: Random | None = None):
        self.difficulty = difficulty
        self.rng = rng if rng is not None else Random()

    def choose(self, position: Position) -> Action:
        legal = position.legal_actions()
        if position.actor is not Side.DEALER or not legal:
            raise ValueError("庄家当前无法行动")
        if self.difficulty is Difficulty.EASY:
            supplies = [action for action in legal if isinstance(action, Item)]
            if supplies and self.rng.random() < 0.24:
                return self.rng.choice(supplies)
            return Shot.OPPONENT if self.rng.random() < 0.65 else Shot.SELF
        if self.difficulty is Difficulty.NORMAL:
            return self._normal(position, legal)
        return max(legal, key=lambda action: _branch_value(position, action, 3))

    def _normal(self, position: Position, legal: tuple[Action, ...]) -> Action:
        dealer, opponent = position.players[Side.DEALER], position.players[Side.PLAYER]
        live = position.live_probability
        if Item.CIGARETTE in legal:
            return Item.CIGARETTE
        if Item.LENS in legal and 0.22 < live < 0.78:
            return Item.LENS
        if Item.INVERTER in legal and live == 0:
            if opponent.hp <= (2 if dealer.boosted else 1) or position.total == 1:
                return Item.INVERTER
        if Item.SAW in legal and live >= 0.6 and opponent.hp >= 2:
            return Item.SAW
        if Item.CUFFS in legal and position.total >= 2 and live >= 0.5:
            if opponent.hp > (2 if dealer.boosted else 1) or live < 1:
                return Item.CUFFS
        if Item.BEER in legal and dealer.hp == 1 and 0.28 <= live <= 0.5 and not opponent.cuffed:
            return Item.BEER
        return Shot.SELF if live < (0.30 if dealer.hp == 1 else 0.45) else Shot.OPPONENT


def _branch_value(position: Position, action: Action, depth: int) -> float:
    if action not in CHAMBER_ACTIONS:
        return _search(resolve(position, action, None).position, depth - 1)
    probability = position.live_probability
    value = 0.0
    if probability:
        value += probability * _search(resolve(position, action, Shell.LIVE).position, depth - 1)
    if probability < 1:
        value += (1 - probability) * _search(resolve(position, action, Shell.BLANK).position, depth - 1)
    return value


def _search(position: Position, depth: int) -> float:
    winner = position.winner
    if winner is not None:
        return (100 + depth) * (1 if winner is Side.DEALER else -1)
    if depth == 0 or not position.total:
        return _evaluate(position)
    values = (_branch_value(position, action, depth) for action in position.legal_actions())
    return max(values) if position.actor is Side.DEALER else min(values)


def _evaluate(position: Position) -> float:
    def material(player: Player) -> float:
        health = player.hp * 3.2 - (1.7 if player.hp == 1 else 0)
        supplies = sum(count * value for count, value in zip(player.stock, ITEM_VALUE))
        return health + supplies + 0.53 * player.boosted - 0.56 * player.cuffed

    advantage = material(position.players[Side.DEALER]) - material(position.players[Side.PLAYER])
    tempo = 0.34
    if position.total:
        live = position.live_probability
        tempo += live * (0.38 + 0.28 * position.players[position.actor].boosted)
        if position.known_shell is not None and position.live and position.blank:
            tempo += 0.31
    return advantage + (tempo if position.actor is Side.DEALER else -tempo)
