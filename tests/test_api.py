from fastapi.testclient import TestClient

from defino.app import app

client = TestClient(app)


def test_daily_shows_word_but_not_definition():
    body = client.get("/api/puzzles/daily", params={"date": "2026-12-01"}).json()
    assert body == {"id": "easy-0", "mode": "easy", "number": 1, "word": "rob", "partOfSpeech": "verb"}


def test_hard_mode_has_its_own_daily():
    easy = client.get("/api/puzzles/daily", params={"mode": "easy", "date": "2026-12-07"}).json()
    hard = client.get("/api/puzzles/daily", params={"mode": "hard", "date": "2026-12-07"}).json()
    assert easy["number"] == hard["number"] == 7
    assert hard["mode"] == "hard" and hard["id"].startswith("hard-") and hard["word"] != easy["word"]


def test_random_stays_in_mode():
    for _ in range(5):
        assert client.get("/api/puzzles/random", params={"mode": "hard"}).json()["mode"] == "hard"
    assert client.get("/api/puzzles/random", params={"mode": "medium"}).status_code == 422


def test_good_guess_wins():
    body = client.post("/api/puzzles/easy-0/guess", json={"text": "to take something away from someone by force"}).json()
    assert body["correct"] and body["score"] == 100 and body["closest"]["word"] != "rob"


def test_wrong_guess_hides_definition():
    body = client.post("/api/puzzles/easy-0/guess", json={"text": "to break a box"}).json()
    assert not body["correct"] and body["definition"] is None


def test_blank_guess_is_rejected():
    assert client.post("/api/puzzles/easy-0/guess", json={"text": "   "}).status_code == 422


def test_hints_come_one_at_a_time():
    first = client.get("/api/puzzles/easy-0/hints/1").json()
    assert first == {"hint": "steal from", "number": 1, "total": 4}
    assert client.get("/api/puzzles/easy-0/hints/4").json()["hint"] == "burgle"
    for bad in (0, 5):
        assert client.get(f"/api/puzzles/easy-0/hints/{bad}").status_code == 404


def test_reveal_gives_definition():
    assert client.post("/api/puzzles/easy-0/reveal").json()["definition"] == "to take something away from someone by force"


def test_unknown_puzzle_is_404():
    for bad in ("easy-9999", "medium-1", "easy-x", "9"):
        assert client.get(f"/api/puzzles/{bad}").status_code == 404


def test_frontend_is_served_locally():
    assert "Defino" in client.get("/").text
