"""Base-game engine for a 1v1 card-line game (rules of Schotten Totten, R. Knizia).

Rules decisions (M0):
- 54 cards: 6 colours x values 1-9. Card id c: colour c // 9, value c % 9 + 1.
- 9 stones in a line. Each player holds at most 3 cards per stone, on their own side.
- Setup: 6 cards each, player 0 starts.
- Turn: play one card on an unclaimed stone with room on your side, claim, draw 1 card
  if the deck is not empty (so the hand stays at 6 until the deck runs out).
- Formations, strongest first: straight flush, three of a kind, flush, straight, sum.
  Same type: higher sum wins. Same type and sum: whoever completed theirs first wins.
  Straights do not wrap (8-9-1 is a plain sum).
- Claim: needs your 3 cards. Opponent complete: compare. Opponent incomplete: claim only
  if no completion from cards not on the table (both hands included) beats you; a tie
  goes to you, since you completed first.
- Win: 5 stones, or 3 adjacent stones.
- expert=True: claims happen at the start of your turn instead of after playing.
- Claims are automatic: in the base game a provable stone stays provable, so claiming at
  once never hurts. (Revisit for tactic cards, M7.)
- No legal play: pass (claims still happen). Two passes in a row end the game: most
  stones wins, equal is a draw. (Not covered by the fan guide; check the rulebook.)
"""
import random
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations

N_STONES = 9
N_CARDS = 54
HAND_SIZE = 6


def colour(c):
    return c // 9


def value(c):
    return c % 9 + 1


def card(col, val):
    return col * 9 + val - 1


@lru_cache(maxsize=None)
def _score(cards):
    vals = sorted(value(c) for c in cards)
    flush = len({colour(c) for c in cards}) == 1
    straight = all(b == a + 1 for a, b in zip(vals, vals[1:]))
    kind = len(set(vals)) == 1
    cat = 4 if flush and straight else 3 if kind else 2 if flush else 1 if straight else 0
    return cat * 100 + sum(vals)


def score(cards):
    """Formation strength of 3 cards: category * 100 + sum. Higher is better."""
    return _score(tuple(sorted(cards)))


# Every 3-card formation as (score, cards), strongest first.
FORMATIONS = sorted(((score(f), f) for f in combinations(range(N_CARDS), 3)), reverse=True)


@dataclass
class State:
    deck: list
    hands: list  # hands[player] -> cards
    sides: list  # sides[stone][player] -> cards
    done_at: list  # done_at[stone][player] -> move number of the 3rd card, or None
    owner: list  # owner[stone] -> 0, 1 or None
    player: int = 0
    moves: int = 0
    passes: int = 0
    over: bool = False
    winner: int | None = None
    expert: bool = False

    def copy(self):
        return State(
            self.deck[:], [h[:] for h in self.hands],
            [[a[:], b[:]] for a, b in self.sides], [d[:] for d in self.done_at],
            self.owner[:], self.player, self.moves, self.passes, self.over, self.winner,
            self.expert,
        )


def new_game(seed=None, expert=False):
    deck = list(range(N_CARDS))
    random.Random(seed).shuffle(deck)
    hands = [[deck.pop() for _ in range(HAND_SIZE)] for _ in range(2)]
    return State(
        deck, hands, [[[], []] for _ in range(N_STONES)],
        [[None, None] for _ in range(N_STONES)], [None] * N_STONES, expert=expert,
    )


def legal_actions(s):
    """Actions are (card, stone) tuples, or None for a forced pass."""
    if s.over:
        return []
    p = s.player
    open_ = [i for i in range(N_STONES) if s.owner[i] is None and len(s.sides[i][p]) < 3]
    return [(c, i) for c in s.hands[p] for i in open_] or [None]


def can_claim(s, i, p):
    if s.owner[i] is not None:
        return False
    mine, theirs = s.sides[i][p], s.sides[i][1 - p]
    if len(mine) < 3:
        return False
    target = score(mine)
    if len(theirs) == 3:
        t = score(theirs)
        return target > t or (target == t and s.done_at[i][p] < s.done_at[i][1 - p])
    on_table = {c for stone in s.sides for side in stone for c in side}
    if not theirs:  # strongest first: blocked by the first formation still fully unseen
        for sc, f in FORMATIONS:
            if sc <= target:
                return True
            if not any(c in on_table for c in f):
                return False
        return True
    unseen = [c for c in range(N_CARDS) if c not in on_table]
    return not any(  # 1 or 2 cards missing: at most C(48,2) combos
        score(theirs + list(extra)) > target
        for extra in combinations(unseen, 3 - len(theirs))
    )


def won(owner, p):
    mine = [o == p for o in owner]
    return sum(mine) >= 5 or any(all(mine[i:i + 3]) for i in range(N_STONES - 2))


def _claim_all(s, p):
    for i in range(N_STONES):
        if can_claim(s, i, p):
            s.owner[i] = p
    if won(s.owner, p):
        s.over, s.winner = True, p


def play(s, action):
    """Apply one turn to s in place. Use s.copy() first to keep the old state."""
    assert not s.over, "game is over"
    p = s.player
    if action is None:
        assert legal_actions(s) == [None], "pass only when no card can be played"
        s.passes += 1
    else:
        c, i = action
        assert c in s.hands[p] and s.owner[i] is None and len(s.sides[i][p]) < 3, action
        s.hands[p].remove(c)
        s.sides[i][p].append(c)
        s.moves += 1
        s.passes = 0
        if len(s.sides[i][p]) == 3:
            s.done_at[i][p] = s.moves
    if not s.expert:
        _claim_all(s, p)
        if s.over:
            return s
    if action is not None and s.deck:
        s.hands[p].append(s.deck.pop())
    if s.passes >= 2:
        n0, n1 = s.owner.count(0), s.owner.count(1)
        s.over, s.winner = True, (0 if n0 > n1 else 1 if n1 > n0 else None)
        return s
    s.player = 1 - p
    if s.expert:
        _claim_all(s, s.player)
    return s


def observe(s, p):
    """What player p can see: no opponent hand, no deck order."""
    return {
        "player": p, "to_move": s.player, "hand": s.hands[p][:],
        "sides": [[a[:], b[:]] for a, b in s.sides], "done_at": [d[:] for d in s.done_at],
        "owner": s.owner[:], "deck_size": len(s.deck), "opp_hand_size": len(s.hands[1 - p]),
        "over": s.over, "winner": s.winner, "expert": s.expert,
    }
