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
        # Only re-scan if history length changed
        history_len = len(observation.bid_history)
        if hasattr(self, "_last_history_len") and self._last_history_len == history_len:
            return
            
        self.known_aces = {i: set() for i in range(4)}
        self.known_joker = None
        self.voids = [set() for _ in range(4)]
        self.unplayed_trumps = set()
        
        partner_idx = (observation.player_index + 2) % 4
        
        for bidder, bid in observation.bid_history:
            if bid is None: continue
            
            # Spirit of ATF: ONLY trust partner to be following the sequence
            if bidder == partner_idx:
                if bid.tricks == 6:
                    if bid.bid_type == BidType.SUIT:
                        self.known_aces[bidder].add(bid.suit)
                    elif bid.bid_type == BidType.NO_TRUMPS:
                        self.known_joker = bidder
                elif bid.tricks == 7:
                    if bid.bid_type == BidType.SUIT:
                        self.known_aces[bidder].add(bid.suit)
        
        self._last_history_len = history_len

    def make_bid(self, observation: Observation, legal_bids: List[Bid]) -> Optional[Bid]:
        self._reset_tracking(observation)
        
        # Performance optimization: pre-calculate hand properties
        hand_set = set(observation.hand)
        ace_suits = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]
        my_aces = [s for s in ace_suits if any(c.suit == s and c.rank == Rank.ACE for c in observation.hand)]
        has_joker = any(c.rank == Rank.JOKER for c in observation.hand)
        ordered_suits = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]
        partner = (observation.player_index + 2) % 4
        
        # Determine current highest bid
        highest_bid = None
        highest_bidder = -1
        for p, b in observation.bid_history:
            if b and (highest_bid is None or b > highest_bid):
                highest_bid = b
                highest_bidder = p

        # 2. Strategic Defensive Passing (Anti-Trickster Logic)
        if highest_bidder != -1 and highest_bidder % 2 != observation.player_index % 2:
            # Opponent has the high bid. 
            # If they are near 500, check if we can bust them.
            opp_score = observation.team_scores[highest_bidder % 2]
            if opp_score >= 380: # Threatening "front door"
                # If we have the Joker or both Bowers in their trump suit, we might want to let them fail
                trump = highest_bid.suit if highest_bid.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
                stoppers = 0
                if has_joker: stoppers += 1
                if trump != Suit.NONE:
                    rb = any(c.rank == Rank.JACK and c.suit == trump for c in observation.hand)
                    lb = any(c.rank == Rank.JACK and c.suit == trump.other_of_color() for c in observation.hand)
                    if rb: stoppers += 1
                    if lb: stoppers += 1
                
                # If we have 2+ stoppers, we are 100% confident we can bust their bid. 
                # Letting them bid and go down -240 or more is better than us bidding and risking failure.
                if stoppers >= 2:
                    return None

        # 3. Standard Key-Card Bidding
        denied_suits = set()
        for bidder, bid in observation.bid_history:
            if bidder == partner and bid and bid.tricks == 6:
                if bid.bid_type == BidType.SUIT:
                    idx = ordered_suits.index(bid.suit)
                    denied_suits.update(ordered_suits[:idx])
                elif bid.bid_type == BidType.NO_TRUMPS:
                    denied_suits.update(ordered_suits)

        for s in ordered_suits:
            if s in my_aces and s not in denied_suits:
                for t in [6, 7]:
                    target = Bid(t, BidType.SUIT, s)
                    if any(b.tricks == t and b.suit == s for b in legal_bids):
                        return target

        if has_joker and all(s in denied_suits or s not in my_aces for s in ordered_suits):
            for t in [6, 7]:
                target = Bid(t, BidType.NO_TRUMPS, Suit.NONE)
                if any(b.tricks == t and b.suit == Suit.NONE for b in legal_bids):
                    return target

        # 4. Keep Alive (2.3)
        partner_bid = next((b for p, b in reversed(observation.bid_history) if p == partner and b), None)
        if partner_bid and partner_bid.tricks == 6:
            target = Bid(7, partner_bid.bid_type if partner_bid.bid_type != BidType.SUIT else BidType.SUIT, partner_bid.suit)
            if any(b.tricks == 7 and b.suit == partner_bid.suit for b in legal_bids):
                return target

        # 5. Sacrifice Bidding (2.4)
        if highest_bidder != -1 and highest_bidder % 2 != observation.player_index % 2:
            opp_score = observation.team_scores[highest_bidder % 2]
            if opp_score + highest_bid.points >= 500:
                # Opponents will win if they make this contract. 
                # If we can overbid them, do it even if we fail. 
                # Better to go down -240 than to lose the game.
                # Try to find any legal bid that is higher.
                if legal_bids:
                    # Pick the lowest possible overbid to minimize point loss
                    return legal_bids[0]
        
        return None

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
        exposed_hand = observation.exposed_hand
        
        # If defending against Misere, target the winner
        if exposed_hand and observation.player_index % 2 != observation.contract_winner % 2:
            # Similar to Trickster, find cards they MUST take
            exposed_by_suit = {}
            for c in exposed_hand:
                s = c.get_effective_suit(trump_suit)
                if s not in exposed_by_suit: exposed_by_suit[s] = []
                exposed_by_suit[s].append(c)
            
            # Sort by their length
            for s in sorted(exposed_by_suit.keys(), key=lambda x: len(exposed_by_suit[x]), reverse=True):
                suit_moves = [c for c in legal_moves if c.get_effective_suit(trump_suit) == s]
                if suit_moves:
                    # Lead high to force them to take it
                    return max(suit_moves, key=lambda x: get_card_power(x, trump_suit, s))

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
