"""Engine tests. Run: python test_engine.py (pytest also picks them up)."""
import random
import sys
from itertools import combinations

from engine import (
    FORMATIONS, N_CARDS, can_claim, card, legal_actions, new_game, observe, play, score, won,
)


def test_formation_order():
    ranked = [  # each beats the next
        [card(0, 1), card(0, 2), card(0, 3)],  # straight flush (lowest)
        [card(0, 9), card(1, 9), card(2, 9)],  # three of a kind (highest)
        [card(0, 1), card(1, 1), card(2, 1)],  # three of a kind (lowest)
        [card(0, 9), card(0, 8), card(0, 6)],  # flush (highest)
        [card(0, 1), card(0, 2), card(0, 4)],  # flush (lowest)
        [card(0, 7), card(1, 8), card(2, 9)],  # straight (highest)
        [card(0, 1), card(1, 2), card(2, 3)],  # straight (lowest)
        [card(0, 9), card(1, 9), card(2, 8)],  # sum 26
    ]
    scores = [score(f) for f in ranked]
    assert scores == sorted(scores, reverse=True) and len(set(scores)) == len(scores), scores


def test_same_type_higher_sum_and_no_wrap():
    assert score([card(1, 9), card(1, 7), card(1, 5)]) > score([card(1, 6), card(1, 4), card(1, 2)])
    assert score([card(0, 8), card(1, 9), card(2, 1)]) == 18  # 8-9-1 is not a straight


def board(sides):
    """State with only the given cards on the table: {(stone, player): [cards]}."""
    s = new_game(0)
    for move, ((i, p), cards) in enumerate(sides.items(), 1):
        s.sides[i][p] = cards
        if len(cards) == 3:
            s.done_at[i][p] = move
    return s


def test_complete_tie_goes_to_first_finisher():
    s = board({(0, 0): [card(0, 4), card(1, 5), card(2, 6)],
               (0, 1): [card(3, 4), card(4, 5), card(5, 6)]})
    assert can_claim(s, 0, 0) and not can_claim(s, 0, 1)


def test_complete_weaker_cannot_claim():
    s = board({(0, 0): [card(0, 1), card(1, 2), card(2, 4)],
               (0, 1): [card(3, 4), card(4, 5), card(5, 6)]})
    assert not can_claim(s, 0, 0) and can_claim(s, 0, 1)


def test_early_claim_needs_proof():
    eights = [card(0, 8), card(1, 8), card(2, 8)]
    s = board({(0, 0): eights, (0, 1): [card(3, 5), card(3, 6)]})
    assert not can_claim(s, 0, 0)  # colour-3 4 or 7 still unseen: straight flush
    s = board({(0, 0): eights, (0, 1): [card(3, 5), card(3, 6)],
               (1, 0): [card(3, 4)], (2, 1): [card(3, 7)]})
    assert can_claim(s, 0, 0)  # both on the table: best left is a flush


def test_early_claim_against_empty_side():
    assert can_claim(board({(0, 0): [card(0, 7), card(0, 8), card(0, 9)]}), 0, 0)  # tie at best
    assert not can_claim(board({(0, 0): [card(0, 9), card(1, 9), card(2, 9)]}), 0, 0)


def brute_force_can_claim(s, i, p):
    """The claim rule written naively, to check the faster engine version."""
    mine, theirs = s.sides[i][p], s.sides[i][1 - p]
    if s.owner[i] is not None or len(mine) < 3:
        return False
    if len(theirs) == 3:
        return score(mine) > score(theirs) or (
            score(mine) == score(theirs) and s.done_at[i][p] < s.done_at[i][1 - p])
    on_table = {c for st in s.sides for side in st for c in side}
    unseen = [c for c in range(N_CARDS) if c not in on_table]
    return all(score(theirs + list(x)) <= score(mine)
               for x in combinations(unseen, 3 - len(theirs)))


def test_can_claim_matches_brute_force():
    rng, checked = random.Random(7), 0
    for g in range(60):
        s = new_game(g)
        while not s.over:
            for i in range(9):
                for p in (0, 1):
                    if len(s.sides[i][p]) == 3 and s.owner[i] is None:
                        assert can_claim(s, i, p) == brute_force_can_claim(s, i, p), (g, i, p)
                        checked += 1
            play(s, rng.choice(legal_actions(s)))
    assert checked > 100, checked


def test_claim_against_empty_side_matches_brute_force():
    rng, outcomes = random.Random(11), set()
    for _ in range(300):
        mine = list(rng.choice(FORMATIONS[:300])[1])  # strong: straight flushes, high kinds
        rest = [c for c in range(N_CARDS) if c not in mine]
        s = board({(0, 0): mine})
        for c in rng.sample(rest, rng.randrange(48)):  # random other cards on the table
            s.sides[rng.randrange(1, 9)][rng.randrange(2)].append(c)
        got = can_claim(s, 0, 0)
        assert got == brute_force_can_claim(s, 0, 0), (mine, s.sides)
        outcomes.add(got)
    assert outcomes == {True, False}


def test_incomplete_own_side_cannot_claim():
    assert not can_claim(board({(0, 0): [card(0, 9), card(1, 9)]}), 0, 0)


def test_win_conditions():
    _ = None
    assert won([0, 0, 0, _, _, _, _, _, _], 0)
    assert won([_, _, _, _, _, _, 0, 0, 0], 0)
    assert not won([0, 0, _, 0, 0, _, 1, 1, 1], 0)
    assert won([0, _, 0, _, 0, _, 0, _, 0], 0)
    assert not won([0, _, 0, _, 0, _, 0, _, _], 0)


def test_observe_hides_hidden_cards():
    s = new_game(3)
    obs = observe(s, 1)
    assert obs["hand"] == s.hands[1] and obs["opp_hand_size"] == len(s.hands[0])
    assert "deck" not in obs and "hands" not in obs


def check_invariants(s):
    cards = s.deck + s.hands[0] + s.hands[1] + [c for st in s.sides for side in st for c in side]
    assert sorted(cards) == list(range(N_CARDS)), "cards lost or duplicated"
    assert all(len(side) <= 3 for st in s.sides for side in st)
    assert all(len(h) <= 6 for h in s.hands)


def random_games(n, seed=0):
    rng = random.Random(seed)
    results = {0: 0, 1: 0, None: 0}
    for g in range(n):
        s = new_game(seed=g, expert=g % 2 == 1)
        for _ in range(200):
            if s.over:
                break
            play(s, rng.choice(legal_actions(s)))
            check_invariants(s)
        assert s.over, "game did not end"
        assert s.winner is None or won(s.owner, s.winner) or s.passes >= 2
        results[s.winner] += 1
    return results


def test_random_games():
    random_games(300)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    if len(sys.argv) > 1:
        print(random_games(int(sys.argv[1])))
