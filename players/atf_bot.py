import random
from typing import List, Optional, Set, Dict
from players.base import Player
from engine import Observation, Card, Bid, Suit, BidType, Rank, get_card_power

class ATFBot(Player):
    def __init__(self):
        super().__init__()
        self.known_aces = {} # Player index -> Set of suits
        self.known_joker = None # Player index
        self.voids = [set() for _ in range(4)] # Player index -> Set of suits
        self.unplayed_trumps = set()

    def _reset_tracking(self, observation: Observation):
        self.known_aces = {i: set() for i in range(4)}
        self.known_joker = None
        self.voids = [set() for _ in range(4)]
        self.unplayed_trumps = set() # Will be populated if contract set
        
        # Parse bid history to find known cards
        # ATF Bidding: 6S=AS, 6C=AC, 6D=AD, 6H=AH, 6NT=Joker
        # This is the simplified version. 
        # Reality: 6S (AS), 6C (AC, denied AS), 6D (AD, denied AS/AC), 6H (AH, denied all others), 6NT (Joker, denied all Aces)
        
        ace_suits = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]
        
        current_ace_ptr = 0
        for bidder, bid in observation.bid_history:
            if bid is None: continue
            if bid.tricks == 6:
                if bid.bid_type == BidType.SUIT:
                    suit_idx = ace_suits.index(bid.suit)
                    self.known_aces[bidder].add(bid.suit)
                elif bid.bid_type == BidType.NO_TRUMPS:
                    self.known_joker = bidder
            elif bid.tricks == 7:
                # 7-level responses if bid was higher
                pass # TODO: Implement complex response logic if needed

    def make_bid(self, observation: Observation, legal_bids: List[Bid]) -> Optional[Bid]:
        # Implementation of 2.1 Standard Key-Card Bidding
        ace_suits = {Suit.SPADES: Rank.ACE, Suit.CLUBS: Rank.ACE, Suit.DIAMONDS: Rank.ACE, Suit.HEARTS: Rank.ACE}
        my_aces = [s for s, r in ace_suits.items() if any(c.suit == s and c.rank == r for c in observation.hand)]
        has_joker = any(c.rank == Rank.JOKER for c in observation.hand)
        
        # Find the first key card we have that hasn't been denied
        # ATF Order: Spades -> Clubs -> Diamonds -> Hearts -> No Trumps
        ordered_suits = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]
        
        # Check what has been denied by previous bidders
        denied_suits = set()
        for bidder, bid in observation.bid_history:
            if bid and bid.tricks == 6:
                if bid.bid_type == BidType.SUIT:
                    idx = ordered_suits.index(bid.suit)
                    denied_suits.update(ordered_suits[:idx])
                elif bid.bid_type == BidType.NO_TRUMPS:
                    denied_suits.update(ordered_suits)

        # 1. Key Card Bidding
        for s in ordered_suits:
            if s in my_aces and s not in denied_suits:
                # Can we bid 6 of this?
                target = Bid(6, BidType.SUIT, s)
                if any(b.tricks == 6 and b.suit == s for b in legal_bids):
                    return target
                # If 6 is taken, try 7
                target = Bid(7, BidType.SUIT, s)
                if any(b.tricks == 7 and b.suit == s for b in legal_bids):
                    return target

        if has_joker and all(s in denied_suits or s not in my_aces for s in ordered_suits):
            target = Bid(6, BidType.NO_TRUMPS, Suit.NONE)
            if any(b.tricks == 6 and b.suit == Suit.NONE for b in legal_bids):
                return target
            target = Bid(7, BidType.NO_TRUMPS, Suit.NONE)
            if any(b.tricks == 7 and b.suit == Suit.NONE for b in legal_bids):
                return target

        # 2. Keep Alive (2.3)
        partner = (observation.player_index + 2) % 4
        partner_bid = next((b for p, b in reversed(observation.bid_history) if p == partner and b), None)
        if partner_bid and partner_bid.tricks == 6:
            # If I have nothing, bid 7 of partner's suit
            target = Bid(7, partner_bid.bid_type == BidType.NO_TRUMPS and BidType.NO_TRUMPS or BidType.SUIT, partner_bid.suit)
            if any(b.tricks == 7 and b.suit == partner_bid.suit for b in legal_bids):
                return target

        # 3. Sacrifice Bidding (2.4)
        # TODO: Implement if scoreboard is threatening
        
        return None # Pass

    def discard_kitty(self, observation: Observation) -> List[Card]:
        # 3. Kitty Management
        hand = observation.hand[:]
        trump_suit = observation.contract.suit if observation.contract.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        
        # Never discard a trump
        trumps = [c for c in hand if c.is_trump(trump_suit)]
        non_trumps = [c for c in hand if not c.is_trump(trump_suit)]
        
        # ATF: Retain Partner Access (keep a rag of partner's Ace suit)
        partner = (observation.player_index + 2) % 4
        self._reset_tracking(observation)
        p_aces = self.known_aces[partner]
        
        protected = []
        for s in p_aces:
            rags = [c for c in non_trumps if c.suit == s and c.rank < Rank.TEN]
            if rags:
                protected.append(min(rags, key=lambda x: x.rank))

        # ATF: Guard Honors (K+1, Q+2)
        for s in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]:
            if s == trump_suit: continue
            suit_cards = [c for c in non_trumps if c.suit == s]
            ranks = [c.rank for c in suit_cards]
            if Rank.KING in ranks:
                rags = [c for c in suit_cards if c.rank < Rank.KING]
                if rags: protected.append(random.choice(rags))
            if Rank.QUEEN in ranks:
                rags = [c for c in suit_cards if c.rank < Rank.QUEEN]
                if len(rags) >= 2: protected.extend(random.sample(rags, 2))
                elif len(rags) == 1: protected.append(rags[0])

        candidates = [c for c in non_trumps if c not in protected]
        if len(candidates) >= 3:
            # Sort by "badness" - higher rank is usually better to keep, but short-suiting is priority
            # ATF: Create Voids
            suit_counts = {}
            for c in candidates:
                suit_counts[c.suit] = suit_counts.get(c.suit, 0) + 1
            
            # Prefer discarding from suits where we have few cards (to create voids)
            candidates.sort(key=lambda x: (suit_counts[x.suit], x.rank))
            return candidates[:3]
        
        # Fallback
        non_trumps.sort(key=lambda x: x.rank)
        return non_trumps[:3]

    def make_move(self, observation: Observation, legal_moves: List[Card]) -> Card:
        self._reset_tracking(observation)
        trump_suit = observation.contract.suit if observation.contract.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        
        if not observation.current_trick:
            # I am leading
            return self._lead_strategy(observation, legal_moves, trump_suit)
        
        # I am following
        return self._follow_strategy(observation, legal_moves, trump_suit)

    def _lead_strategy(self, observation: Observation, legal_moves: List[Card], trump_suit: Suit) -> Card:
        # 4.2 Leading and Synergy
        
        # If calling team, draw trumps early (Joker, then RB, then LB)
        is_calling_team = (observation.player_index % 2 == observation.contract_winner % 2)
        if is_calling_team:
            trumps = [c for c in legal_moves if c.is_trump(trump_suit)]
            if trumps:
                # ATF: "Never lead trumps if only you and your partner have trumps remaining"
                # For simplicity, we'll draw trumps if we have high ones
                trumps.sort(key=lambda x: get_card_power(x, trump_suit, Suit.NONE), reverse=True)
                if trumps[0].rank >= Rank.JACK or trumps[0].rank == Rank.JOKER:
                    return trumps[0]

        # Lead to partner's known Ace
        partner = (observation.player_index + 2) % 4
        p_aces = self.known_aces[partner]
        for s in p_aces:
            rags = [c for c in legal_moves if c.suit == s and c.rank < Rank.ACE]
            if rags:
                return min(rags, key=lambda x: x.rank)

        # Default: lead lowest non-trump or highest trump if stuck
        non_trumps = [c for c in legal_moves if not c.is_trump(trump_suit)]
        if non_trumps:
            return min(non_trumps, key=lambda x: x.rank)
        return max(legal_moves, key=lambda x: get_card_power(x, trump_suit, Suit.NONE))

    def _follow_strategy(self, observation: Observation, legal_moves: List[Card], trump_suit: Suit) -> Card:
        lead_p, lead_card = observation.current_trick[0]
        lead_suit = lead_card.get_effective_suit(trump_suit)
        
        # ATF 4.3 Finesse: King over Ace
        # If partner leads and I have Ace + King, play King
        is_partner_lead = (lead_p == (observation.player_index + 2) % 4)
        if is_partner_lead:
            my_ranks = [c.rank for c in legal_moves if c.suit == lead_suit]
            if Rank.ACE in my_ranks and Rank.KING in my_ranks:
                return next(c for c in legal_moves if c.suit == lead_suit and c.rank == Rank.KING)

        # Determine if my team is currently winning the trick
        best_p = -1
        best_power = -1
        for p, c in observation.current_trick:
            pwr = get_card_power(c, trump_suit, lead_suit)
            if pwr > best_power:
                best_power = pwr
                best_p = p
        
        is_team_winning = (best_p % 2 == observation.player_index % 2)
        
        if is_team_winning:
            # Play lowest possible to save strength
            return min(legal_moves, key=lambda x: get_card_power(x, trump_suit, lead_suit))
        else:
            # Try to win the trick if possible
            winners = [c for c in legal_moves if get_card_power(c, trump_suit, lead_suit) > best_power]
            if winners:
                return min(winners, key=lambda x: get_card_power(x, trump_suit, lead_suit))
            else:
                return min(legal_moves, key=lambda x: get_card_power(x, trump_suit, lead_suit))

    def nominate_joker_suit(self, observation: Observation) -> Suit:
        # Choose longest suit
        counts = {}
        for c in observation.hand:
            if c.suit != Suit.NONE:
                counts[c.suit] = counts.get(c.suit, 0) + 1
        if not counts: return Suit.HEARTS
        return max(counts, key=counts.get)
