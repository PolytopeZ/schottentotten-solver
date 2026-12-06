"""Agents: any object with act(obs, legal) -> action.

obs is engine.observe(state, player); legal is engine.legal_actions(state).
"""
import random


class RandomAgent:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def act(self, obs, legal):
        return self.rng.choice(legal)


AGENTS = {"random": RandomAgent}  # name -> factory(seed)
