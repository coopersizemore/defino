from datetime import date

import pytest

from defino import game
from defino.puzzles import Puzzle, load
from defino.vectors import WordVectors

ROB = Puzzle.of(0, "rob", "verb", "to take something away from someone by force")


@pytest.fixture(scope="module")
def vectors():
    return WordVectors()


@pytest.fixture(scope="module")
def scorer(vectors):
    return game.Scorer(vectors)


def test_tokenizes_filler_and_blanks():
    assert ROB.answers == ("take", "something", "away", "someone", "force")
    assert [t.hidden for t in ROB.tokens] == [False, True, True, True, False, True, False, True]


def test_keeps_punctuation_visible():
    p = Puzzle.of(0, "x", "noun", "lava, gas and ash")
    assert [t.text for t in p.tokens] == ["lava", ",", "gas", "and", "ash"]
    assert p.answers == ("lava", "gas", "ash")


def test_content_words_drop_filler_and_duplicates():
    assert game.content_words("To destroy a box, from by POWER and power") == ["destroy", "box", "power"]


def test_exact_words_solve_blanks_in_any_order(scorer):
    slots = scorer.evaluate(ROB, "by force they take it")["slots"]
    assert slots[0]["correct"] and slots[0]["answer"] == "take"
    assert slots[4]["correct"] and slots[4]["similarity"] == 100
    assert not slots[1]["correct"] and slots[1]["answer"] is None


def test_exact_answers_dont_count_for_other_blanks(scorer):
    slots = scorer.evaluate(ROB, "away")["slots"]
    assert slots[2]["correct"]
    assert slots[0]["closest"] is None  # "away" is near "take", but it's already blank 3's word


def test_inflections_count_as_the_word(scorer):
    assert scorer.evaluate(ROB, "forcing")["slots"][4]["correct"]


def test_closest_word_wins_each_blank(scorer):
    force = scorer.evaluate(ROB, "to destroy a box from by power")["slots"][4]
    assert force["closest"] == "power"
    assert not force["correct"]
    assert 1 <= force["similarity"] <= 99
    assert force["answer"] is None


def test_related_words_score_higher_than_unrelated(scorer):
    assert scorer.similarity("power", "force") > scorer.similarity("banana", "force")
    assert scorer.similarity("grab", "take") > scorer.similarity("purple", "take")
    assert scorer.similarity("ocean", "sea") > 50


def test_near_words_get_a_rank(scorer):
    sea = scorer.evaluate(Puzzle.of(0, "x", "noun", "the sea"), "ocean")["slots"][0]
    assert sea["rank"] is not None and sea["rank"] < 50


def test_unknown_words_are_reported_and_ignored(scorer):
    result = scorer.evaluate(ROB, "qwzxv")
    assert result["words"][0] == {"word": "qwzxv", "known": False, "slot": None, "similarity": 0}
    assert all(s["closest"] is None for s in result["slots"])


def test_daily_advances_once_per_day():
    puzzles = load()
    assert game.daily_number(date(2026, 12, 3)) == 3
    assert game.daily_number(date(2020, 1, 1)) == 1
    assert game.daily(puzzles, 1).word == "rob"


def test_every_blank_has_a_vector(vectors):
    for puzzle in load():
        for answer in puzzle.answers:
            assert vectors.knows(answer), f"no vector for '{answer}' (run scripts/build_vectors.py)"
