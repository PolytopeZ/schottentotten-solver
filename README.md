# schottentotten-solver

Unofficial AI and game engine implementing the rules of Schotten Totten (Reiner Knizia).
Not affiliated with or endorsed by the author or publisher. No original rulebook text or artwork is included.

## Setup

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python test_engine.py          # unit tests + 300 random games
.venv\Scripts\python test_engine.py 100000   # plus N random games with invariant checks
.venv\Scripts\python test_arena.py
.venv\Scripts\python arena.py heuristic random --games 1000 [--seed 0] [--expert]
```

Agents live in [agents.py](agents.py): any object with `act(obs, legal) -> action`.
Available: `random`, `heuristic` (greedy one move ahead, about 1 ms per move).

Rules decisions are listed at the top of [engine.py](engine.py).

## License

AGPL-3.0-or-later. See [LICENSE](LICENSE).
