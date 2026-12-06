from datetime import date

import pytest

from defino import game
from defino.embed import Embedder
from defino.matching import stem, word_stems
from defino.puzzles import Puzzle, load
from defino.reverse import ReverseDictionary

PROCRASTINATE = Puzzle(0, "procrastinate", "verb", "to delay doing something that should be done")
ROB = Puzzle(1, "rob", "verb", "to take something away from someone by force")


@pytest.fixture(scope="module")
def dictionary():
    return ReverseDictionary()


@pytest.fixture(scope="module")
def g(dictionary):
    return game.Game(dictionary, Embedder())


def test_stems_match_inflections():
    assert stem("forcing") == stem("force") == stem("forced")
    assert stem("parties") == stem("party")
    assert word_stems("To take things") == {"to", stem("take"), stem("things")}


def test_good_definition_wins(g):
    result = g.evaluate(ROB, "to take something away from someone by force")
    assert result["correct"]
    assert result["closest"]["word"] == "rob"
    assert result["rank"] == 1
    assert result["definition"] == ROB.definition


def test_vague_definition_names_another_word(g):
    result = g.evaluate(PROCRASTINATE, "to waste time")
    assert not result["correct"]
    assert result["closest"]["word"] != "procrastinate"
    assert result["closest"]["definition"]  # the sense that matched
    assert 1 < result["rank"] <= result["outOf"]
    assert result["definition"] is None


def test_words_in_the_guess_cannot_be_the_answer(g):
    result = g.evaluate(Puzzle(0, "vanish", "verb", "x"), "to disappear")
    assert result["closest"]["word"] != "disappear"


def test_using_the_word_itself_is_refused(g):
    assert g.evaluate(PROCRASTINATE, "when you procrastinating") == {"usedWord": True}


def test_answers_match_part_of_speech(g, dictionary):
    word = g.evaluate(Puzzle(0, "brave", "adjective", "x"), "not afraid of danger")["closest"]["word"]
    assert dictionary.find(word, "adjective") is not None


def test_daily_advances_once_per_day():
    assert game.daily_number(date(2026, 12, 3)) == 3
    assert game.daily_number(date(2020, 1, 1)) == 1
    assert game.daily(load(), 1).word == "rob"


def test_every_puzzle_word_is_in_the_dictionary(dictionary):
    for p in load():
        assert dictionary.find(p.word, p.part_of_speech) is not None, f"{p.word} ({p.part_of_speech})"
