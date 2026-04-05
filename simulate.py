import time
from engine import GameEngine
from players.random_bot import RandomBot
from players.atf_bot import ATFBot
from players.trickster_bot import TricksterBot

def simulate_games(player_types, num_games=1000):
    engine = GameEngine()
    players = [pt() for pt in player_types]
    
    team_wins = [0, 0]
    total_hands = 0
    
    start_time = time.time()
    for i in range(num_games):
        engine.team_scores = [0, 0]
        engine.dealer = i % 4
        while not engine.is_game_over():
            engine.run_hand(players)
            total_hands += 1
        
        if engine.team_scores[0] >= 500:
            team_wins[0] += 1
        elif engine.team_scores[1] >= 500:
            team_wins[1] += 1
        elif engine.team_scores[0] <= -500:
            team_wins[1] += 1
        elif engine.team_scores[1] <= -500:
            team_wins[0] += 1

        if (i + 1) % 100 == 0:
            print(f"Games played: {i+1}/{num_games}")

    end_time = time.time()
    
    player_names = [p.__class__.__name__ for p in players]
    print(f"\n--- Simulation Results ({player_names[0]}/{player_names[2]} vs {player_names[1]}/{player_names[3]}) ---")
    print(f"Total Games: {num_games}")
    print(f"Total Hands: {total_hands}")
    print(f"Average Hands per Game: {total_hands / num_games:.2f}")
    print(f"Team 0 Wins: {team_wins[0]}")
    print(f"Team 1 Wins: {team_wins[1]}")
    print(f"Execution Time: {end_time - start_time:.2f} seconds")

if __name__ == "__main__":
    num_games = 500 # Slightly fewer for speed
    print(f"Running Trickster vs Random ({num_games} games)...")
    simulate_games([TricksterBot, RandomBot, TricksterBot, RandomBot], num_games)
    print(f"\nRunning Trickster vs ATF ({num_games} games)...")
    simulate_games([TricksterBot, ATFBot, TricksterBot, ATFBot], num_games)
    print(f"\nRunning ATF vs Random ({num_games} games)...")
    simulate_games([ATFBot, RandomBot, ATFBot, RandomBot], num_games)
