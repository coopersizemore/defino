package com.defino.game;

import java.time.Clock;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ThreadLocalRandom;

import org.springframework.stereotype.Service;

@Service
public class GameService {

    /** Puzzle #1 was released on this day; one new puzzle per day after it. */
    static final LocalDate LAUNCH = LocalDate.of(2026, 12, 1);

    private final PuzzleRepository repository;
    private final WarmthIndex warmthIndex;
    private final Clock clock;

    public GameService(PuzzleRepository repository, WarmthIndex warmthIndex, Clock clock) {
        this.repository = repository;
        this.warmthIndex = warmthIndex;
        this.clock = clock;
    }

    public Puzzle daily(int number, GameMode mode) {
        return repository.get(number - 1 + mode.dailyOffset(repository.count()));
    }

    public int dailyNumber() {
        return dailyNumber(LocalDate.now(clock));
    }

    public int dailyNumber(LocalDate date) {
        return (int) ChronoUnit.DAYS.between(LAUNCH, date) + 1;
    }

    public Puzzle random(Integer excludeId) {
        if (repository.count() == 1) {
            return repository.get(0);
        }
        int id;
        do {
            id = ThreadLocalRandom.current().nextInt(repository.count());
        } while (excludeId != null && id == excludeId);
        return repository.get(id);
    }

    /**
     * Scores a guess. {@code words} holds one entry per blank (null or blank for "no guess").
     * A word earns PRESENT if it matches another blank that isn't also answered correctly in this guess.
     */
    public List<SlotResult> evaluate(Puzzle puzzle, List<String> words, GameMode mode) {
        List<SlotResult> results = evaluate(puzzle, words);
        if (!mode.givesWarmth()) {
            return results;
        }
        return results.stream()
                .map(r -> r.status() == SlotStatus.ABSENT || r.status() == SlotStatus.PRESENT
                        ? r.withWarmth(warmthIndex.rank(r.guess(), puzzle.answers().get(r.slot())).orElse(null))
                        : r)
                .toList();
    }

    public List<SlotResult> evaluate(Puzzle puzzle, List<String> words) {
        List<String> answers = puzzle.answers();
        boolean[] solved = new boolean[answers.size()];
        for (int i = 0; i < answers.size(); i++) {
            solved[i] = WordMatcher.matches(at(words, i), answers.get(i));
        }

        List<SlotResult> results = new ArrayList<>(answers.size());
        for (int i = 0; i < answers.size(); i++) {
            String guess = at(words, i);
            if (WordMatcher.normalize(guess).isEmpty()) {
                results.add(new SlotResult(i, null, SlotStatus.EMPTY, null));
            } else if (solved[i]) {
                results.add(new SlotResult(i, guess.trim(), SlotStatus.CORRECT, answers.get(i)));
            } else {
                boolean elsewhere = false;
                for (int j = 0; j < answers.size() && !elsewhere; j++) {
                    elsewhere = j != i && !solved[j] && WordMatcher.matches(guess, answers.get(j));
                }
                results.add(new SlotResult(i, guess.trim(), elsewhere ? SlotStatus.PRESENT : SlotStatus.ABSENT, null));
            }
        }
        return results;
    }

    public boolean isWord(Puzzle puzzle, String guess) {
        return WordMatcher.matches(guess, puzzle.word());
    }

    private static String at(List<String> words, int i) {
        return words != null && i < words.size() ? words.get(i) : null;
    }
}
