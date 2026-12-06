from fastapi.testclient import TestClient

from defino.app import app

client = TestClient(app)


def test_daily_shows_word_but_not_definition():
    body = client.get("/api/puzzles/daily", params={"date": "2026-12-01"}).json()
    assert body == {"id": 0, "number": 1, "word": "rob", "partOfSpeech": "verb"}


def test_guess_names_closest_word():
    body = client.post("/api/puzzles/0/guess", json={"text": "to take something away from someone by force"}).json()
    assert body["correct"] and body["closest"]["word"] == "rob"


def test_wrong_guess_hides_definition():
    body = client.post("/api/puzzles/0/guess", json={"text": "to break a box"}).json()
    assert not body["correct"] and body["definition"] is None


def test_blank_guess_is_rejected():
    assert client.post("/api/puzzles/0/guess", json={"text": "   "}).status_code == 422


def test_reveal_gives_definition():
    assert client.post("/api/puzzles/0/reveal").json()["definition"] == "to take something away from someone by force"


def test_unknown_puzzle_is_404():
    assert client.get("/api/puzzles/9999").status_code == 404


def test_frontend_is_served_locally():
    assert "Defino" in client.get("/").text
