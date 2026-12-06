package com.defino.api;

import java.time.LocalDate;
import java.util.List;

import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.defino.game.GameMode;
import com.defino.game.GameService;
import com.defino.game.Puzzle;
import com.defino.game.PuzzleRepository;
import com.defino.game.SlotResult;
import com.defino.game.SlotStatus;

import jakarta.validation.Valid;

@RestController
@RequestMapping("/api/puzzles")
public class PuzzleController {

    private final GameService game;

    private final PuzzleRepository repository;

    public PuzzleController(GameService game, PuzzleRepository repository) {
        this.game = game;
        this.repository = repository;
    }

    /** Today's puzzle. Pass the player's local date so "today" follows their time zone. */
    @GetMapping("/daily")
    public PuzzleView daily(@RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date,
            @RequestParam(required = false) String mode) {
        GameMode gameMode = GameMode.parse(mode);
        int number = Math.max(1, date == null ? game.dailyNumber() : game.dailyNumber(date));
        return PuzzleView.of(game.daily(number, gameMode), number, gameMode);
    }

    @GetMapping("/random")
    public PuzzleView random(@RequestParam(required = false) Integer exclude, @RequestParam(required = false) String mode) {
        return PuzzleView.of(game.random(exclude), null, GameMode.parse(mode));
    }

    @GetMapping("/{id}")
    public PuzzleView get(@PathVariable int id, @RequestParam(required = false) String mode) {
        return PuzzleView.of(find(id), null, GameMode.parse(mode));
    }

    @PostMapping("/{id}/guess")
    public GuessResponse guess(@PathVariable int id, @RequestParam(required = false) String mode,
            @Valid @RequestBody GuessRequest request) {
        Puzzle puzzle = find(id);
        List<SlotResult> results = game.evaluate(puzzle, request.words(), GameMode.parse(mode));
        boolean complete = results.stream().allMatch(r -> r.status() == SlotStatus.CORRECT);
        return new GuessResponse(results, complete, complete ? Reveal.of(puzzle) : null);
    }

    @PostMapping("/{id}/word")
    public WordGuessResponse guessWord(@PathVariable int id, @Valid @RequestBody WordGuessRequest request) {
        Puzzle puzzle = find(id);
        boolean correct = game.isWord(puzzle, request.word());
        return new WordGuessResponse(correct, correct ? Reveal.of(puzzle) : null);
    }

    @PostMapping("/{id}/reveal")
    public Reveal reveal(@PathVariable int id) {
        return Reveal.of(find(id));
    }

    private Puzzle find(int id) {
        return repository.find(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "No such puzzle"));
    }
}
