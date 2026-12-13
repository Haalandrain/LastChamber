from dataclasses import replace
from random import Random
import unittest

from last_chamber.ammunition import Magazine, Shell
from last_chamber.dealer_ai import DealerAI, Difficulty
from last_chamber.game import MODES, Match, Position, Shot
from last_chamber.items import ITEM_CAPACITY, SUPPLY_CAPACITY, Item
from last_chamber.player import Player, Side


P, D = Side.PLAYER, Side.DEALER
L, B = Shell.LIVE, Shell.BLANK


def scenario(*order, actor=P, human=None, dealer=None):
    human = human or Player(4, 4, (2,) * len(Item))
    dealer = dealer or Player(4, 4, (2,) * len(Item))
    match = Match(MODES["standard"], Random(117))
    match._magazine = Magazine(order)
    match._position = Position((human, dealer), actor, order.count(L), order.count(B), 1)
    return match


class MagazineTests(unittest.TestCase):
    def test_modes_have_varied_counts_and_shuffle_order(self):
        for name, mode in MODES.items():
            with self.subTest(mode=name):
                orders = set()
                sizes = set()
                rng = Random(606)
                for _ in range(100):
                    magazine = Magazine.load(rng, mode.minimum_shells, mode.maximum_shells)
                    live, blank = magazine.counts()
                    self.assertGreater(live, 0)
                    self.assertGreater(blank, 0)
                    order = tuple(magazine.take() for _ in range(live + blank))
                    self.assertEqual((order.count(L), order.count(B)), (live, blank))
                    self.assertEqual(magazine.counts(), (0, 0))
                    orders.add(order)
                    sizes.add(live + blank)
                self.assertEqual(sizes, set(range(mode.minimum_shells, mode.maximum_shells + 1)))
                self.assertGreater(len(orders), len(sizes))

    def test_mixed_homogeneous_and_empty_probabilities(self):
        view = scenario(L, B, B).view(P)
        self.assertAlmostEqual(view.live_probability, 1 / 3)
        self.assertEqual(scenario(B, B).view(P).live_probability, 0)
        self.assertEqual(scenario(L, L).view(P).live_probability, 1)
        self.assertIsNone(replace(view, live=0, blank=0).live_probability)


class ShotTests(unittest.TestCase):
    def test_live_opponent_consumes_one_and_hands_off(self):
        match = scenario(L, L, B)
        match.act(P, Shot.OPPONENT)
        view = match.view(P)
        self.assertEqual((view.live, view.blank, view.actor), (1, 1, D))
        self.assertEqual((view.players[P].hp, view.players[D].hp), (4, 3))
        self.assertEqual((match.totals.shots, match.totals.live_shots), (1, 1))

    def test_blank_opponent_hands_off_without_damage(self):
        match = scenario(B, L)
        match.act(P, Shot.OPPONENT)
        view = match.view(P)
        self.assertEqual((view.actor, view.players[D].hp, view.blank, view.live), (D, 4, 0, 1))

    def test_live_self_damages_actor_and_hands_off(self):
        match = scenario(L, B, actor=D)
        match.act(D, Shot.SELF)
        view = match.view(P)
        self.assertEqual((view.actor, view.players[P].hp, view.players[D].hp), (P, 4, 3))
        self.assertEqual((match.totals.shots, match.totals.live_shots), (0, 0))

    def test_blank_self_keeps_action(self):
        match = scenario(B, L)
        match.act(P, Shot.SELF)
        view = match.view(P)
        self.assertEqual((view.actor, view.players[P].hp, view.blank), (P, 4, 0))

    def test_last_blank_self_reloads_without_passing(self):
        match = scenario(B, human=Player(2, 4), dealer=Player(3, 4))
        events = match.act(P, Shot.SELF)
        view = match.view(P)
        self.assertEqual([event.kind for event in events], ["shot", "reload"])
        self.assertEqual((view.round_number, view.actor, view.players[P].hp), (2, P, 2))
        self.assertEqual((sum(view.players[P].stock), sum(view.players[D].stock)), (3, 3))
        self.assertGreater(view.live * view.blank, 0)

    def test_terminal_damage_takes_precedence_over_reload(self):
        match = scenario(L, dealer=Player(1, 4))
        events = match.act(P, Shot.OPPONENT)
        view = match.view(P)
        self.assertEqual((view.players[D].hp, view.total, view.round_number, view.winner), (0, 0, 1, P))
        self.assertEqual([event.kind for event in events], ["shot", "finish"])
        with self.assertRaises(ValueError):
            match.act(view.actor, Shot.SELF)

    def test_terminal_self_shot_gives_opponent_the_win(self):
        match = scenario(L, B, human=Player(1, 4))
        match.act(P, Shot.SELF)
        self.assertEqual(match.view(P).winner, D)

    def test_out_of_turn_and_invalid_action_do_not_change_state(self):
        match = scenario(B, L)
        before = match.view(P), match.history(P), match._magazine.counts()
        with self.assertRaises(ValueError):
            match.act(D, Shot.OPPONENT)
        with self.assertRaises(ValueError):
            match.act(P, "shoot")
        self.assertEqual(before, (match.view(P), match.history(P), match._magazine.counts()))

    def test_new_match_resets_state_and_tallies(self):
        old = scenario(L, dealer=Player(1, 4))
        old.act(P, Shot.OPPONENT)
        new = Match(MODES["endurance"], Random(187))
        view = new.view(P)
        self.assertEqual((view.round_number, view.actor, view.winner), (1, P, None))
        self.assertEqual(tuple(player.hp for player in view.players), (6, 6))
        self.assertEqual((new.totals.shots, new.totals.live_shots, new.totals.items_used), (0, 0, 0))
        self.assertEqual(tuple(sum(player.stock) for player in view.players), (4, 4))
        self.assertEqual(len(new.history(P)), 1)


class ItemTests(unittest.TestCase):
    def test_lens_result_is_private_and_expires_after_shot(self):
        match = scenario(B, L, B, actor=D)
        match.act(D, Item.LENS)
        self.assertEqual(match.view(D).known_shell, B)
        self.assertEqual(match.view(D).live_probability, 0)
        self.assertIsNone(match.view(P).known_shell)
        self.assertAlmostEqual(match.view(P).live_probability, 1 / 3)
        self.assertIsNone(match.history(P)[-1].shell)
        self.assertEqual(match.history(D)[-1].shell, B)
        self.assertEqual(match.view(D).players[D].stock[Item.LENS], 1)
        with self.assertRaises(ValueError):
            match.act(D, Item.LENS)
        match.act(D, Shot.SELF)
        self.assertIsNone(match.view(D).known_shell)

    def test_cigarette_heals_and_cannot_be_used_at_full_health(self):
        match = scenario(B, L, human=Player(3, 4, (0, 2, 0, 0, 0, 0)))
        match.act(P, Item.CIGARETTE)
        view = match.view(P)
        self.assertEqual((view.players[P].hp, view.players[P].stock[Item.CIGARETTE], view.actor), (4, 1, P))
        with self.assertRaises(ValueError):
            match.act(P, Item.CIGARETTE)
        self.assertEqual(match.view(P), view)

    def test_beer_ejects_without_damage_and_clears_known_shell(self):
        match = scenario(L, B, L)
        match.act(P, Item.LENS)
        events = match.act(P, Item.BEER)
        view = match.view(P)
        self.assertEqual(events[0].shell, L)
        self.assertEqual((view.live, view.blank, view.actor, view.private_shell), (1, 1, P, None))
        self.assertEqual((view.players[P].hp, view.players[P].stock[Item.BEER]), (4, 1))

    def test_beer_on_last_shell_keeps_turn_across_reload(self):
        match = scenario(L)
        events = match.act(P, Item.BEER)
        view = match.view(P)
        self.assertEqual((view.actor, view.round_number, view.winner), (P, 2, None))
        self.assertEqual([event.kind for event in events], ["item", "reload"])
        self.assertEqual(match.totals.items_used, 1)
        self.assertEqual(match.totals.shots, 0)

    def test_cuffs_skip_next_handoff_and_cannot_stack(self):
        match = scenario(B, L, B, L)
        match.act(P, Item.CUFFS)
        self.assertTrue(match.view(P).players[D].cuffed)
        with self.assertRaises(ValueError):
            match.act(P, Item.CUFFS)
        match.act(P, Shot.SELF)
        self.assertTrue(match.view(P).players[D].cuffed)
        events = match.act(P, Shot.OPPONENT)
        view = match.view(P)
        self.assertEqual((view.actor, view.players[D].cuffed, view.players[P].stock[Item.CUFFS]), (P, False, 1))
        self.assertEqual([event.kind for event in events], ["shot", "skip"])
        match.act(P, Shot.OPPONENT)
        self.assertEqual(match.view(P).actor, D)

    def test_cuffs_resolve_before_reload_when_last_shot_hands_off(self):
        match = scenario(B)
        match.act(P, Item.CUFFS)
        events = match.act(P, Shot.OPPONENT)
        self.assertEqual([event.kind for event in events], ["shot", "skip", "reload"])
        self.assertEqual(match.view(P).actor, P)

    def test_saw_survives_blank_and_ejection_until_owners_live_shot(self):
        match = scenario(B, L, L, B)
        match.act(P, Item.SAW)
        with self.assertRaises(ValueError):
            match.act(P, Item.SAW)
        match.act(P, Shot.SELF)
        match.act(P, Item.BEER)
        self.assertTrue(match.view(P).players[P].boosted)
        events = match.act(P, Shot.OPPONENT)
        view = match.view(P)
        self.assertEqual((view.players[D].hp, view.players[P].boosted, events[0].damage), (2, False, 2))
        self.assertEqual(view.players[P].stock[Item.SAW], 1)

    def test_saw_can_double_self_damage_and_clamps_hp(self):
        match = scenario(L, B, human=Player(1, 4, (0, 0, 0, 0, 1, 0)))
        match.act(P, Item.SAW)
        match.act(P, Shot.SELF)
        self.assertEqual(match.view(P).players[P].hp, 0)
        self.assertEqual(match.view(P).winner, D)

    def test_inverter_updates_counts_both_ways_and_reveals_type(self):
        match = scenario(B, L, B)
        match.act(P, Item.LENS)
        match.act(P, Item.INVERTER)
        view = match.view(D)
        self.assertEqual((view.live, view.blank, view.known_shell, view.private_shell), (2, 1, L, None))
        self.assertEqual(view.live_probability, 1)
        match.act(P, Item.INVERTER)
        view = match.view(D)
        self.assertEqual((view.live, view.blank, view.known_shell), (1, 2, B))
        self.assertEqual(view.live_probability, 0)
        self.assertEqual(view.players[P].stock[Item.INVERTER], 0)
        match.act(P, Shot.SELF)
        self.assertEqual((match.view(P).live, match.view(P).blank, match.view(P).known_shell), (1, 1, None))

    def test_empty_slot_action_does_not_change_inventory_or_history(self):
        match = scenario(B, L, human=Player(4, 4))
        before = match.view(P), match.history(P)
        with self.assertRaises(ValueError):
            match.act(P, Item.BEER)
        self.assertEqual(before, (match.view(P), match.history(P)))


class DealerTests(unittest.TestCase):
    def test_easy_makes_varied_but_legal_choices(self):
        match = scenario(B, L, actor=D)
        view = match.view(D)
        ai = DealerAI(Difficulty.EASY, Random(15))
        actions = {ai.choose(view) for _ in range(80)}
        self.assertLessEqual(actions, set(view.legal_actions()))
        self.assertTrue({Shot.SELF, Shot.OPPONENT} <= actions)

    def test_normal_distinguishes_known_blank_and_live(self):
        ai = DealerAI(Difficulty.NORMAL)
        empty_hands = Player(4, 4)
        for shell, action in ((B, Shot.SELF), (L, Shot.OPPONENT)):
            view = scenario(shell, actor=D, dealer=empty_hands).view(D)
            self.assertEqual(ai.choose(view), action)

    def test_hard_selects_lethal_shot_over_using_items(self):
        match = scenario(L, L, actor=D, human=Player(1, 4))
        view = match.view(D)
        self.assertEqual(DealerAI(Difficulty.HARD).choose(view), Shot.OPPONENT)
        self.assertEqual(match.view(D), view)

    def test_hard_turns_blank_into_a_lethal_shot(self):
        match = scenario(B, actor=D, human=Player(1, 4), dealer=Player(4, 4, (0, 0, 0, 0, 0, 1)))
        ai = DealerAI(Difficulty.HARD)
        self.assertEqual(ai.choose(match.view(D)), Item.INVERTER)
        match.act(D, Item.INVERTER)
        self.assertEqual(ai.choose(match.view(D)), Shot.OPPONENT)

    def test_all_modes_and_levels_finish_seeded_matches(self):
        summary = {}
        for mode_name, mode in MODES.items():
            for difficulty in Difficulty:
                key = f"{mode_name}/{difficulty.name}"
                wins = moves = longest = 0
                for seed in range(12):
                    match = Match(mode, Random(seed))
                    dealer = DealerAI(difficulty, Random(seed + 500))
                    human = Random(seed + 100)
                    winner = None
                    for turn in range(1, 257):
                        actor = match.view(P).actor
                        before = match.view(actor)
                        legal = before.legal_actions()
                        action = (human.choice(legal) if human.random() < .35 else Shot.OPPONENT) if actor is P else dealer.choose(before)
                        self.assertIn(action, legal)
                        match.act(actor, action)
                        view = match.view(P)
                        self.assertEqual((view.live, view.blank), match._magazine.counts())
                        self.assertGreaterEqual(min(view.live, view.blank), 0)
                        for player in view.players:
                            self.assertLessEqual(0, player.hp)
                            self.assertLessEqual(player.hp, player.maximum)
                            self.assertLessEqual(sum(player.stock), SUPPLY_CAPACITY)
                            self.assertTrue(all(0 <= count <= ITEM_CAPACITY for count in player.stock))
                        winner = view.winner
                        if winner is not None:
                            break
                        self.assertGreater(view.total, 0)
                    self.assertIsNotNone(winner, (key, seed))
                    wins += winner is P
                    moves += turn
                    longest = max(longest, turn)
                summary[key] = (wins, moves, longest)
        print(f"\nSimulation (player wins, total actions, longest match): {summary}")
