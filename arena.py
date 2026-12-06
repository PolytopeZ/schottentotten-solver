"""AI vs AI. Usage: python arena.py random random --games 1000 [--seed 0] [--expert]

Each deal is played twice with seats swapped, so neither agent gets luckier cards
or the first move more often.
"""
import argparse
import math
import time

from agents import AGENTS
from engine import legal_actions, new_game, observe, play


def match(a, b, games=1000, seed=0, expert=False):
    wins, draws, seat0_wins = [0, 0], 0, 0
    secs, moves = [0.0, 0.0], [0, 0]
    for g in range(games):
        flip = g % 2
        seats = [b, a] if flip else [a, b]
        s = new_game(seed + g // 2, expert)
        while not s.over:
            p = s.player
            who = p ^ flip  # 0 = agent a, 1 = agent b
            legal = legal_actions(s)
            t = time.perf_counter()
            action = seats[p].act(observe(s, p), legal)
            secs[who] += time.perf_counter() - t
            moves[who] += 1
            assert action in legal, f"agent {'ab'[who]} played illegal {action}"
            play(s, action)
        if s.winner is None:
            draws += 1
        else:
            wins[s.winner ^ flip] += 1
            seat0_wins += s.winner == 0
    return {
        "games": games, "wins": wins, "draws": draws, "seat0_wins": seat0_wins,
        "ms_per_move": [1000 * secs[i] / max(moves[i], 1) for i in (0, 1)],
    }


def score(r):
    """Score of agent a (draw = half a win) and its 95% half-width (normal approx)."""
    p = (r["wins"][0] + r["draws"] / 2) / r["games"]
    return p, 1.96 * math.sqrt(p * (1 - p) / r["games"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("a", choices=AGENTS)
    ap.add_argument("b", choices=AGENTS)
    ap.add_argument("--games", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--expert", action="store_true")
    args = ap.parse_args()
    if args.games < 2 or args.games % 2:
        ap.error("--games must be an even number >= 2")

    a, b = AGENTS[args.a](seed=2 * args.seed), AGENTS[args.b](seed=2 * args.seed + 1)
    t = time.perf_counter()
    r = match(a, b, args.games, args.seed, args.expert)
    p, half = score(r)
    n = r["games"]
    print(f"{args.a} vs {args.b}: {n} games ({n // 2} deals, seats swapped), "
          f"{'expert' if args.expert else 'base'} rules, {time.perf_counter() - t:.1f}s")
    for i, name in enumerate((args.a, args.b)):
        print(f"  {'AB'[i]} {name:<12} wins {r['wins'][i]:>6}   {r['ms_per_move'][i]:.3f} ms/move")
    print(f"  draws {r['draws']}, first player won {100 * r['seat0_wins'] / n:.1f}%")
    print(f"  A score {100 * p:.1f}% +- {100 * half:.1f}% (95%)")


if __name__ == "__main__":
    main()
