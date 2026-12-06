import datetime
import os

import pandas as pd

THEMES = ['Cell Biology', 'Genetics and DNA', 'Anatomy', 'Ecology', 'Botany']
SCORE_FILE = 'wordle_scores.csv'


def get_todays_theme():
    """Pick the theme of the day.

    Monday = 0 ... Sunday = 6, and the 5 themes loop around so every
    day of the week has one.
    """
    day = datetime.date.today().weekday()
    return THEMES[day % len(THEMES)]


def save_result(name, theme, won, guesses_used):
    """Add one row for this game to the scores file."""
    row = pd.DataFrame([{
        'name': name,
        'date': str(datetime.date.today()),
        'theme': theme,
        'won': won,
        'guesses': guesses_used,
    }])
    # Only write the column headers if the file doesn't exist yet
    row.to_csv(SCORE_FILE, mode='a', header=not os.path.exists(SCORE_FILE),
               index=False)


def load_results():
    """Read all saved games (empty table if nobody has played yet)."""
    if not os.path.exists(SCORE_FILE):
         return pd.DataFrame(
            columns=['username', 'date', 'theme', 'won', 'guesses', 'points'])
    return pd.read_csv(SCORE_FILE)


def show_best_wins():
    """Rank players by their best win (fewest guesses) and print the top 5."""
    scores = load_results()
    wins = scores[scores['won']]  # only games that were won

    if wins.empty:
        print('\nNo winners yet - be the first!')
        return

    # Fewest guesses first; keep only each player's best game
    best = wins.sort_values('guesses', kind='stable').drop_duplicates('username')
    best = best.head(5)  # show the top 5

    print('\n--- Best Wins ---')
    print(f'{"Rank":<6}{"Name":<12}{"Theme":<18}{"Guesses":<8}')
    for rank, (_, row) in enumerate(best.iterrows(), start=1):
        print(f'{rank:<6}{row["username"]:<12}{row["theme"]:<18}'
              f'{row["guesses"]:<8}')
