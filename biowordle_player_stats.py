"""Game validation, stats, tests"""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Establishes the parameters expected of the game
WORD_LENGTH = 5
MAX_GUESSES = 6
THEMES = ['Cell Biology', 'Genetics and DNA', 'Anatomy', 'Ecology', 'Botany']
WORDS_FILE = 'biology_wordle_words.csv'
SCORES_FILE = 'wordle_scores.csv'
SCORE_COLUMNS = ['username', 'date', 'theme', 'won', 'guesses', 'points']
FEEDBACK_COLORS = {'green', 'yellow', 'gray'}


# ---------------------
# Block 1- validation
# ---------------------


def validate_word_dataframe(word_df, expected_length=WORD_LENGTH,
                            valid_themes=THEMES):
    """Clean and validate dataframe."""
    if not isinstance(word_df, pd.DataFrame):
        raise TypeError('word_df must be a pandas DataFrame.')

    # Establishes the required_columns variable
    # Dataset needs word, theme, definition to function
    # If dataset lacks any of these- ValueError with message
    # message- Missing required columns and what column is missing
    required_columns = {'word', 'theme', 'definition'}
    if not required_columns.issubset(set(word_df.columns)):
        missing = sorted(required_columns - set(word_df.columns))
        raise ValueError(f'Missing required column(s): {missing}')

    # Establishes clean_df as a new clean copy of dataset
    # If row missing any three columns- removed
    # Words that pass previous test- implemented in new copy of dataset
    # Converts text to string, removes spaces, lowercases words
    clean_df = word_df.dropna(subset=['word', 'theme', 'definition']).copy()
    clean_df['word'] = clean_df['word'].astype(str).str.strip().str.lower()
    clean_df['theme'] = clean_df['theme'].astype(str).str.strip()
    clean_df['definition'] = clean_df['definition'].astype(str).str.strip()

    # valid_rows verifies following parameters:
    # Checks that words match length
    # Words have a definition, fall under a theme
    # Words are alphabetical only
    # Removes duplicate words from the dataframe
    # Renumbers dataframe based on remaining words
    valid_rows = (
        (clean_df['word'].str.len() == expected_length)
        & clean_df['word'].str.isalpha()
        & clean_df['theme'].isin(valid_themes)
        & (clean_df['definition'].str.len() > 0)
    )
    clean_df = clean_df[valid_rows].drop_duplicates(subset='word')
    clean_df = clean_df.reset_index(drop=True)

    # missing_themes checks if any column (theme) has zero words
    # If column contains zero words: ValueError with message
    missing_themes = set(valid_themes) - set(clean_df['theme'].unique())
    if missing_themes:
        raise ValueError(
            f'No valid words found for theme(s): {sorted(missing_themes)}'
        )

    # dropped_rows informs user how many words were removed
    # if rows were dropped: informs user
    dropped_rows = len(word_df) - len(clean_df)
    if dropped_rows > 0:
        print(f'Notice: Removed {dropped_rows} invalid or duplicate row(s).')

    return clean_df


def load_validated_words(filepath=WORDS_FILE, expected_length=WORD_LENGTH,
                         valid_themes=THEMES):
    """Loads CSV, returns validated word dataframe."""
    try:
        raw_df = pd.read_csv(filepath)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        print(f"Error: Could not load '{filepath}'. "
              "Check that the file exists and is not empty.")
        return None
    else:
        return validate_word_dataframe(raw_df, expected_length, valid_themes)


def summarize_database(word_df):
    """Returns dictionary counting words in each theme."""
    return word_df['theme'].value_counts().to_dict()


# -----------------------------
# Block 2- User validation
# -----------------------------


def prompt_until_valid(prompt_text, validator):
    """Prompts user to write something valid until they do."""
    # If the player deviates: 'Invalid input' message
    while True:
        try:
            return validator(input(prompt_text))
        except ValueError as err:
            print(f'Invalid input: {err}')


def validate_username(name):
    """Confirms username is a string; if blank- username is guest."""
    if not isinstance(name, str):
        raise TypeError('Username must be a string.')

    cleaned_name = name.strip().lower()
    if not cleaned_name:
        return 'guest'
    if ',' in cleaned_name:
        raise ValueError('Username cannot contain commas.')
    return cleaned_name


def get_valid_username():
    """Asks player to type username."""
    return prompt_until_valid('Enter your username: ', validate_username)


def validate_guess(guess, expected_length=WORD_LENGTH, previous_guesses=None,
                   valid_words=None):
    """Checks that input parameters constitute a guess."""
    if not isinstance(guess, str):
        raise TypeError('Guess must be a string.')

    cleaned_guess = guess.strip().lower()
    if len(cleaned_guess) != expected_length:
        raise ValueError(f'Guess must be {expected_length} letters long '
                         f'(got {len(cleaned_guess)}).')
    if not cleaned_guess.isalpha():
        raise ValueError('Guess must contain letters only (A-Z).')
    if previous_guesses is not None and cleaned_guess in previous_guesses:
        raise ValueError(f"You already guessed '{cleaned_guess}'.")
    if valid_words is not None and cleaned_guess not in valid_words:
        raise ValueError(f"'{cleaned_guess}' is not in the biology word list.")
    return cleaned_guess


def prompt_for_guess(attempt_number, previous_guesses,
                     max_guesses=MAX_GUESSES, expected_length=WORD_LENGTH,
                     valid_words=None):
    """Prompts a user to guess and returns a valid guess to Python."""
    def validator(raw_guess):
        return validate_guess(raw_guess, expected_length, previous_guesses,
                              valid_words)

    return prompt_until_valid(f'Guess {attempt_number}/{max_guesses}: ',
                              validator)


def format_feedback(guess, feedback):
    """Formats each letter in a guess to one of the three colors."""
    if len(guess) != len(feedback):
        raise ValueError('Guess and feedback must have the same length.')
    if not set(feedback).issubset(FEEDBACK_COLORS):
        bad_colors = sorted(set(feedback) - FEEDBACK_COLORS)
        raise ValueError(f'Invalid feedback color(s): {bad_colors}')

    tiles = []
    for letter, color in zip(guess, feedback):
        tiles.append('[' + letter.upper() + ':' + color.upper() + ']')
    return ' '.join(tiles)


# ---------------------------
# Block 3- Player Statistics
# ---------------------------


def read_scores_safely(filepath=SCORES_FILE):
    """Returns score dataframe. If file error: returns empty one."""
    try:
        return pd.read_csv(filepath)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame(columns=SCORE_COLUMNS)


def safe_mean(values):
    """Calculates mean based on values. Returns np.nan if invalid."""
    try:
        series = pd.Series(values)
        return np.nan if series.empty else float(series.mean())
    except TypeError:
        return np.nan


def calculate_streaks(won_flags):
    """Calculates current and maximum consecutive wins."""
    current_streak = 0
    max_streak = 0
    for did_win in won_flags:
        current_streak = current_streak + 1 if did_win else 0
        max_streak = max(max_streak, current_streak)
    return current_streak, max_streak


def calculate_player_stats(scores_df, username, max_guesses=MAX_GUESSES):
    """Computes and provides player statistics."""
    cleaned_name = validate_username(username)
    distribution = {guess_num: 0 for guess_num in range(1, max_guesses + 1)}

    # Filters scores table to relevant player's stats.
    # If dataframe of player scores empty: dataframe remains empty.
    # Otherwise: Cleans username column and keeps matching rows.
    if scores_df.empty:
        player_rows = scores_df
    else:
        names = scores_df['username'].astype(str).str.strip().str.lower()
        player_rows = scores_df[names == cleaned_name]

    games_played = len(player_rows)
    if games_played == 0:
        return {
            'games_played': 0, 'games_won': 0, 'win_rate': 0.0,
            'current_streak': 0, 'max_streak': 0,
            'avg_guesses': np.nan, 'total_points': 0,
            'guess_distribution': distribution,
        }

    # won_text changes won column to lowercase
    # Universalizes True so there is consistency in code
    # winning_guesses grabs the guess counts from winning rounds
    # games_won sums all true values
    # False values equal zero
    # calculate_streaks compares current and highest win streaks
    won_text = player_rows['won'].astype(str).str.strip().str.lower()
    won_flags = won_text == 'true'
    winning_guesses = player_rows.loc[won_flags, 'guesses']
    games_won = int(won_flags.sum())
    current_streak, max_streak = calculate_streaks(won_flags)

    # win_counts converts winning guesses into a numerical value
    # Non-numerical values converted to NaN, dropped
    win_counts = pd.to_numeric(winning_guesses, errors='coerce').dropna()
    for guess_count in win_counts.astype(int):
        if guess_count in distribution:
            distribution[guess_count] += 1

    # total_points starts at zero in case old score has zero points
    # If points are present: entries converted to numbers
    # Missing/invalid values replaced with 0
    total_points = 0
    if 'points' in player_rows.columns:
        points = pd.to_numeric(player_rows['points'], errors='coerce')
        total_points = int(points.fillna(0).sum())

    return {
        'games_played': games_played,
        'games_won': games_won,
        'win_rate': (games_won / games_played) * 100,
        'current_streak': current_streak,
        'max_streak': max_streak,
        'avg_guesses': safe_mean(winning_guesses) if games_won > 0 else np.nan,
        'total_points': total_points,
        'guess_distribution': distribution,
    }


def display_player_stats(username, score_file=SCORES_FILE):
    """Loads, prints, and returns a user's saved scores."""
    stats = calculate_player_stats(read_scores_safely(score_file), username)
    if np.isnan(stats['avg_guesses']):
        avg_text = 'N/A'
    else:
        avg_text = f"{stats['avg_guesses']:.2f}"

    print(f'\n--- Stats for {username} ---')
    print(f"Games Played:   {stats['games_played']}")
    print(f"Games Won:      {stats['games_won']} ({stats['win_rate']:.1f}%)")
    print(f"Current Streak: {stats['current_streak']} "
          f"(Max: {stats['max_streak']})")
    print(f'Avg Guesses:    {avg_text}')
    print(f"Total Points:   {stats['total_points']}")
    return stats


def plot_guess_distribution(stats, username):
    """Plots player guesses per win."""
    if stats['games_won'] == 0:
        print('No wins yet to plot guess distribution.')
        return

    guess_numbers = list(stats['guess_distribution'].keys())
    win_counts = list(stats['guess_distribution'].values())

    # 6" wide by 4" tall plot
    # X axis- number of guesses; Y axis- number of wins
    # Graph ticks separated accordingly to axis
    plt.figure(figsize=(6, 4))
    plt.bar(guess_numbers, win_counts, color='#6DA34D', edgecolor='black')
    plt.xticks(guess_numbers)
    plt.yticks(range(0, max(win_counts) + 2))
    plt.xlabel('Guesses Needed to Win')
    plt.ylabel('Number of Wins')
    plt.title(f'Guess Distribution for {username}')
    plt.tight_layout()
    plt.show()


# ----------------------------------
# Block 4- Testing and Verification
# ----------------------------------


def assert_raises(error_type, func, *args, **kwargs):
    """Asserts if func raises error_type; fails if no error."""
    try:
        func(*args, **kwargs)
    except error_type:
        return
    raise AssertionError(
        f'Expected {error_type.__name__} for {func.__name__}.')


def run_unit_tests():
    """Tests word validation, inputs, formatting, safe_mean, stats."""
    # Tests the functions validate_word_dataframe, summarize_database
    # Cleans spaces, drops duplicates, short words, digits
    # Handles missing files, missing required columns
    mock_words = pd.DataFrame([
        {'word': ' Cells ', 'theme': 'Cell Biology',
         'definition': 'Basic unit of life'},
        {'word': 'genes', 'theme': 'Genetics and DNA',
         'definition': 'Units of heredity'},
        {'word': 'heart', 'theme': 'Anatomy', 'definition': 'Pumps blood'},
        {'word': 'biome', 'theme': 'Ecology',
         'definition': 'Major ecosystem'},
        {'word': 'xylem', 'theme': 'Botany',
         'definition': 'Water-transport tissue'},
        {'word': 'cells', 'theme': 'Cell Biology', 'definition': 'Duplicate'},
        {'word': 'dna', 'theme': 'Genetics and DNA',
         'definition': 'Too short'},
        {'word': 'cel1s', 'theme': 'Cell Biology',
         'definition': 'Contains digit'},
    ])
    clean_words = validate_word_dataframe(mock_words)
    assert len(clean_words) == 5
    assert summarize_database(clean_words)['Botany'] == 1
    assert load_validated_words('missing_file.csv') is None
    assert_raises(ValueError, validate_word_dataframe,
                  pd.DataFrame([{'word': 'cells'}]))

# Tests valid single-row dataframe with word, theme, and definition.
    with_definition = pd.DataFrame([{
        'word': 'genes',
        'theme': 'Genetics and DNA',
        'definition': 'Units of heredity',
    }])
    assert len(validate_word_dataframe(
        with_definition, valid_themes=['Genetics and DNA'])) == 1
  
    # Checks validate_guess cleans whitespace and casing
    # Raises ValueError for bad length/character/duplicates
    # Raises TypeError for non-strings
    assert validate_guess('  BiOmE ') == 'biome'
    for bad_guess in ['', 'rna', 'mitosis', 'gen3s', 'ge!ne']:
        assert_raises(ValueError, validate_guess, bad_guess)
    assert_raises(TypeError, validate_guess, 12345)
    assert_raises(ValueError, validate_guess, 'biome',
                  previous_guesses=['biome'])
    assert_raises(ValueError, validate_username, 'alex,smith')
    assert validate_username('   ') == 'guest'
    assert validate_username('  Alex ') == 'alex'

    # Checks format_feedback produces right display string
    # Checks safe_mean returns np.nan for invalid values
    expected_row = '[C:GREEN] [E:YELLOW] [L:GRAY] [L:GREEN] [S:GRAY]'
    shown = format_feedback('cells',
                            ['green', 'yellow', 'gray', 'green', 'gray'])
    assert shown == expected_row
    assert np.isnan(safe_mean([1, 2, 'bad', 4]))

    # Builds a mock dataframe for a user (me :3)
    mock_scores = pd.DataFrame([
        {'username': 'shahin', 'date': '2026-12-01', 'theme': 'Anatomy',
         'won': True, 'guesses': 2, 'points': 50},
        {'username': 'shahin', 'date': '2026-12-02', 'theme': 'Ecology',
         'won': True, 'guesses': 4, 'points': 30},
        {'username': 'shahin', 'date': '2026-12-03', 'theme': 'Botany',
         'won': False, 'guesses': 6, 'points': 0},
        {'username': 'shahin', 'date': '2026-12-04', 'theme': 'Cell Biology',
         'won': True, 'guesses': 3, 'points': 40},
    ])
    stats = calculate_player_stats(mock_scores, 'Shahin')
    assert stats['games_played'] == 4 and stats['games_won'] == 3
    assert stats['win_rate'] == 75.0 and stats['avg_guesses'] == 3.0
    assert stats['max_streak'] == 2 and stats['current_streak'] == 1
    assert stats['total_points'] == 120

    print('All unit tests passed!')


def verify_wordbank_csv(filepath=WORDS_FILE, expected_count=500):
    """Loads and validates wordbank CSV."""
    word_df = load_validated_words(filepath)

    assert word_df is not None, 'CSV failed to load.'
    assert len(word_df) == expected_count, (
        f'Expected {expected_count} words, got {len(word_df)}.')
    print(summarize_database(word_df))
    return word_df


if __name__ == '__main__':
    run_unit_tests()
    verify_wordbank_csv()
