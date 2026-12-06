import pytest

from defino.matching import matches


@pytest.mark.parametrize("guess,answer", [
    ("force", "force"), ("Force", "force"), ("forced", "force"), ("forcing", "force"), ("forces", "force"),
    ("take", "take"), ("taking", "take"), ("takes", "take"), ("stopped", "stop"), ("parties", "party"),
    ("person's", "person"), ("'away'", "away"),
])
def test_matches_inflections(guess, answer):
    assert matches(guess, answer)


@pytest.mark.parametrize("guess,answer", [("power", "force"), ("tale", "take"), ("", "take"), ("box", "something")])
def test_rejects_different_words(guess, answer):
    assert not matches(guess, answer)
