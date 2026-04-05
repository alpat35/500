import math
from typing import List, Optional, Dict, Tuple, Set
from players.base import Player
from engine import Observation, Card, Bid, Suit, BidType, Rank, get_card_power

class TricksterBot(Player):
    def __init__(self, variation="Australian"):
        self.variation = variation
        self.game_over_score = 500
        self.nullo_points = 250
        self.open_nullo_points = 500
        self.deck_size = 43 # Standard 500 deck
        self._cached_deck = self._get_deck()
        
    def _get_suit_rank(self, suit: Suit) -> int:
        mapping = {
            Suit.SPADES: 0,
            Suit.CLUBS: 1,
            Suit.DIAMONDS: 2,
            Suit.HEARTS: 3,
            Suit.NONE: 4
        }
        return mapping.get(suit, -1)

    def _rank_sort(self, card: Card, trump_suit: Suit) -> int:
        if card.rank == Rank.JOKER:
            return 20
        
        if trump_suit != Suit.NONE:
            if card.rank == Rank.JACK:
                if card.suit == trump_suit:
                    return 19 # Right Bower
                if card.suit == trump_suit.other_of_color():
                    return 18 # Left Bower
        
        return card.rank.value

    def _effective_suit(self, card: Card, trump_suit: Suit) -> Suit:
        if card.rank == Rank.JOKER:
            return trump_suit
        if trump_suit != Suit.NONE:
            if card.rank == Rank.JACK and card.suit == trump_suit.other_of_color():
                return trump_suit
        return card.suit

    def _is_trump(self, card: Card, trump_suit: Suit) -> bool:
        if card.rank == Rank.JOKER:
            return True
        return self._effective_suit(card, trump_suit) == trump_suit

    def _is_card_high(self, target_card: Card, cards_played_set: Set[Card], hand_set: Set[Card], trump_suit: Suit) -> bool:
        suit = self._effective_suit(target_card, trump_suit)
        target_rank = self._rank_sort(target_card, trump_suit)
        
        # Use cached deck
        suit_cards = [c for c in self._cached_deck if self._effective_suit(c, trump_suit) == suit]
        
        # Cards in this suit with higher rank
        higher_cards = [c for c in suit_cards if self._rank_sort(c, trump_suit) > target_rank]
        
        # Check if all higher cards are accounted for (played or in hand)
        for c in higher_cards:
            if c not in cards_played_set and c not in hand_set:
                return False
        return True

    def _get_deck(self) -> List[Card]:
        # Mimic engine._create_deck
        deck = []
        for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]:
            for rank in Rank:
                if rank == Rank.JOKER: continue
                if rank == Rank.FOUR and suit.color() == "Black": continue
                if rank in [Rank.TWO, Rank.THREE]: continue
                deck.append(Card(suit, rank))
        deck.append(Card(Suit.NONE, Rank.JOKER))
        return deck

    def make_bid(self, observation: Observation, legal_bids: List[Bid]) -> Optional[Bid]:
        hand = observation.hand
        opponents_bids = [b for p, b in observation.bid_history if b and p % 2 != observation.player_index % 2]
        partners_bids = [b for p, b in observation.bid_history if b and p % 2 == observation.player_index % 2 and p != observation.player_index]
        
        player_bids = [b for p, b in observation.bid_history if p == observation.player_index and b]
        player_last_bid = player_bids[-1] if player_bids else None
        
        partner_passed_first = False
        first_bidder = observation.bid_history[0][0] if observation.bid_history else -1
        partner = (observation.player_index + 2) % 4
        for bidder, bid in observation.bid_history:
            if bidder == partner:
                if bid is None: partner_passed_first = True
                break
        
        default_partner_tricks = 1 if partner_passed_first else 2
        estimated_kitty_tricks = 1
        minimum_to_bid_6nt = 6 - default_partner_tricks - estimated_kitty_tricks
        
        tricks_by_suit = {}
        for s in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]:
            tricks_by_suit[s] = self._count_tricks(hand, s)
            
        has_joker = any(c.rank == Rank.JOKER for c in hand)
        
        # Australian 6NT lead
        if (self.variation == "Australian" and not player_bids and not partners_bids 
            and has_joker and tricks_by_suit[Suit.NONE] >= minimum_to_bid_6nt):
            six_nt = next((b for b in legal_bids if b.tricks == 6 and b.bid_type == BidType.NO_TRUMPS), None)
            if six_nt: return six_nt

        for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]:
            partner_bid_suit = any(b.suit == suit for b in partners_bids if b.bid_type in [BidType.SUIT, BidType.NO_TRUMPS])
            
            # Deduct for fewer than 5 trumps
            count = sum(1 for c in hand if self._effective_suit(c, suit) == suit)
            if suit != Suit.NONE and count < 5 and not partner_bid_suit:
                tricks_by_suit[suit] -= (5 - count)
                
            # Deduct if highest trump < Ace
            highest_trump = None
            trump_cards = [c for c in hand if self._effective_suit(c, suit) == suit]
            if trump_cards:
                highest_trump = max(trump_cards, key=lambda c: self._rank_sort(c, suit))
            
            ace = Card(suit if suit != Suit.NONE else Suit.HEARTS, Rank.ACE) # dummy suit for NT
            if highest_trump and self._rank_sort(highest_trump, suit) < self._rank_sort(ace, suit) and not partner_bid_suit:
                tricks_by_suit[suit] -= 1
                
            # Avoid opponent suits
            if any(b.suit == suit for b in opponents_bids if b.bid_type in [BidType.SUIT, BidType.NO_TRUMPS]):
                tricks_by_suit[suit] = 0
            elif suit == Suit.NONE and not has_joker and not partner_bid_suit:
                tricks_by_suit[suit] = 0
            elif partner_bid_suit and (not player_last_bid or player_last_bid.suit != suit):
                last_partner_suit_bid = next(b for b in reversed(partners_bids) if b.suit == suit)
                tricks_by_suit[suit] = max(tricks_by_suit[suit], min(8, tricks_by_suit[suit] + last_partner_suit_bid.tricks - default_partner_tricks))
            elif tricks_by_suit[suit] < 8:
                tricks_by_suit[suit] += math.floor((default_partner_tricks + estimated_kitty_tricks) * min(4.0 / max(tricks_by_suit[suit], 0.1), 1.0))
                
            if tricks_by_suit[suit] >= 9 and not has_joker:
                tricks_by_suit[suit] = 8

        matches = []
        for b in legal_bids:
            if b.bid_type in [BidType.CLOSED_MISERE, BidType.OPEN_MISERE]:
                if self._can_bid_nullo(hand, b.bid_type == BidType.OPEN_MISERE):
                    matches.append(b)
            else:
                if b.tricks <= tricks_by_suit[b.suit]:
                    matches.append(b)
        
        if not matches:
            return None
        
        best = matches[-1]
        should_signal = (self.variation == "Australian" and any(b is not None for p, b in observation.bid_history if p == partner) and not player_bids)
        
        suggestion = best
        if should_signal:
            signal_bid = next((b for b in matches if b.suit == best.suit), None)
            if signal_bid: suggestion = signal_bid

        # Game over logic
        player_score = observation.team_scores[observation.player_index % 2]
        
        # In Australian rules, you must win a contract to exceed 490.
        # If we are at or above 490, any successful bid wins the game.
        if suggestion.points + player_score >= self.game_over_score or player_score >= 490:
            partners = [p for p in range(4) if p % 2 == observation.player_index % 2 and p != observation.player_index]
            high_bid = None
            high_bidder = -1
            for p, b in observation.bid_history:
                if b and (high_bid is None or self._is_overbid(b, high_bid)):
                    high_bid = b
                    high_bidder = p
            
            team_has_high_bid = (high_bidder == observation.player_index or high_bidder in partners)
            
            # If our team already has a bid that wins the game, and we can't re-enter (we can't),
            # we should pass unless we need to protect against an opponent's overbid.
            # However, the simple Trickster logic is to just bid the minimum needed.
            if team_has_high_bid and high_bid.points + player_score >= self.game_over_score:
                return None
            
            # Bid only as high as needed to win the game
            # If we're at 490, any 6-level bid wins.
            needed = next((b for b in matches if b.suit == suggestion.suit and (b.points + player_score >= self.game_over_score or player_score >= 490)), suggestion)
            suggestion = needed

        return suggestion

    def _is_overbid(self, new_bid: Bid, current_bid: Optional[Bid]) -> bool:
        if current_bid is None: return True
        
        # Special Australian Rule: 8 Spades (240) overbids Closed Misere (250)
        if (new_bid.tricks == 8 and new_bid.suit == Suit.SPADES and 
            current_bid.bid_type == BidType.CLOSED_MISERE):
            return True
        
        # Standard escalation: must have higher point value
        if new_bid.points > current_bid.points:
            return True
        
        if new_bid.points < current_bid.points:
            return False
            
        # If points are equal, No Trumps > Hearts > Diamonds > Clubs > Spades
        order = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]
        return order.index(new_bid.suit) > order.index(current_bid.suit)

    def _count_tricks(self, hand: List[Card], trump_suit: Suit) -> int:
        deck = self._get_deck()
        deck_by_suit = {}
        for c in deck:
            eff_s = self._effective_suit(c, trump_suit)
            if eff_s not in deck_by_suit: deck_by_suit[eff_s] = []
            deck_by_suit[eff_s].append(c)
        for s in deck_by_suit:
            deck_by_suit[s].sort(key=lambda c: self._rank_sort(c, trump_suit))
            
        hand_by_suit = {s: [] for s in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS, Suit.NONE]}
        for c in hand:
            eff_s = self._effective_suit(c, trump_suit)
            hand_by_suit[eff_s].append(c)
        for s in hand_by_suit:
            hand_by_suit[s].sort(key=lambda c: self._rank_sort(c, trump_suit))
            
        tricks = 0
        n_jokers = sum(1 for c in hand if c.rank == Rank.JOKER)
        
        if trump_suit == Suit.NONE:
            tricks += n_jokers
        else:
            trump_cards = hand_by_suit[trump_suit]
            if len(trump_cards) < 4: return 0
            
            for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]:
                if suit == trump_suit: continue
                count_in_suit = len(hand_by_suit[suit])
                if count_in_suit < 2:
                    trump_in = min(2 - count_in_suit, len(trump_cards))
                    tricks += trump_in
                    trump_cards = trump_cards[trump_in:] # Remove used trumps
        
        for suit in [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]:
            suit_deck = deck_by_suit.get(suit, [])
            suit_hand = hand_by_suit[suit][:]
            if not suit_deck: continue
            
            high_rank = self._rank_sort(suit_deck[-1], trump_suit)
            next_highest_rank = high_rank
            
            # Stopper logic:
            # In NT, a suit is only runnable if we have a stopper (high card or Joker).
            # The Joker acts as a universal stopper for the first suit that needs it.
            has_stopper = any(self._rank_sort(c, trump_suit) >= high_rank - 1 for c in suit_hand)
            if n_jokers > 0:
                has_stopper = True
            
            while suit_hand:
                if trump_suit != Suit.NONE and suit != trump_suit and high_rank - next_highest_rank > 1:
                    break
                
                target_card = suit_hand[-1]
                target_rank = self._rank_sort(target_card, trump_suit)
                
                gaps = sum(1 for c in suit_deck if target_rank < self._rank_sort(c, trump_suit) <= next_highest_rank and c not in suit_hand)
                below = sum(1 for c in suit_hand if self._rank_sort(c, trump_suit) < target_rank)
                
                if gaps > below:
                    # If we have a Joker, we can use it to regain lead and establish the suit
                    if trump_suit == Suit.NONE and n_jokers > 0:
                        tricks += len(suit_hand)
                        n_jokers -= 1 # Joker "spent" to establish this suit
                    break
                
                tricks += 1
                next_highest_rank = target_rank - 1
                suit_hand.remove(target_card)
                suit_hand = suit_hand[gaps:]
                
            if trump_suit == Suit.NONE and not has_stopper:
                return 0
                
        return tricks

    def _can_bid_nullo(self, hand: List[Card], is_open: bool) -> bool:
        if any(c.rank == Rank.JOKER for c in hand): return False
        allowed_gaps = 0 if is_open else 3
        
        deck = self._get_deck()
        std_suits = [Suit.SPADES, Suit.CLUBS, Suit.DIAMONDS, Suit.HEARTS]
        
        for suit in std_suits:
            suit_deck = sorted([c for c in deck if c.suit == suit], key=lambda c: c.rank.value)
            suit_hand = sorted([c for c in hand if c.suit == suit], key=lambda c: c.rank.value)
            if not suit_deck: continue
            
            low_rank = suit_deck[0].rank.value
            for card in suit_hand:
                rank = card.rank.value
                gaps = rank - low_rank - sum(1 for c in suit_hand if low_rank < c.rank.value < rank)
                if gaps > allowed_gaps: return False
        return True

    def discard_kitty(self, observation: Observation) -> List[Card]:
        hand = observation.hand
        count = 3 # Engine-fixed kitty size
        the_bid = observation.contract
        trump = the_bid.suit if the_bid.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        
        if the_bid.bid_type in [BidType.CLOSED_MISERE, BidType.OPEN_MISERE]:
            cards = sorted([c for c in hand if self._is_trump(c, trump)], key=lambda c: self._rank_sort(c, trump))
            cards = cards[:count]
            if len(cards) < count:
                others = sorted([c for c in hand if not self._is_trump(c, trump)], key=lambda c: self._rank_sort(c, trump), reverse=True)
                cards.extend(others[:count - len(cards)])
            return cards
        
        if the_bid.bid_type == BidType.NO_TRUMPS:
            return sorted(hand, key=lambda c: self._rank_sort(c, trump))[:count]
            
        # Standard contract
        # Group by effective suit
        suits_dict = {}
        for c in hand:
            s = self._effective_suit(c, trump)
            if s not in suits_dict: suits_dict[s] = []
            suits_dict[s].append(c)
        
        for s in suits_dict:
            suits_dict[s].sort(key=lambda c: self._rank_sort(c, trump))
            
        # Logic from SuggestDiscard
        suit_keys = list(suits_dict.keys())
        
        # Contextual high rank from cached deck
        deck_by_suit = {}
        for c in self._cached_deck:
            eff_s = self._effective_suit(c, trump)
            if eff_s not in deck_by_suit: deck_by_suit[eff_s] = []
            deck_by_suit[eff_s].append(c)

        def discard_priority(s):
            is_trump = (s == trump)
            cards = suits_dict[s]
            
            # Contextual high rank calculation
            suit_deck = deck_by_suit.get(s, [])
            high_rank_in_suit = self._rank_sort(max(suit_deck, key=lambda c: self._rank_sort(c, trump)), trump) if suit_deck else 14
            
            gap_to_boss = high_rank_in_suit - self._rank_sort(cards[-1], trump)
            potential_void = 1 if (0 >= gap_to_boss - (len(cards) - 1)) else 0
            
            return (is_trump, potential_void, -gap_to_boss, len(cards))

        suit_keys.sort(key=discard_priority)
        
        discard_pile = []
        for s in suit_keys:
            discard_pile.extend(suits_dict[s])
            
        return discard_pile[:count]

    def make_move(self, observation: Observation, legal_moves: List[Card]) -> Card:
        player_index = observation.player_index
        contract = observation.contract
        trump = contract.suit if contract.bid_type in [BidType.SUIT, BidType.NO_TRUMPS] else Suit.NONE
        
        # Joker lead protection in No Trumps
        if trump == Suit.NONE and not observation.current_trick:
            jokers = [c for c in legal_moves if c.rank == Rank.JOKER]
            non_jokers = [c for c in legal_moves if c.rank != Rank.JOKER]
            if jokers and non_jokers:
                legal_moves = non_jokers

        # Performance optimization: build sets once per move
        hand_set = set(observation.hand)
        cards_played = [c for t in observation.trick_history for p, c in t] + [c for p, c in observation.current_trick]
        cards_played_set = set(cards_played)

        # Nullo play
        is_nullo = (contract.bid_type in [BidType.CLOSED_MISERE, BidType.OPEN_MISERE])
        if is_nullo and player_index == observation.contract_winner:
            return self._try_dump_em(observation.current_trick, legal_moves, 4, trump)
            
        # Nullo busting
        if is_nullo and player_index != observation.contract_winner:
            return self._try_bust_nullo(observation, legal_moves, trump)
            
        # Partner taking trick logic
        is_partner_taking = False
        card_taking = None
        trick_taker = -1
        if observation.current_trick:
            # Re-implement determine_trick_winner locally
            lead_card = observation.current_trick[0][1]
            lead_suit = lead_card.get_effective_suit(trump)
            best_p, best_card = observation.current_trick[0]
            best_power = get_card_power(best_card, trump, lead_suit)
            for p, c in observation.current_trick[1:]:
                pwr = get_card_power(c, trump, lead_suit)
                if pwr > best_power:
                    best_power = pwr
                    best_p = p
                    best_card = c
            trick_taker = best_p
            card_taking = best_card
            is_partner_taking = (best_p % 2 == player_index % 2 and best_p != player_index)

        # Standard play
        is_defending = (player_index % 2 != observation.contract_winner % 2)
        return self._try_take_em(observation, legal_moves, is_partner_taking, card_taking, trick_taker, is_defending, trump, cards_played_set, hand_set)

    def _try_dump_em(self, trick: List[Tuple[int, Card]], legal_cards: List[Card], n_players: int, trump_suit: Suit, take_with_high=False) -> Card:
        if not trick:
            return min(legal_cards, key=lambda c: self._rank_sort(c, trump_suit))
        
        lead_card = trick[0][1]
        trick_suit = self._effective_suit(lead_card, trump_suit)
        
        # Follow suit
        follow = [c for c in legal_cards if self._effective_suit(c, trump_suit) == trick_suit]
        if follow:
            # If lead was not trump and there's trump in trick, dump highest
            any_trump_in_trick = any(self._is_trump(c, trump_suit) for p, c in trick)
            if any_trump_in_trick and not self._is_trump(lead_card, trump_suit):
                return max(follow, key=lambda c: self._rank_sort(c, trump_suit))
            
            # Dump highest below taker
            taker_rank = max(self._rank_sort(c, trump_suit) for p, c in trick if self._effective_suit(c, trump_suit) == trick_suit)
            below = [c for c in follow if self._rank_sort(c, trump_suit) < taker_rank]
            if below:
                return max(below, key=lambda c: self._rank_sort(c, trump_suit))
            
            if take_with_high or len(trick) == n_players - 1:
                return max(follow, key=lambda c: self._rank_sort(c, trump_suit))
            return min(follow, key=lambda c: self._rank_sort(c, trump_suit))
            
        # Can't follow
        trumps_in_hand = [c for c in legal_cards if self._is_trump(c, trump_suit)]
        any_trump_in_trick = any(self._is_trump(c, trump_suit) for p, c in trick)
        if any_trump_in_trick:
            max_trump_in_trick = max(self._rank_sort(c, trump_suit) for p, c in trick if self._is_trump(c, trump_suit))
            below = [c for c in trumps_in_hand if self._rank_sort(c, trump_suit) < max_trump_in_trick]
            if below:
                return max(below, key=lambda c: self._rank_sort(c, trump_suit))
            non_trumps = [c for c in legal_cards if not self._is_trump(c, trump_suit)]
            if non_trumps:
                return max(non_trumps, key=lambda c: self._rank_sort(c, trump_suit))
        else:
            non_trumps = [c for c in legal_cards if not self._is_trump(c, trump_suit)]
            if non_trumps:
                return max(non_trumps, key=lambda c: self._rank_sort(c, trump_suit))
            
        return min(legal_cards, key=lambda c: self._rank_sort(c, trump_suit))

    def _try_bust_nullo(self, observation: Observation, legal_cards: List[Card], trump_suit: Suit) -> Card:
        trick = observation.current_trick
        contract_winner = observation.contract_winner
        exposed_hand = observation.exposed_hand
        
        if not trick:
            # Leading against Nullo
            if exposed_hand:
                # We know exactly what they have!
                # 1. Target suits where they have "danger" cards (not their lowest in that suit)
                # 2. Or suits where they only have one card left
                
                exposed_by_suit = {}
                for c in exposed_hand:
                    s = self._effective_suit(c, trump_suit)
                    if s not in exposed_by_suit: exposed_by_suit[s] = []
                    exposed_by_suit[s].append(c)
                
                # Sort suits by how many cards they have (descending)
                target_suits = sorted(exposed_by_suit.keys(), key=lambda s: len(exposed_by_suit[s]), reverse=True)
                
                for s in target_suits:
                    suit_moves = [c for c in legal_cards if self._effective_suit(c, trump_suit) == s]
                    if suit_moves:
                        # Lead a card that they MUST beat or is higher than their lowest
                        their_min_rank = self._rank_sort(min(exposed_by_suit[s], key=lambda c: self._rank_sort(c, trump_suit)), trump_suit)
                        
                        # Find our card that is just above their minimum
                        winners = [c for c in suit_moves if self._rank_sort(c, trump_suit) > their_min_rank]
                        if winners:
                            return min(winners, key=lambda c: self._rank_sort(c, trump_suit))
                        
                        # Fallback: lead highest in this suit
                        return max(suit_moves, key=lambda c: self._rank_sort(c, trump_suit))

            # Default heuristic if not open or no good target found
            suit_counts = {}
            for c in observation.hand:
                s = self._effective_suit(c, trump_suit)
                suit_counts[s] = suit_counts.get(s, 0) + 1
            
            sorted_suits = sorted(suit_counts.keys(), key=lambda s: suit_counts[s], reverse=True)
            for s in sorted_suits:
                suit_moves = [c for c in legal_cards if self._effective_suit(c, trump_suit) == s]
                if suit_moves:
                    return max(suit_moves, key=lambda c: self._rank_sort(c, trump_suit))
            
            return self._try_dump_em(trick, legal_cards, 4, trump_suit)
            
        # If nullo player taking trick, try to get under
        trick_taker = -1
        best_power = -1
        lead_card = trick[0][1]
        lead_suit = lead_card.get_effective_suit(trump_suit)
        for p, c in trick:
            pwr = get_card_power(c, trump_suit, lead_suit)
            if pwr > best_power:
                best_power = pwr
                trick_taker = p
        
        if trick_taker == contract_winner:
            return self._try_dump_em(trick, legal_cards, 4, trump_suit, take_with_high=True)
            
        # Ducking logic
        return max(legal_cards, key=lambda c: (self._is_trump(c, trump_suit), self._rank_sort(c, trump_suit)))

    def _try_take_em(self, observation: Observation, legal_cards: List[Card], is_partner_taking: bool, card_taking: Card, trick_taker: int, is_defending: bool, trump_suit: Suit, cards_played_set: Set[Card], hand_set: Set[Card]) -> Card:
        trick = observation.current_trick
        hand = observation.hand
        
        if not trick:
            # Leading logic
            # If we have boss cards, lead them
            boss_cards = [c for c in legal_cards if self._is_card_high(c, cards_played_set, hand_set, trump_suit)]
            if boss_cards:
                # Lead boss in longest suit
                suit_counts = {}
                for c in hand:
                    s = self._effective_suit(c, trump_suit)
                    suit_counts[s] = suit_counts.get(s, 0) + 1
                boss_cards.sort(key=lambda c: suit_counts.get(self._effective_suit(c, trump_suit), 0), reverse=True)
                return boss_cards[0]
                
            # Otherwise lead low from a weak suit
            return self._lowest_card_from_weakest_suit(legal_cards, hand, trump_suit)
            
        lead_card = trick[0][1]
        trick_suit = self._effective_suit(lead_card, trump_suit)
        
        follow = [c for c in legal_cards if self._effective_suit(c, trump_suit) == trick_suit]
        if follow:
            if self._is_trump(lead_card, trump_suit) or all(not self._is_trump(c, trump_suit) for p, c in trick):
                if is_partner_taking:
                    # Partner winning, don't overplay
                    return min(follow, key=lambda c: self._rank_sort(c, trump_suit))
                
                # Try to win
                highest_in_trick = max(self._rank_sort(c, trump_suit) for p, c in trick if self._effective_suit(c, trump_suit) == trick_suit)
                winners = [c for c in follow if self._rank_sort(c, trump_suit) > highest_in_trick]
                if winners:
                    return min(winners, key=lambda c: self._rank_sort(c, trump_suit))
                return min(follow, key=lambda c: self._rank_sort(c, trump_suit))
        elif any(self._is_trump(c, trump_suit) for c in legal_cards):
            # Trump in?
            trumps_in_hand = [c for c in legal_cards if self._is_trump(c, trump_suit)]
            if is_partner_taking:
                return self._lowest_card_from_weakest_suit(legal_cards, hand, trump_suit)
            
            any_trump_in_trick = any(self._is_trump(c, trump_suit) for p, c in trick)
            if not any_trump_in_trick:
                return min(trumps_in_hand, key=lambda c: self._rank_sort(c, trump_suit))
            else:
                highest_trump = max(self._rank_sort(c, trump_suit) for p, c in trick if self._is_trump(c, trump_suit))
                winners = [c for c in trumps_in_hand if self._rank_sort(c, trump_suit) > highest_trump]
                if winners:
                    return min(winners, key=lambda c: self._rank_sort(c, trump_suit))
                    
        return self._lowest_card_from_weakest_suit(legal_cards, hand, trump_suit)

    def _lowest_card_from_weakest_suit(self, legal_cards: List[Card], hand: List[Card], trump_suit: Suit) -> Card:
        non_trumps = [c for c in legal_cards if not self._is_trump(c, trump_suit)]
        if not non_trumps:
            return min(legal_cards, key=lambda c: self._rank_sort(c, trump_suit))
            
        # Group by suit and count
        suit_counts = {}
        for c in hand:
            if self._is_trump(c, trump_suit): continue
            s = self._effective_suit(c, trump_suit)
            suit_counts[s] = suit_counts.get(s, 0) + 1
            
        # Favor longest suit's lowest card
        non_trumps.sort(key=lambda c: (suit_counts.get(self._effective_suit(c, trump_suit), 0), self._rank_sort(c, trump_suit)), reverse=True)
        return non_trumps[-1]

    def nominate_joker_suit(self, observation: Observation) -> Suit:
        # Longest suit
        counts = {}
        for c in observation.hand:
            if c.suit != Suit.NONE:
                counts[c.suit] = counts.get(c.suit, 0) + 1
        if not counts: return Suit.HEARTS
        return max(counts, key=counts.get)
