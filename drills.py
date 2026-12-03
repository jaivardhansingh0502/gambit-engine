"""Endgame drills, opening repertoire trainers, and coordinate speed drill utilities."""

import random

from puzzles import PUZZLES


ENDGAME_DRILLS = [
    {
        "id": 101,
        "category": "Endgame",
        "title": "Queen Box Mate in 1",
        "theme": "Endgame Mate",
        "difficulty": "Beginner",
        "fen": "7k/8/5K2/8/8/8/8/6Q1 w - - 0 1",
        "moves": ["g1g7"],
    },
    {
        "id": 102,
        "category": "Endgame",
        "title": "Rook Corner Mate",
        "theme": "Rook Endgame",
        "difficulty": "Beginner",
        "fen": "6k1/8/6K1/8/8/8/8/R7 w - - 0 1",
        "moves": ["a1a8"],
    },
    {
        "id": 103,
        "category": "Endgame",
        "title": "Promotion With Check!",
        "theme": "Pawn Promotion",
        "difficulty": "Beginner",
        "fen": "6k1/4P3/5K2/8/8/8/8/8 w - - 0 1",
        "moves": ["e7e8q"],
    },
    {
        "id": 104,
        "category": "Endgame",
        "title": "Two Rooks Ladder Mate",
        "theme": "Ladder Finish",
        "difficulty": "Beginner",
        "fen": "4k3/8/8/8/8/8/R7/1R2K3 w - - 0 1",
        "moves": ["a2a8"],
    },
    {
        "id": 105,
        "category": "Endgame",
        "title": "Bishop & Knight Corner Mate",
        "theme": "B+N Mate",
        "difficulty": "Advanced",
        "fen": "7k/8/5K2/8/5N2/5B2/8/8 w - - 0 1",
        "moves": ["f4g6", "h8g8", "f3d5"],
    },
    {
        "id": 106,
        "category": "Endgame",
        "title": "Queen Coordinate Mate",
        "theme": "Queen Endgame",
        "difficulty": "Intermediate",
        "fen": "6k1/Q7/5K2/8/8/8/8/8 w - - 0 1",
        "moves": ["a7g7"],
    },
]

OPENING_DRILLS = [
    {
        "id": 201,
        "category": "Opening",
        "title": "Italian Game: Giuoco Piano",
        "theme": "1.e4 e5 2.Nf3 Nc6 3.Bc4 Bc5",
        "difficulty": "White Repertoire",
        "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
        "moves": ["f1c4", "f8c5", "c2c3"],
    },
    {
        "id": 202,
        "category": "Opening",
        "title": "Ruy Lopez: Spanish Setup",
        "theme": "3.Bb5 a6 4.Ba4",
        "difficulty": "White Repertoire",
        "fen": "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
        "moves": ["f1b5", "a7a6", "b5a4"],
    },
    {
        "id": 203,
        "category": "Opening",
        "title": "Queen's Gambit",
        "theme": "1.d4 d5 2.c4 e6 3.Nc3",
        "difficulty": "White Repertoire",
        "fen": "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w KQkq - 0 2",
        "moves": ["c2c4", "e7e6", "b1c3"],
    },
    {
        "id": 204,
        "category": "Opening",
        "title": "Sicilian Defense: Najdorf Setup",
        "theme": "2.Nf3 d6 3.d4 cxd4 4.Nxd4 Nf6",
        "difficulty": "Black Repertoire",
        "fen": "rnbqkbnr/pp1ppppp/8/2p5/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq - 1 2",
        "moves": ["d7d6", "d2d4", "c5d4", "f3d4", "g8f6"],
    },
    {
        "id": 205,
        "category": "Opening",
        "title": "French Defense: Advance Counter",
        "theme": "3.e5 c5 4.c3 Nc6",
        "difficulty": "Black Repertoire",
        "fen": "rnbqkbnr/ppp2ppp/4p3/3pP3/3P4/8/PPP2PPP/RNBQKBNR b KQkq - 0 3",
        "moves": ["c7c5", "c2c3", "b8c6"],
    },
    {
        "id": 206,
        "category": "Opening",
        "title": "London System Development",
        "theme": "1.d4 d5 2.Bf4",
        "difficulty": "White Repertoire",
        "fen": "rnbqkbnr/ppp1pppp/8/3p4/3P4/8/PPP1PPPP/RNBQKBNR w KQkq - 0 2",
        "moves": ["c1f4", "g8f6", "e2e3"],
    },
]

TRAINING_PACKS = {
    "Tactics": PUZZLES,
    "Endgames": ENDGAME_DRILLS,
    "Openings": OPENING_DRILLS,
}

_DIFF_ORDER = {"Easy": 0, "Beginner": 0, "Intermediate": 1, "Medium": 1, "Advanced": 2, "Hard": 2}


def get_puzzle_rush_deck(rng=None):
    """Return puzzles + endgame tactics sorted from Easy to Hard (shuffled per tier if rng is provided)."""
    pool = list(PUZZLES) + list(ENDGAME_DRILLS)
    buckets = {0: [], 1: [], 2: []}
    for item in pool:
        buckets[_DIFF_ORDER.get(item.get("difficulty", "Medium"), 1)].append(item)
    deck = []
    for k in (0, 1, 2):
        part = list(buckets[k])
        if rng is not None:
            rng.shuffle(part)
        deck.extend(part)
    return deck


def get_training_deck(category="Tactics"):
    """Return drill/puzzle list for Tactics, Endgames, Openings, Puzzle Rush, Survival, or All."""
    if category in ("Puzzle Rush", "Survival"):
        return get_puzzle_rush_deck()
    if category == "All":
        return list(PUZZLES) + list(ENDGAME_DRILLS) + list(OPENING_DRILLS)
    return list(TRAINING_PACKS.get(category, PUZZLES))


def generate_coord_target(prev_square=None, rng=None):
    """Return a random chessboard square notation like 'e4', avoiding immediate repeats."""
    generator = rng or random
    while True:
        sq = f"{chr(ord('a') + generator.randint(0, 7))}{generator.randint(1, 8)}"
        if sq != prev_square:
            return sq
