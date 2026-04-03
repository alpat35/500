# 500 Card Game Implementation

This repository provides a complete implementation of the card game 500, featuring a robust game engine and a sophisticated strategy-driven bot.

## Project Goal
The primary objective is to implement the 500 card game with a strict separation between **game logic** and **strategic decision-making**. The engine ensures that players only receive the information they are legally allowed to see, preventing any possibility of "cheating" through state-sharing.

## Core Architecture
- **`engine.py`**: The central game engine. It manages the 43-card deck, bidding phases, trick-taking, and scoring. It communicates with players via `Observation` objects, ensuring perfect information hiding.
- **`players/`**: Contains the player interface and bot implementations.
    - `base.py`: The abstract base class for all players.
    - `random_bot.py`: A simple bot that picks moves randomly from legal options.
    - `atf_bot.py`: A high-performance bot implementing the ATF (Aces, Trumps, Finesse) strategy.
- **`simulate.py`**: A utility script to run batch simulations and compare the performance of different strategies.

## Game Rules
The implementation follows the traditional rules of 500, including:
- 43-card deck (including a Joker).
- Special card rankings (Right and Left Bowers).
- Complex bidding sequences including Misere and Open Misere.
- Scoring rules like the "490 rule" and 10-trick bonuses.

See [GAME_RULES.md](GAME_RULES.md) for the full specification.

## ATF Strategy
The `ATFBot` uses a communication-heavy bidding system to locate key cards (Aces and the Joker) across the table before a card is even played. It manages the kitty to optimize trick-taking and employs tactical gameplay such as trump-drawing and positional finessing.

See [ATF_STRATEGY.md](ATF_STRATEGY.md) for the strategic implementation guide.
