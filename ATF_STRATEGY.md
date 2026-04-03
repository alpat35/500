# ATF 500: Strategic Implementation Guide

## 1. Core Philosophy: Information and Communication

The ATF system prioritizes exact communication over speculative "strength" bidding. The goal is to mathematically deduce the location of the four Aces and the Joker across the four hands and the kitty. Bids are strictly used to transmit explicit card holdings early, shifting to suit strength only after key cards are located.

---

## 2. The Bidding Phase

Bots should execute bidding logic sequentially based on the established ATF hierarchy.

### 2.1 Standard Key-Card Bidding
The first bid by any player communicates precise information about Aces and the Joker.

**The Order:** Spades -> Clubs -> Diamonds -> Hearts -> No Trumps.

*   **6 Spades:** Holds the Ace of Spades.
*   **6 Clubs:** Holds the Ace of Clubs; explicitly denies holding the Ace of Spades.
*   **6 Diamonds:** Holds the Ace of Diamonds; denies both black Aces.
*   **6 Hearts:** Holds the Ace of Hearts; denies all other Aces.
*   **6 No Trumps:** Holds the Joker; explicitly denies holding any Aces.

**Logic extension:** If the first bid is higher in the sequence (e.g., 6 Hearts), subsequent bidders must call their key cards at the 7-level (e.g., 7 Spades means "No Joker, but holds Ace of Spades").

### 2.2 Jump Bids (Strength Bidding)
A bid that skips the next logical level indicates suit strength but an absolute lack of key cards.

*   **Definition:** A first-caller bidding 7 Spades communicates strength in Spades, but definitively denies holding the Joker or any Aces.
*   **Subsequent Jumps:** If a player bids 7 Clubs after a 6 Clubs bid, they are communicating strength in Clubs but denying the Joker or remaining Aces.

### 2.3 Passing and Keeping the Bid Alive
*   **Passing:** A first-round pass is highly informative. It tells the partner: "I hold no Aces, no Joker, no suit strength to jump-bid, and I am handing you the responsibility to keep us in the game".
*   **The "Keep Alive" Exception:** If Partner opens with a standard 6-level Ace bid, and you hold a completely empty hand, do not pass. Passing might leave them stuck on a 6-bid they cannot win. Instead, bid 7 of their called suit (e.g., Partner bids 6 Spades; you bid 7 Spades). This is a convention that means: "I have nothing, but I am keeping the bidding open for you".

### 2.4 Sacrifice Bidding ("Calling to go Down")
Bots must monitor the scoreboard. A team has "bargaining power" equal to the points between their current score and -490.

*   **The Rule:** If the opponents are threatening to win the game on the current hand, the bot must bid higher to intentionally lose the contract ("go down") rather than let the opponents win.

---

## 3. Kitty Management and Discarding

When a bot wins the bid, it must optimize its hand for trick-taking while preserving communication lines with its partner.

*   **Never discard a trump card.**
*   **Retain Partner Access:** If the partner explicitly bid an Ace, the bot must keep at least one low card (rag) of that suit to lead to the partner's winner. Do not short-suit in this specific suit.
*   **Guard Honors:** Keep at least 1 rag to protect a King. Keep at least 2 rags to protect a Queen.
*   **Create Voids:** Outside of the above constraints, the bot should discard to short-suit itself (create a void) in off-suits to enable trumping in later.

---

## 4. Gameplay and Trick-Taking Phase

Bots must employ tracking arrays for played cards, suit distributions, and known voids to optimize trick-taking.

### 4.1 Card Tracking and State Management
*   **Trump Counting:** Bots must track exactly how many trumps remain unplayed.
*   **Suit Exhaustion & Voids:** Track all off-suit plays. If an opponent fails to follow suit, mark them as "void" in that suit. If the partner fails to follow suit, mark them as "void."
*   **Known Cards:** Update bot memory based on the bidding phase (e.g., "Partner has Ace of Hearts," "Opponent has Joker").

### 4.2 Leading and Synergy Strategies
*   **Leading to Partner's Winner:** If the bot knows the partner holds the winning card of a suit (either through bidding or deduction), lead a low card of that suit. This guarantees the team the trick while safely exhausting the bot's low cards.
*   **Drawing Trumps:** The calling team must lead trumps early to strip the defenders of their trump cards. The ideal sequence is Joker, then Right Bower, then Left Bower.
*   **Clearing the Joker:** If holding the Right Bower and knowing the opponents hold the Joker, lead the Bower to force the Joker out.
*   **Holding Back Trumps:** Never lead trumps if only you and your partner have trumps remaining; it wastes team resources. Always hold 1 or 2 trumps in reserve for the off-suit phase.

### 4.3 Finesse and Positional Play
*   **King over Ace:** If the partner leads an off-suit to the bot's known Ace, and the bot also holds the King, the bot must play the King. This signals to the partner that the bot still controls the Ace.
*   **King/Queen Leads:** If holding both the King and Queen of a suit (and the Ace is unplayed), lead the King. If the partner holds the Ace, they will not waste it on the King. If the Queen is led, the partner might accidentally burn their Ace.
*   **Positional Play:** As a general rule, the second player to act in a trick should play low, and the third player should play high.

### 4.4 No-Trump Specific Strategies
*   **Long Suits:** Lead the longest, strongest suit first to force opponents into difficult discarding decisions.
*   **Losing Early:** If lacking a strong run but holding Aces, lead small losing cards to clear out the opponents' middle cards. Save the Aces to regain the lead later without needing the Joker. Always lose No-Trump losers early.
*   **Returning Leads:** If the partner leads to the bot's Ace, the bot should return a card in that exact suit to the partner.
