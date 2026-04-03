import random
from typing import List, Optional
from players.base import Player
from engine import Observation, Card, Bid, Suit

class RandomBot(Player):
    def make_bid(self, observation: Observation, legal_bids: List[Bid]) -> Optional[Bid]:
        # 80% chance to pass if no bid made yet, higher if bid made
        if not legal_bids: return None
        if random.random() < 0.8:
            return None
        return random.choice(legal_bids)

    def discard_kitty(self, observation: Observation) -> List[Card]:
        return random.sample(observation.hand, 3)

    def make_move(self, observation: Observation, legal_moves: List[Card]) -> Card:
        return random.choice(legal_moves)

    def nominate_joker_suit(self, observation: Observation) -> Suit:
        return random.choice([Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS])
