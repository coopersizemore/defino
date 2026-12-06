# Defino

Guess the word from its definition.

You see a dictionary entry with the headword hidden. You get the part of speech and the small
connecting words of the definition (*the, of, to, by…*); every other word is a blank:

> **· · ·** *verb*
> 1. to \_\_\_ \_\_\_ \_\_\_ from \_\_\_ by \_\_\_

Fill in the blanks with your guess at the definition. Each word comes back as:

- **green**: right word in the right blank. It stays filled in.
- **yellow**: the word is in the definition, but in a different blank.
- **grey**: not in the definition.

Close forms count (*forcing* matches *force*). You win by filling every blank, or by guessing the
word itself (here, *rob*). One daily puzzle, plus unlimited practice puzzles.

## Running

Requires Java 21. The Maven wrapper downloads everything else.

```sh
./mvnw spring-boot:run     # then open http://localhost:8080
./mvnw test
```

## Layout

- `src/main/resources/puzzles.txt`: the puzzles, one `word | part of speech | definition` per line.
- `game/FillerWords.java`: which words are shown rather than hidden.
- `game/WordMatcher.java`: loose matching (case, simple plurals and tenses).
- `api/PuzzleController.java`: REST API under `/api/puzzles` (`daily`, `random`, `{id}`, `{id}/guess`,
  `{id}/word`, `{id}/reveal`). Answers are never sent to the client until the puzzle is solved or revealed.
- `src/main/resources/static/`: the frontend (plain HTML/CSS/JS, no build step). Progress is saved
  in `localStorage`.
