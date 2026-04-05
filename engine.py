import random
from enum import Enum, IntEnum
from typing import List, Optional, Tuple, Dict

class Suit(Enum):
    SPADES = "Spades"
    CLUBS = "Clubs"
    DIAMONDS = "Diamonds"
    HEARTS = "Hearts"
    NONE = "None"  # For No Trumps / Joker

    def color(self):
        if self in [Suit.SPADES, Suit.CLUBS]:
            return "Black"
        if self in [Suit.DIAMONDS, Suit.HEARTS]:
            return "Red"
        return "None"

    def other_of_color(self):
        if self == Suit.SPADES: return Suit.CLUBS
        if self == Suit.CLUBS: return Suit.SPADES
        if self == Suit.DIAMONDS: return Suit.HEARTS
        if self == Suit.HEARTS: return Suit.DIAMONDS
        return Suit.NONE

class Rank(IntEnum):
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14
    JOKER = 15

class Card:
    def __init__(self, suit: Suit, rank: Rank):
        self.suit = suit
        self.rank = rank

    def __repr__(self):
        if self.rank == Rank.JOKER:
            return "Joker"
        return f"{self.rank.name.capitalize()} of {self.suit.value}"

    def __eq__(self, other):
        if not isinstance(other, Card): return False
        return self.suit == other.suit and self.rank == other.rank

    def __hash__(self):
        return hash((self.suit, self.rank))

    def is_trump(self, trump_suit: Suit) -> bool:
        if self.rank == Rank.JOKER:
            return True
        if trump_suit == Suit.NONE:
            return False # Joker handled above
        if self.suit == trump_suit:
            return True
        if self.rank == Rank.JACK and self.suit == trump_suit.other_of_color():
            return True
        return False

    def get_effective_suit(self, trump_suit: Suit) -> Suit:
        if self.rank == Rank.JOKER:
            return trump_suit if trump_suit != Suit.NONE else Suit.NONE
        if trump_suit != Suit.NONE:
            if self.rank == Rank.JACK and self.suit == trump_suit.other_of_color():
                return trump_suit
        return self.suit

class BidType(Enum):
    SUIT = "Suit"
    NO_TRUMPS = "No Trumps"
    CLOSED_MISERE = "Closed Misere"
    OPEN_MISERE = "Open Misere"

class Bid:
    def __init__(self, tricks: int, bid_type: BidType, suit: Suit = Suit.NONE):
        self.tricks = tricks
        self.bid_type = bid_type
        self.suit = suit

    @property
    def points(self) -> int:
        if self.bid_type == BidType.CLOSED_MISERE:
            return 250
        if self.bid_type == BidType.OPEN_MISERE:
            return 500
        
        # Standard bidding values
        base_values = {
            Suit.SPADES: 40,
            Suit.CLUBS: 60,
            Suit.DIAMONDS: 80,
            Suit.HEARTS: 100,
            Suit.NONE: 120  # No Trumps
        }
        return base_values[self.suit] + (self.tricks - 6) * 100

    def __gt__(self, other):
        if other is None: return True
        
        # Special case: 8 Spades overbids Closed Misere despite lower points
        if self.tricks == 8 and self.suit == Suit.SPADES and other.bid_type == BidType.CLOSED_MISERE:
            return True
        
        # Standard point comparison
        if self.points > other.points:
            return True
        if self.points < other.points:
            return False
        
        # If points are equal, No Trumps > Hearts > Diamonds > Clubs > Spades
        # This only happens within the same trick level
        order = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]
        return order.index(self.suit) > order.index(other.suit)

    def __repr__(self):
        if self.bid_type == BidType.CLOSED_MISERE: return "Closed Misere"
        if self.bid_type == BidType.OPEN_MISERE: return "Open Misere"
        suit_str = self.suit.value if self.suit != Suit.NONE else "No Trumps"
        return f"{self.tricks} {suit_str}"

class Observation:
    def __init__(self, hand: List[Card], team_scores: Tuple[int, int], bid_history: List[Tuple[int, Optional[Bid]]], 
                 trick_history: List[List[Tuple[int, Card]]], current_trick: List[Tuple[int, Card]],
                 contract: Optional[Bid], contract_winner: Optional[int], kitty: Optional[List[Card]] = None, 
                 discards: Optional[List[Card]] = None, player_index: int = 0, exposed_hand: Optional[List[Card]] = None):
        self.hand = hand
        self.team_scores = team_scores
        self.bid_history = bid_history
        self.trick_history = trick_history
        self.current_trick = current_trick
        self.contract = contract
        self.contract_winner = contract_winner
        self.kitty = kitty
        self.discards = discards
        self.player_index = player_index
        self.exposed_hand = exposed_hand

def get_card_power(card: Card, trump_suit: Suit, lead_suit: Suit) -> int:
    """Calculates power of a card relative to trumps and lead suit."""
    # Suit contracts
    if trump_suit != Suit.NONE:
        if card.rank == Rank.JOKER:
            return 1000  # Highest
        if card.rank == Rank.JACK and card.suit == trump_suit:
            return 999   # Right Bower
        if card.rank == Rank.JACK and card.suit == trump_suit.other_of_color():
            return 998   # Left Bower
        
        if card.suit == trump_suit:
            return 900 + card.rank.value
        
        if card.suit == lead_suit:
            return 100 + card.rank.value
        
        return card.rank.value

    # No Trumps (Joker is sole trump)
    if card.rank == Rank.JOKER:
        return 1000
    
    if card.suit == lead_suit:
        return 100 + card.rank.value
    
    return card.rank.value

class GameEngine:
    def __init__(self, on_update=None):
        self.deck = self._create_deck()
        self.team_scores = [0, 0] # Team 0: Players 0 & 2, Team 1: Players 1 & 3
        self.dealer = 0
        self.on_update = on_update
        self.reset_hand()

    def _notify(self, phase, **kwargs):
        if self.on_update:
            self.on_update(phase, **kwargs)

    def _create_deck(self) -> List[Card]:
        deck = []
        for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]:
            for rank in Rank:
                if rank == Rank.JOKER: continue
                if rank == Rank.FOUR and suit.color() == "Black": continue
                if rank in [Rank.TWO, Rank.THREE]: continue
                deck.append(Card(suit, rank))
        deck.append(Card(Suit.NONE, Rank.JOKER))
        return deck

    def reset_hand(self):
        self.hands = [[] for _ in range(4)]
        self.kitty = []
        self.bid_history = []
        self.contract = None
        self.contract_winner = None
        self.trick_history = []
        self.current_trick = []
        self.discards = [None] * 4
        self.nominated_joker_suit = Suit.NONE

    def deal(self):
        random.shuffle(self.deck)
        ptr = 0
        # 3 to each
        for i in range(4):
            self.hands[i].extend(self.deck[ptr:ptr+3]); ptr += 3
        # 1 to kitty
        self.kitty.append(self.deck[ptr]); ptr += 1
        # 4 to each
        for i in range(4):
            self.hands[i].extend(self.deck[ptr:ptr+4]); ptr += 4
        # 1 to kitty
        self.kitty.append(self.deck[ptr]); ptr += 1
        # 3 to each
        for i in range(4):
            self.hands[i].extend(self.deck[ptr:ptr+3]); ptr += 3
        # 1 to kitty
        self.kitty.append(self.deck[ptr]); ptr += 1

    def get_legal_bids(self, current_highest: Optional[Bid]) -> List[Bid]:
        bids = []
        # Standard bids 6-10
        for tricks in range(6, 11):
            for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]:
                b = Bid(tricks, BidType.NO_TRUMPS if suit == Suit.NONE else BidType.SUIT, suit)
                if current_highest is None or b > current_highest:
                    bids.append(b)
        
        # Misere rules: 
        # Closed Misere only after a 7-level bid
        # Open Misere only after an 8-level bid
        
        has_7_level = current_highest and current_highest.tricks >= 7
        has_8_level = current_highest and current_highest.tricks >= 8

        # Misere
        closed_m = Bid(0, BidType.CLOSED_MISERE)
        if has_7_level and (current_highest is None or closed_m > current_highest):
            bids.append(closed_m)
        
        open_m = Bid(0, BidType.OPEN_MISERE)
        if has_8_level and (current_highest is None or open_m > current_highest):
            bids.append(open_m)
            
        return bids

    def get_legal_moves(self, player_index: int) -> List[Card]:
        hand = self.hands[player_index]
        if not self.current_trick:
            return hand[:]
        
        lead_player, lead_card = self.current_trick[0]
        trump_suit = self.contract.suit if self.contract.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        
        # Handle special Joker lead in No Trumps
        if self.contract.bid_type == BidType.NO_TRUMPS and lead_card.rank == Rank.JOKER:
            lead_suit = self.nominated_joker_suit
        else:
            lead_suit = lead_card.get_effective_suit(trump_suit)

        # Must follow suit
        follow_suit_cards = [c for c in hand if c.get_effective_suit(trump_suit) == lead_suit]
        if follow_suit_cards:
            return follow_suit_cards
        
        # If can't follow suit, can play anything
        return hand[:]

    def play_trick(self, players):
        lead_player = (self.contract_winner if not self.trick_history else 
                       self.determine_trick_winner(self.trick_history[-1]))
        
        self.current_trick = []
        for i in range(4):
            current_p = (lead_player + i) % 4
            if self.contract.bid_type in [BidType.CLOSED_MISERE, BidType.OPEN_MISERE] and current_p == (self.contract_winner + 2) % 4:
                # Partner doesn't play in Misere
                continue
            
            obs = self.get_observation(current_p)
            legal = self.get_legal_moves(current_p)
            
            # Joker nomination in No Trump if leading
            move = players[current_p].make_move(obs, legal)
            
            if self.contract.bid_type == BidType.NO_TRUMPS and move.rank == Rank.JOKER and i == 0:
                self.nominated_joker_suit = players[current_p].nominate_joker_suit(obs)

            self.hands[current_p].remove(move)
            self.current_trick.append((current_p, move))
            self._notify("move", player=current_p, card=move)
            
        self.trick_history.append(self.current_trick)

    def determine_trick_winner(self, trick: List[Tuple[int, Card]]) -> int:
        trump_suit = self.contract.suit if self.contract.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        lead_player, lead_card = trick[0]
        
        if self.contract.bid_type == BidType.NO_TRUMPS and lead_card.rank == Rank.JOKER:
            lead_suit = self.nominated_joker_suit
        else:
            lead_suit = lead_card.get_effective_suit(trump_suit)
            
        best_p, best_card = trick[0]
        best_power = get_card_power(best_card, trump_suit, lead_suit)
        
        for p, card in trick[1:]:
            power = get_card_power(card, trump_suit, lead_suit)
            if power > best_power:
                best_power = power
                best_p = p
        return best_p

    def get_observation(self, player_index: int) -> Observation:
        team_scores = (self.team_scores[0], self.team_scores[1])
        kitty = self.kitty if player_index == self.contract_winner else None
        discards = self.discards[player_index] if player_index == self.contract_winner else None
        
        exposed_hand = None
        if self.contract and self.contract.bid_type == BidType.OPEN_MISERE:
            exposed_hand = self.hands[self.contract_winner][:]

        return Observation(
            hand=self.hands[player_index][:],
            team_scores=team_scores,
            bid_history=self.bid_history[:],
            trick_history=self.trick_history[:],
            current_trick=self.current_trick[:],
            contract=self.contract,
            contract_winner=self.contract_winner,
            kitty=kitty,
            discards=discards,
            player_index=player_index,
            exposed_hand=exposed_hand
        )

    def run_hand(self, players):
        self.reset_hand()
        self.deal()
        
        # Bidding
        highest_bid = None
        bidder = (self.dealer + 1) % 4
        active_bidders = [True, True, True, True]
        
        while sum(active_bidders) > 1 or (sum(active_bidders) == 1 and highest_bid is None):
            if not active_bidders[bidder]:
                bidder = (bidder + 1) % 4
                continue
            
            obs = self.get_observation(bidder)
            legal = self.get_legal_bids(highest_bid)
            bid = players[bidder].make_bid(obs, legal)
            
            if bid is None:
                active_bidders[bidder] = False
                self.bid_history.append((bidder, None))
            else:
                highest_bid = bid
                self.contract_winner = bidder
                self.bid_history.append((bidder, bid))
            
            self._notify("bid", bidder=bidder, bid=bid)

            if all(not b for b in active_bidders) and highest_bid is None:
                # All pass
                self._notify("all_pass")
                self.dealer = (self.dealer + 1) % 4
                return
            
            bidder = (bidder + 1) % 4
        
        self.contract = highest_bid
        self._notify("contract_set", contract=self.contract, winner=self.contract_winner)
        
        # Kitty
        self.hands[self.contract_winner].extend(self.kitty)
        obs = self.get_observation(self.contract_winner)
        self._notify("kitty_taken", player=self.contract_winner, kitty=self.kitty)
        discards = players[self.contract_winner].discard_kitty(obs)
        for d in discards:
            self.hands[self.contract_winner].remove(d)
        self.discards[self.contract_winner] = discards
        self._notify("kitty_discarded", player=self.contract_winner)
        
        # Play 10 tricks
        for i in range(10):
            self.play_trick(players)
            self._notify("trick_end", winner=self.determine_trick_winner(self.trick_history[-1]))
            
        # Scoring
        self.calculate_score()
        self._notify("hand_end", scores=self.team_scores)
        self.dealer = (self.dealer + 1) % 4

    def calculate_score(self):
        winning_team = self.contract_winner % 2
        defending_team = 1 - winning_team
        
        tricks_won_by_winner = 0
        tricks_won_by_defender = 0
        
        for trick in self.trick_history:
            winner = self.determine_trick_winner(trick)
            if winner % 2 == winning_team:
                tricks_won_by_winner += 1
            else:
                tricks_won_by_defender += 1
        
        # Contract team scoring
        success = False
        if self.contract.bid_type in [BidType.CLOSED_MISERE, BidType.OPEN_MISERE]:
            success = (tricks_won_by_winner == 0)
        else:
            success = (tricks_won_by_winner >= self.contract.tricks)
            
        points = self.contract.points
        if success:
            # 10-trick bonus
            if tricks_won_by_winner == 10 and points < 250:
                points = 250
            self.team_scores[winning_team] += points
        else:
            self.team_scores[winning_team] -= points
            
        # Defending team scoring
        def_points = tricks_won_by_defender * 10
        if self.team_scores[defending_team] + def_points > 490:
            # 490 Rule
            if self.team_scores[defending_team] < 490:
                self.team_scores[defending_team] = 490
        else:
            self.team_scores[defending_team] += def_points

    def is_game_over(self) -> bool:
        return any(s >= 500 for s in self.team_scores) or any(s <= -500 for s in self.team_scores)
