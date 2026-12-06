"""Arena tests. Run: python test_arena.py (pytest also picks them up)."""
from agents import HeuristicAgent, RandomAgent
from arena import match


def results(seed):
    r = match(RandomAgent(1), RandomAgent(2), games=100, seed=seed)
    return r["wins"], r["draws"], r["seat0_wins"]


def test_match_is_reproducible_and_counts_every_game():
    wins, draws, seat0 = results(5)
    assert results(5) == (wins, draws, seat0)
    assert sum(wins) + draws == 100 and seat0 <= 100


def test_heuristic_beats_random():
    r = match(HeuristicAgent(1), RandomAgent(2), games=100, seed=3)
    assert r["wins"][0] >= 90, r


def test_illegal_action_is_rejected():
    class Cheater:
        def act(self, obs, legal):
            return (obs["hand"][0], 99)

    try:
        match(Cheater(), RandomAgent(0), games=2)
    except AssertionError as e:
        assert "illegal" in str(e)
    else:
        raise AssertionError("illegal action was accepted")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
