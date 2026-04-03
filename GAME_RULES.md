# 500 Card Game Specification

## 1. Overview and Objective

*   **Players:** 4 players, divided into two partnerships of 2. Partners sit opposite each other.
*   **Objective:** The game ends when one team reaches a score of **500 points** or more ("out the front door") to win, or falls to **-500 points** or more ("out the back door") to lose.
*   **The 490 Rule:** A team can only score up to 490 points through defensive play; a team must successfully win a bidding contract and play the hand to exceed 490 points and win the game.

---

## 2. The Deck and Card Rankings

The game uses a **43-card deck** consisting of a standard deck with the 2s, 3s, and black 4s removed, plus one Joker. A single hand consists of 10 cards per player, played over 10 "tricks".

### When a Suit is Declared Trump
*   The **Joker** is the highest trump card.
*   The **Right Bower** is the Jack of the designated trump suit and is the second-highest trump.
*   The **Left Bower** is the Jack of the other suit of the same color as the trump suit, and is the third-highest trump.
*   **Red trump suits (Hearts/Diamonds)** contain 13 cards: Joker, Right Bower, Left Bower, A, K, Q, 10, 9, 8, 7, 6, 5, 4.
*   **Black trump suits (Spades/Clubs)** contain 12 cards: Joker, Right Bower, Left Bower, A, K, Q, 10, 9, 8, 7, 6, 5.
*   Jacks of the non-trump color retain their normal ranking (below the Queen) in their respective suits.

### When No Trumps is Declared
*   There are no Bowers.
*   Cards in all four suits rank: **A (high), K, Q, J, 10, 9, 8, 7, 6, 5, 4**.
*   The **Joker** acts as the sole trump card.

---

## 3. Dealing

*   The first dealer is chosen by draw, and the dealer role rotates clockwise for every new hand.
*   The dealer distributes cards clockwise, starting with the player on their left.
*   **Batch Sequence:** 3 to each player, 1 to the kitty, 4 to each player, 1 to the kitty, 3 to each player, and the final 1 to the kitty.
*   This leaves each player with 10 cards and a 3-card kitty in the center of the table face down.

---

## 4. Bidding

Bidding starts with the player to the dealer's left and rotates clockwise. Players bid on the number of tricks they believe their team can take, alongside a nominated trump suit (or No Trumps).

*   **Minimum Bid:** 6.
*   **Passing:** A player who does not wish to bid must say "pass". Once a player passes, they are out of the bidding and cannot re-enter.
*   **Escalation:** Every new bid must escalate the point value of the contract (see Misere exceptions below).
*   **Contract:** The highest bid becomes the contract and dictates the trump suit. A player cannot change their bid from the last one they made before all others passed.
*   **No Bids:** If all players pass, the cards are discarded and a fresh hand is dealt with no point changes.

### Standard Bidding Point Values

| Tricks | Spades | Clubs | Diamonds | Hearts | No Trumps |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **6** | 40 | 60 | 80 | 100 | 120 |
| **7** | 140 | 160 | 180 | 200 | 220 |
| **8** | 240 | 260 | 280 | 300 | 320 |
| **9** | 340 | 360 | 380 | 400 | 420 |
| **10** | 440 | 460 | 480 | 500 | 520 |

### Misere Bidding Mechanics
Misere calls are contracts where the bidder commits to taking **zero** tricks.

*   **Closed Misere (250 points):** The bidder's partner does not participate, and the bidder's hand remains hidden. This can only be bid after a 7-level bid has been made by any player.
*   **Open Misere (500 points):** The bidder's hand is displayed face up on the table, and the partner does not participate. This can be bid after any 8-level bid has been made.

#### Overbid Exceptions:
1.  Any standard 8-level bid overbids Closed Misere. **Note:** An 8 Spades bid (240 points) overbids Closed Misere (250 points) despite the lower point value. This is the only instance where a lower point value overbids a higher one.
2.  Only a 10 No Trumps bid (520 points) overbids Open Misere.

---

## 5. The Kitty

*   The player who secures the final bid (the highest bidder) claims the 3 cards in the kitty.
*   They combine the kitty into their hand and must secretly discard 3 cards face down to return their hand to exactly 10 cards.
*   **Discard Rules:** A player is legally permitted to discard any card, including trumps, into the discard pile.

---

## 6. Gameplay

*   The winning bidder leads the first card of the first trick.
*   Play proceeds clockwise.
*   **Following Suit:** Players must follow the suit led if they hold a card of that suit.
*   **Trump/Discard:** If a player cannot follow suit, they may choose to play a trump card or discard an off-suit card.
*   **Winning a Trick:** A trick is won by the highest card played of the suit led, or, if trumps were played, the highest trump card.
*   The winner of the trick leads the next trick.

### Joker Edge Cases
*   **In Suit Contracts:** The Joker is the highest trump. It must be played if trumps are led and it is the player's only trump, or it can be played if the player cannot follow the suit led.
*   **In No Trumps:** The Joker serves as the sole trump card. Generally, a player may only use the Joker if they cannot follow the suit led. However, a player holding the Joker may nominate it as any suit and lead it at any time, even if they hold other cards in that suit.

---

## 7. Scoring

### The Calling Team (Offense)
*   If the calling team achieves their trick target, they score the point value of the bid.
*   They do not score extra points for overtricks.
*   **10-Trick Bonus:** If a team successfully takes all 10 tricks on a bid worth less than 250 points (e.g., less than 8 Clubs), their score is upgraded to exactly 250 points.
*   If the calling team fails to reach their trick target, the value of the bid is **subtracted** from their score.

### The Defending Team
*   The defending team scores **10 points** for every individual trick they win.
*   The defending team cannot push their score past **490 points**. To break 490 and win the game, a team must take control of the bidding and win a contract.
