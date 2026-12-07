"""Daily theme selection and best-win rankings."""

import datetime
import os

import pandas as pd

THEMES = ['Cell Biology', 'Genetics and DNA', 'Anatomy', 'Ecology', 'Botany']
SCORE_FILE = 'wordle_scores.csv'
SCORE_COLUMNS = ['username', 'date', 'theme', 'won', 'guesses', 'points']


def get_todays_theme():
    """Pick the theme of the day.

    Monday = 0 ... Sunday = 6, and the 5 themes loop around so every
    day of the week has one.
    """
    day = datetime.date.today().weekday()
    return THEMES[day % len(THEMES)]


def save_result(username, theme, won, guesses_used, points=0):
    """Add one row for this game to the scores file."""
    row = pd.DataFrame([{
        'username': username,
        'date': str(datetime.date.today()),
        'theme': theme,
        'won': won,
        'guesses': guesses_used,
        'points': points,
    }])
    # Only write the column headers if the file doesn't exist yet
    row.to_csv(SCORE_FILE, mode='a', header=not os.path.exists(SCORE_FILE),
               index=False)


def load_results():
    """Read all saved games (empty table if nobody has played yet)."""
    if not os.path.exists(SCORE_FILE):
        return pd.DataFrame(columns=SCORE_COLUMNS)
    return pd.read_csv(SCORE_FILE)


def show_best_wins():
    """Rank players by their best win (fewest guesses) and print the top 5."""
    scores = load_results()
    won_mask = scores['won'].astype(str).str.strip().str.lower() == 'true'
    wins = scores[won_mask]

    if wins.empty:
        print('\nNo winners yet - be the first!')
        return

    # Fewest guesses first; keep only each player's best game
    best = wins.sort_values('guesses', kind='stable')
    best = best.drop_duplicates('username').head(5)

    print('\n--- Best Wins ---')
    print(f'{"Rank":<6}{"Name":<12}{"Theme":<18}{"Guesses":<8}')
    for rank, (_, row) in enumerate(best.iterrows(), start=1):
        print(f'{rank:<6}{row["username"]:<12}{row["theme"]:<18}'
              f'{row["guesses"]:<8}')
