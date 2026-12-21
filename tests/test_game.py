from datetime import date

import pytest

from defino import game
from defino.embed import Embedder
from defino.matching import stem, word_stems
from defino.puzzles import MODES, Puzzle, all_puzzles, load
from defino.reverse import ReverseDictionary

PROCRASTINATE = Puzzle("hard-0", "hard", "procrastinate", "verb", "to delay doing something that should be done")
ROB = Puzzle("easy-0", "easy", "rob", "verb", "to take something away from someone by force")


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


MUNDANE = Puzzle("hard-1", "hard", "mundane", "adjective", "dull and ordinary, lacking interest or excitement")


def test_closeness_scale():
    assert game.closeness(game.WIN) == 100 and game.closeness(1.0) == 100
    assert game.closeness(game.FLOOR) == 0 and game.closeness(0.0) == 0
    assert 0 < game.closeness((game.WIN + game.FLOOR) / 2) < 100


def test_good_definition_wins(g):
    result = g.evaluate(ROB, "to take something away from someone by force")
    assert result["correct"]
    assert result["score"] == 100
    assert result["definition"] == ROB.definition


def test_definition_that_fits_a_near_synonym_still_wins(g):
    # Fits commonplace and everyday as well as mundane; that mustn't count against it.
    result = g.evaluate(MUNDANE, "dull and ordinary")
    assert result["correct"]
    assert result["closest"]["word"] != "mundane"  # the hint is always another word


def test_vague_definition_gets_close_but_not_correct(g):
    result = g.evaluate(PROCRASTINATE, "to waste time")
    assert not result["correct"]
    assert 30 <= result["score"] < 100
    assert result["closest"]["word"] != "procrastinate"
    assert result["closest"]["definition"]  # the sense that matched
    assert result["definition"] is None


def test_unrelated_definition_is_cold(g):
    assert g.evaluate(ROB, "a yellow fruit")["score"] < 30


def test_lone_synonym_cannot_win(g):
    result = g.evaluate(PROCRASTINATE, "to postpone")
    assert not result["correct"] and result["tooShort"] and result["score"] == 99
    assert g.evaluate(PROCRASTINATE, "to postpone things you should do")["correct"]


def test_content_words_ignore_filler():
    assert game.content_words("to take something") == ["take"]
    assert game.content_words("having courage") == ["having", "courage"]


def test_words_in_the_guess_cannot_be_the_answer(g):
    result = g.evaluate(Puzzle("t", "easy", "vanish", "verb", "x"), "to disappear")
    assert result["closest"]["word"] != "disappear"


def test_using_the_word_itself_is_refused(g):
    assert g.evaluate(PROCRASTINATE, "when you procrastinating") == {"usedWord": True}


def test_answers_match_part_of_speech(g, dictionary):
    word = g.evaluate(Puzzle("t", "easy", "brave", "adjective", "x"), "not afraid of danger")["closest"]["word"]
    assert dictionary.find(word, "adjective") is not None


def test_daily_advances_once_per_day():
    assert game.daily_number(date(2026, 12, 3)) == 3
    assert game.daily_number(date(2020, 1, 1)) == 1
    assert game.daily(load()["easy"], 1).word == "rob"


def test_each_mode_has_its_own_puzzles():
    puzzles = load()
    assert set(puzzles) == set(MODES)
    words = {m: {p.word for p in ps} for m, ps in puzzles.items()}
    assert not words["easy"] & words["hard"]
    for m, ps in puzzles.items():
        assert len(ps) >= 100
        assert len(words[m]) == len(ps), f"duplicate word in {m}"
        assert all(p.id == f"{m}-{i}" for i, p in enumerate(ps))


def test_every_puzzle_word_is_in_the_dictionary(dictionary):
    for p in all_puzzles():
        assert dictionary.find(p.word, p.part_of_speech) is not None, f"{p.word} ({p.part_of_speech})"


def test_every_puzzle_has_a_hint_without_its_word():
    for p in all_puzzles():
        hs = game.hints(p)
        assert hs, f"{p.id} {p.word} has no usable hint"
        assert all(stem(p.word) not in word_stems(h) for h in hs)


def test_hints_that_use_the_word_are_dropped():
    lie = Puzzle("t", "easy", "lie", "verb", "x", ("tell a lie", "fib"))
    assert game.hints(lie) == ["fib"]
