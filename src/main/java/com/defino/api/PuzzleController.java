package com.defino.api;

import java.time.LocalDate;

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

import com.defino.game.Evaluation;
import com.defino.game.GameService;
import com.defino.game.Puzzle;
import com.defino.game.PuzzleRepository;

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
    public PuzzleView daily(@RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        int number = Math.max(1, date == null ? game.dailyNumber() : game.dailyNumber(date));
        return PuzzleView.of(game.daily(number), number);
    }

    @GetMapping("/random")
    public PuzzleView random(@RequestParam(required = false) Integer exclude) {
        return PuzzleView.of(game.random(exclude), null);
    }

    @GetMapping("/{id}")
    public PuzzleView get(@PathVariable int id) {
        return PuzzleView.of(find(id), null);
    }

    @PostMapping("/{id}/guess")
    public Evaluation guess(@PathVariable int id, @Valid @RequestBody GuessRequest request) {
        return game.evaluate(find(id), request.text());
    }

    @PostMapping("/{id}/reveal")
    public Reveal reveal(@PathVariable int id) {
        return Reveal.of(find(id));
    }

    private Puzzle find(int id) {
        return repository.find(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "No such puzzle"));
    }
}
