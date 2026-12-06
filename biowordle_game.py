import datetime

import pandas as pd

from biowordle_theme_rankings.py import get_todays_theme, show_best_wins

WORD_LENGTH = 5
MAX_GUESSES = 6

WORDS_FILE = 'biology_wordle_words.csv'
SCORES_FILE = 'wordle_scores.csv'

BACKUP_WORDS = [
    # Cell Biology
    ['golgi', 'Cell Biology'],
    ['lysis', 'Cell Biology'],

    # Genetics and DNA
    ['genes', 'Genetics and DNA'],
    ['codon', 'Genetics and DNA'],

    # Anatomy
    ['heart', 'Anatomy'],
    ['liver', 'Anatomy'],

    # Ecology
    ['biome', 'Ecology'],
    ['niche', 'Ecology'],

    # Botany
    ['roots', 'Botany'],
    ['stems', 'Botany'],
]

SCORE_COLUMNS = ['username', 'date', 'theme', 'won', 'guesses', 'points']

# One distinct letter per color so green and gray don't look the same
KEY_LABELS = {'green': 'G', 'yellow': 'Y', 'gray': 'X'}


# DATABASE

def load_word_database():
    """Load the CSV word list or use the built-in words if it can't be opened.
    """
    try:
        word_data = pd.read_csv(WORDS_FILE)
    except FileNotFoundError:
        print('Word CSV not found. Using the built-in word list.')
        word_data = pd.DataFrame(
            BACKUP_WORDS,
            columns=['word', 'theme']
        )

    word_data['word'] = word_data['word'].astype(str).str.strip().str.lower()
    word_data['theme'] = word_data['theme'].astype(str).str.strip()

    valid_rows = []

    for i in range(len(word_data)):
        word = word_data['word'][i]

        if len(word) == WORD_LENGTH and word.isalpha():
            valid_rows.append(i)

    word_data = word_data.loc[valid_rows]
    word_data = word_data.reset_index(drop=True)

    return word_data


# GAME LOGIC 

def theme_picker():
    """Return today's theme (it changes by weekday)."""
    return get_todays_theme()


def pick_secret_word(word_data, theme):
    """Choose a random word from the theme.

    Returns the secret word and the theme it really came from, which is
    'All words' if the chosen theme had no words.
"""
    theme_words = word_data[word_data['theme'] == theme]
    theme_used = theme

    if len(theme_words) == 0:
        print('No words found for this theme. Choosing from all words.')
        theme_words = word_data
        theme_used = 'All words'

    chosen_word = theme_words.sample(1)
    secret = chosen_word['word'].values[0]

    return secret, theme_used


def score_guess(guess, secret):
    """Check letters and return green, yellow, or gray for each one."""
    feedback = ['gray'] * WORD_LENGTH
    leftover_letters = []

    # First, find letters in the correct position.
    for i in range(WORD_LENGTH):
        if guess[i] == secret[i]:
            feedback[i] = 'green'
        else:
            leftover_letters.append(secret[i])

    # Next, find correct letters in the wrong position.
    for i in range(WORD_LENGTH):
        if feedback[i] == 'gray':
            if guess[i] in leftover_letters:
                feedback[i] = 'yellow'
                leftover_letters.remove(guess[i])

    return feedback


def is_win(feedback):
    """Return True if all five letters are green."""
    for color in feedback:
        if color != 'green':
            return False

    return True


# BOARD AND INPUT 

def draw_board(guesses, feedbacks):
    """Show all six rows of the board."""
    print()

    for row in range(MAX_GUESSES):
        if row < len(guesses):
            line = ''

            for i in range(WORD_LENGTH):
                letter = guesses[row][i].upper()
                color = feedbacks[row][i].upper()
                line = line + '[' + letter + ':' + color + '] '

            print(line)
        else:
            print(' '.join(['[ _ ]'] * WORD_LENGTH))

    print()


def update_keyboard(key_status, guess, feedback):
    """Remember the best color result for each letter."""
    color_rank = {'gray': 1, 'yellow': 2, 'green': 3}

    for i in range(WORD_LENGTH):
        letter = guess[i]
        color = feedback[i]

        if letter not in key_status:
            key_status[letter] = color
        else:
            old_color = key_status[letter]

            if color_rank[color] > color_rank[old_color]:
                key_status[letter] = color


def draw_keyboard(key_status):
    """Print a simple text keyboard."""
    rows = ['qwertyuiop', 'asdfghjkl', 'zxcvbnm']

    print('Keyboard:')

    for row in rows:
        line = ''

        for letter in row:
            if letter in key_status:
                status = KEY_LABELS[key_status[letter]]
                line = line + '[' + letter.upper() + ':' + status + '] '
            else:
                line = line + '[' + letter.upper() + '] '

        print(line)

    print()


def get_valid_guess(word_data, already_guessed):
    """Keep asking until the player enters a valid biology word."""
    while True:
        guess = input('Your guess: ')
        guess = guess.strip().lower()

        if len(guess) != WORD_LENGTH:
            print('Your guess must be exactly five letters.')
        elif not guess.isalpha():
            print('Please use letters only.')
        elif guess in already_guessed:
            print('You already guessed that word.')
        elif guess not in list(word_data['word']):
            print('That word is not in the word list.')
        else:
            return guess


def show_result(won, secret, number_of_guesses):
    """Show the result."""
    if won:
        if number_of_guesses == 1:
            print('You got it in 1 guess!')
        else:
            print('You got it in', number_of_guesses, 'guesses!')
    else:
        print('Out of guesses! The word was', secret.upper())


# POINTS AND LEADERBOARD 

def calculate_points(won, number_of_guesses):
    """Give more points for solving the word in fewer guesses."""
    if not won:
        return 0

    points = (MAX_GUESSES + 1 - number_of_guesses) * 10
    return points


def load_scores():
    """Load saved scores, or create an empty table."""
    try:
        scores = pd.read_csv(SCORES_FILE)
    except FileNotFoundError:
        scores = pd.DataFrame(columns=SCORE_COLUMNS)
    return scores


def save_score(username, theme, won, number_of_guesses):
    """Save one finished game and return the points earned."""
    points = calculate_points(won, number_of_guesses)

    new_game = pd.DataFrame(
        [[username, str(datetime.date.today()), theme, won,
          number_of_guesses, points]],
        columns=SCORE_COLUMNS
    )
    old_scores = load_scores()
    all_scores = pd.concat([old_scores, new_game], ignore_index=True)
    all_scores.to_csv(SCORES_FILE, index=False)

    return points


def build_leaderboard(scores):
    """Calculate each player's games, wins, win rate, and points."""
    if len(scores) == 0:
        return pd.DataFrame()

    player_names = list(scores['username'].unique())
    leaderboard_rows = []

    for name in player_names:
        player_games = scores[scores['username'] == name]

        games = len(player_games)
        wins = 0
        points = 0
        winning_guesses = []

        for i in range(len(player_games)):
            result = str(player_games.iloc[i]['won']).lower()

            if result == 'true':
                wins = wins + 1
                winning_guesses.append(int(player_games.iloc[i]['guesses']))

            points = points + int(player_games.iloc[i]['points'])

        win_rate = wins / games * 100

        if len(winning_guesses) > 0:
            average_guesses = sum(winning_guesses) / len(winning_guesses)
        else:
            average_guesses = 0

        leaderboard_rows.append([
            name, games, wins, round(win_rate, 1),
            round(average_guesses, 2), points
        ])

    board = pd.DataFrame(
        leaderboard_rows,
        columns=['username', 'games', 'wins', 'win_rate',
                 'avg_guesses', 'points']
    )

    board = board.sort_values(
        by=['points', 'win_rate'],
        ascending=False
    )
    board = board.reset_index(drop=True)
    board.insert(0, 'rank', range(1, len(board) + 1))

    return board


def get_streaks(scores, username):
    """Count the player's current and longest streak of wins."""
    player_games = scores[scores['username'] == username]

    current_streak = 0
    best_streak = 0

    for i in range(len(player_games)):
        result = str(player_games.iloc[i]['won']).lower()

        if result == 'true':
            current_streak = current_streak + 1
        else:
            current_streak = 0

        if current_streak > best_streak:
            best_streak = current_streak

    return current_streak, best_streak


def show_leaderboard(username):
    """Print the top players and the current player's stats."""
    scores = load_scores()
    board = build_leaderboard(scores)

    print("╔═════ ∘◦ ⛧ﾐ ◦∘ ══════╗")
    print("      LEADERBOARD      ")
    print("╚═════ ∘◦ ミ⛧ ◦∘ ═════╝")

    if len(board) == 0:
        print('No games recorded yet.')
        return

    print(board.head(5).to_string(index=False))

    my_games = board[board['username'] == username]

    if len(my_games) > 0:
        rank = int(my_games.iloc[0]['rank'])
        total_players = len(board)
        current_streak, best_streak = get_streaks(scores, username)

        print('\nYour rank:', rank, 'of', total_players)
        print('Current winning streak:', current_streak)
        print('Longest winning streak:', best_streak)

    print('⊹₊˚‧︵‿₊⊱·✶·⊰₊‿︵‧˚₊⊹')


# MAIN GAME 

def play_game(word_data, username):
    """Play one round of BioWordle."""
    theme = theme_picker()
    secret, theme = pick_secret_word(word_data, theme)

    print("Theme:", theme)

    guesses = []
    feedbacks = []
    key_status = {}
    won = False

    while len(guesses) < MAX_GUESSES and not won:
        draw_board(guesses, feedbacks)
        draw_keyboard(key_status)

        guess = get_valid_guess(word_data, guesses)
        feedback = score_guess(guess, secret)

        guesses.append(guess)
        feedbacks.append(feedback)

        update_keyboard(key_status, guess, feedback)
        won = is_win(feedback)

    draw_board(guesses, feedbacks)
    show_result(won, secret, len(guesses))

    points = save_score(username, theme, won, len(guesses))
    print('Points earned:', points)

    show_leaderboard(username)
    show_best_wins()


def main():
    """Start BioWordle and ask if the player wants another round."""
    word_data = load_word_database()

    if len(word_data) == 0:
        print('There are no valid words in the word list')
        return

    username = input('Enter your username: ')
    username = username.strip().lower()
    print(f"•─────⋅☾ Welcome to BioWordle {username}! ☽⋅─────•")

    if username == '':
        username = 'guest'

    play_again = 'y'

    while play_again == 'y':
        play_game(word_data, username)

        play_again = input('Play again? (y/n): ')
        play_again = play_again.strip().lower()

    print('•─────⋅☾ Thanks for playing! ☽⋅─────•')


if __name__ == '__main__':
    main()
