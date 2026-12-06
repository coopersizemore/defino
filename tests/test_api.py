from fastapi.testclient import TestClient

from defino.app import app

client = TestClient(app)


def test_daily_shows_word_but_hides_definition():
    body = client.get("/api/puzzles/daily", params={"date": "2026-12-01"}).json()
    assert body["number"] == 1
    assert body["word"] == "rob"
    assert body["partOfSpeech"] == "verb"
    assert body["slotCount"] == 5
    assert body["tokens"][0] == {"text": "to", "slot": None}
    assert body["tokens"][1] == {"text": None, "slot": 0}
    assert "definition" not in body


def test_guess_scores_each_blank():
    body = client.post("/api/puzzles/0/guess", json={"text": "to destroy a box from by force"}).json()
    assert body["slots"][4]["correct"] and body["slots"][4]["answer"] == "force"
    assert not body["slots"][0]["correct"] and body["slots"][0]["answer"] is None
    assert body["words"][0]["word"] == "destroy"


def test_blank_guess_is_rejected():
    assert client.post("/api/puzzles/0/guess", json={"text": "   "}).status_code == 422


def test_reveal_gives_definition():
    body = client.post("/api/puzzles/0/reveal").json()
    assert body["definition"] == "to take something away from someone by force"


def test_unknown_puzzle_is_404():
    assert client.get("/api/puzzles/9999").status_code == 404


def test_frontend_is_served_locally():
    assert "Defino" in client.get("/").text
