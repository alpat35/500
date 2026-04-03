from abc import ABC, abstractmethod
from typing import List, Optional
from engine import Observation, Card, Bid, Suit

class Player(ABC):
    @abstractmethod
    def make_bid(self, observation: Observation, legal_bids: List[Bid]) -> Optional[Bid]:
        """Returns a Bid or None (for Pass)."""
        pass

    @abstractmethod
    def discard_kitty(self, observation: Observation) -> List[Card]:
        """Returns 3 cards to discard from the hand (which includes the kitty)."""
        pass

    @abstractmethod
    def make_move(self, observation: Observation, legal_moves: List[Card]) -> Card:
        """Returns a Card to play from legal_moves."""
        pass

    @abstractmethod
    def nominate_joker_suit(self, observation: Observation) -> Suit:
        """Returns a Suit when leading the Joker in No Trumps."""
        pass
