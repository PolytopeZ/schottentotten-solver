"""Agents: any object with act(obs, legal) -> action.

obs is engine.observe(state, player); legal is engine.legal_actions(state).
"""
import random

from engine import FORMATIONS, N_CARDS, State, can_claim, score, won


class RandomAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def act(self, obs, legal):
        return self.rng.choice(legal)


# Formations containing a card, or a pair of cards (sorted tuple), strongest first.
CONTAINING = {}
for _sc, _f in FORMATIONS:
    for _key in ((_f[0],), (_f[1],), (_f[2],), _f[:2], _f[::2], _f[1:]):
        CONTAINING.setdefault(_key, []).append((_sc, _f))

OPEN_VALUE = 150  # worth of an empty stone, so a weak card does not open one for free
CLAIM_BONUS = 1000


def estimate(side, floor, available, hand, p):
    """Best formation reachable from side, times p for each card not already in hand.

    available: cards not on the table. Only formations scoring above floor count
    (floor is the opponent's complete formation there, else -1).
    """
    if not side:
        return OPEN_VALUE
    if len(side) == 3:
        sc = score(side)
        return sc if sc > floor else 0
    best = 0.0
    for sc, f in CONTAINING[tuple(sorted(side))]:
        if sc <= best or sc <= floor:  # sorted: nothing below can do better
            break
        extra = [c for c in f if c not in side]
        if all(c in available for c in extra):
            best = max(best, sc * p ** sum(c not in hand for c in extra))
    return best


def claims_after(obs, c, i):
    """Would playing card c on stone i let us claim it right away?"""
    me = obs["player"]
    sides = [[a[:], b[:]] for a, b in obs["sides"]]
    sides[i][me].append(c)
    done_at = [d[:] for d in obs["done_at"]]
    done_at[i][me] = 10**9  # completed now, after anything already on the table
    return can_claim(State([], [[], []], sides, done_at, obs["owner"][:]), i, me)


class HeuristicAgent:
    """Greedy one move ahead: win or claim if possible, otherwise play the card that most
    improves a stone's expected formation.

    ponytail: ignores opponent threats and claims unlocked on other stones; ISMCTS (M5)
    is the real search.
    """

    def __init__(self, seed=None):
        self.rng = random.Random(seed)  # breaks ties

    def act(self, obs, legal):
        if legal == [None]:
            return None
        me, sides = obs["player"], obs["sides"]
        hand = set(obs["hand"])
        available = set(range(N_CARDS)) - {c for st in sides for side in st for c in side}
        # chance to get one given unseen card: our share of the remaining draws
        p = min(1.0, obs["deck_size"] / 2 / max(len(available) - len(hand), 1))
        floors = [score(st[1 - me]) if len(st[1 - me]) == 3 else -1 for st in sides]
        memo = {}

        def est(side, floor):  # hand may still hold a card of side: it is never an extra
            key = (tuple(side), floor)
            if key not in memo:
                memo[key] = estimate(side, floor, available, hand, p)
            return memo[key]

        best, choices = None, []
        for c, i in legal:
            after = sides[i][me] + [c]
            val = est(after, floors[i]) - est(sides[i][me], floors[i])
            if len(after) == 3 and claims_after(obs, c, i):
                owner = obs["owner"][:]
                owner[i] = me
                if won(owner, me):
                    return (c, i)
                val += CLAIM_BONUS
            if best is None or val > best:
                best, choices = val, [(c, i)]
            elif val == best:
                choices.append((c, i))
        return self.rng.choice(choices)


AGENTS = {"random": RandomAgent, "heuristic": HeuristicAgent}  # name -> factory(seed)
