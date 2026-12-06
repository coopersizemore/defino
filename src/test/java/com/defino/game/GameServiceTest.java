package com.defino.game;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.Arrays;
import java.util.List;

import org.junit.jupiter.api.Test;

class GameServiceTest {

    private final PuzzleRepository repository = new PuzzleRepository();
    private final GameService game = new GameService(repository,
            Clock.fixed(LocalDate.of(2026, 12, 3).atStartOfDay().toInstant(ZoneOffset.UTC), ZoneOffset.UTC));

    private final Puzzle rob = Puzzle.of(0, "rob", "verb", "to take something away from someone by force");

    @Test
    void tokenizesFillerAndBlanks() {
        assertThat(rob.answers()).containsExactly("take", "something", "away", "someone", "force");
        assertThat(rob.tokens()).extracting(Token::hidden)
                .containsExactly(false, true, true, true, false, true, false, true);
    }

    @Test
    void keepsPunctuationVisible() {
        Puzzle p = Puzzle.of(0, "x", "noun", "lava, gas and ash");
        assertThat(p.tokens()).extracting(Token::text).containsExactly("lava", ",", "gas", "and", "ash");
        assertThat(p.answers()).containsExactly("lava", "gas", "ash");
    }

    @Test
    void scoresEachBlank() {
        List<SlotResult> results = game.evaluate(rob, Arrays.asList("destroy", "away", "box", null, "forced"));

        assertThat(results).extracting(SlotResult::status).containsExactly(
                SlotStatus.ABSENT, SlotStatus.PRESENT, SlotStatus.ABSENT, SlotStatus.EMPTY, SlotStatus.CORRECT);
        assertThat(results.get(4).answer()).isEqualTo("force");
        assertThat(results.get(1).answer()).isNull();
    }

    @Test
    void wordAlreadyCorrectElsewhereIsNotPresent() {
        Puzzle p = Puzzle.of(0, "x", "noun", "big big dog");
        List<SlotResult> results = game.evaluate(p, List.of("big", "dog", "big"));
        assertThat(results).extracting(SlotResult::status)
                .containsExactly(SlotStatus.CORRECT, SlotStatus.PRESENT, SlotStatus.PRESENT);

        results = game.evaluate(p, List.of("big", "big", "cat"));
        assertThat(results).extracting(SlotResult::status)
                .containsExactly(SlotStatus.CORRECT, SlotStatus.CORRECT, SlotStatus.ABSENT);
    }

    @Test
    void dailyAdvancesOncePerDay() {
        assertThat(game.dailyNumber()).isEqualTo(3);
        assertThat(game.dailyNumber(LocalDate.of(2026, 12, 4))).isEqualTo(4);
    }

    @Test
    void everyPuzzleHasBlanks() {
        for (int i = 0; i < repository.count(); i++) {
            assertThat(repository.get(i).slotCount()).as(repository.get(i).word()).isGreaterThan(0);
        }
    }
}
