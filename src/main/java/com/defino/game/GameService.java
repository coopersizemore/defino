package com.defino.game;

import java.time.Clock;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.concurrent.ThreadLocalRandom;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.springframework.stereotype.Service;

import com.defino.game.Evaluation.SlotScore;
import com.defino.game.Evaluation.WordScore;

@Service
public class GameService {

    /** Puzzle #1 was released on this day; one new puzzle per day after it. */
    static final LocalDate LAUNCH = LocalDate.of(2026, 12, 1);
    static final int MAX_WORDS = 30;
    private static final Pattern WORD = Pattern.compile("[A-Za-z]+(?:'[A-Za-z]+)?");

    private final PuzzleRepository repository;
    private final WordVectors vectors;
    private final Clock clock;

    public GameService(PuzzleRepository repository, WordVectors vectors, Clock clock) {
        this.repository = repository;
        this.vectors = vectors;
        this.clock = clock;
    }

    public int dailyNumber() {
        return dailyNumber(LocalDate.now(clock));
    }

    public int dailyNumber(LocalDate date) {
        return (int) ChronoUnit.DAYS.between(LAUNCH, date) + 1;
    }

    public Puzzle daily(int number) {
        return repository.get(number - 1);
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

    /** The distinct content words of a guess, in order: filler words are dropped. */
    static List<String> contentWords(String text) {
        Set<String> words = new LinkedHashSet<>();
        Matcher m = WORD.matcher(text == null ? "" : text);
        while (m.find() && words.size() < MAX_WORDS) {
            String w = m.group().toLowerCase(Locale.ROOT);
            if (!FillerWords.isFiller(w)) {
                words.add(w);
            }
        }
        return List.copyOf(words);
    }

    /**
     * Scores a free-text guess. Word order doesn't matter: each blank takes whichever guessed word is
     * closest to it in meaning, and is solved when that word is the blank's own word.
     */
    public Evaluation evaluate(Puzzle puzzle, String text) {
        List<String> words = contentWords(text);
        List<String> answers = puzzle.answers();
        int[][] sim = new int[words.size()][answers.size()];
        for (int w = 0; w < words.size(); w++) {
            for (int s = 0; s < answers.size(); s++) {
                sim[w][s] = similarity(words.get(w), answers.get(s));
            }
        }

        List<SlotScore> slots = new ArrayList<>();
        for (int s = 0; s < answers.size(); s++) {
            int best = -1;
            for (int w = 0; w < words.size(); w++) {
                if (sim[w][s] >= 0 && (best < 0 || sim[w][s] > sim[best][s])) {
                    best = w;
                }
            }
            if (best < 0) {
                slots.add(new SlotScore(s, null, 0, null, false, null));
                continue;
            }
            String closest = words.get(best);
            boolean correct = sim[best][s] == 100;
            Integer rank = correct ? null : vectors.rank(closest, answers.get(s)).orElse(null);
            slots.add(new SlotScore(s, closest, sim[best][s], rank, correct, correct ? answers.get(s) : null));
        }

        List<WordScore> scores = new ArrayList<>();
        for (int w = 0; w < words.size(); w++) {
            int bestSlot = -1;
            for (int s = 0; s < answers.size(); s++) {
                if (sim[w][s] >= 0 && (bestSlot < 0 || sim[w][s] > sim[w][bestSlot])) {
                    bestSlot = s;
                }
            }
            boolean known = vectors.knows(words.get(w));
            scores.add(bestSlot < 0
                    ? new WordScore(words.get(w), known, null, 0)
                    : new WordScore(words.get(w), known, bestSlot, sim[w][bestSlot]));
        }
        return new Evaluation(scores, slots);
    }

    /** 100 for the word itself (allowing simple inflections), else cosine similarity as 0-99, or -1 if unknown. */
    int similarity(String guess, String answer) {
        if (WordMatcher.matches(guess, answer)) {
            return 100;
        }
        return vectors.similarity(guess, answer)
                .map(c -> (int) Math.max(0, Math.min(99, Math.round(c * 100))))
                .orElse(-1);
    }
}
