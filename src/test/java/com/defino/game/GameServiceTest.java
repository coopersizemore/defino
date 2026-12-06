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
    private final WarmthIndex warmth = new WarmthIndex();
    private final GameService game = new GameService(repository, warmth,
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
    void warmthModeRanksWrongGuesses() {
        List<SlotResult> results = game.evaluate(rob, Arrays.asList("grab", "zzzz", "away", null, "power"), GameMode.WARMTH);

        assertThat(results.get(0).rank()).isNotNull();              // grab ~ take
        assertThat(results.get(0).warmth()).isBetween(1, 100);
        assertThat(results.get(1).rank()).isNull();                 // nonsense is cold
        assertThat(results.get(1).warmth()).isZero();
        assertThat(results.get(2).warmth()).isNull();               // correct: no rating needed
        assertThat(results.get(3).warmth()).isNull();               // empty
        assertThat(results.get(4).rank()).isLessThan(50);           // power ~ force
    }

    @Test
    void classicModeHasNoWarmth() {
        List<SlotResult> results = game.evaluate(rob, Arrays.asList("grab", null, null, null, "power"), GameMode.CLASSIC);
        assertThat(results).allSatisfy(r -> assertThat(r.warmth()).isNull());
    }

    @Test
    void warmthScaleIsLogarithmic() {
        assertThat(WarmthIndex.warmth(1)).isEqualTo(100);
        assertThat(WarmthIndex.warmth(10)).isBetween(60, 70);
        assertThat(WarmthIndex.warmth(1000)).isEqualTo(1);
        assertThat(WarmthIndex.warmth(null)).isZero();
    }

    @Test
    void everyBlankHasWarmthData() {
        for (int i = 0; i < repository.count(); i++) {
            for (String answer : repository.get(i).answers()) {
                assertThat(warmth.covers(answer)).as("warmth data for '%s' (run scripts/build_warmth.py)", answer).isTrue();
            }
        }
    }

    @Test
    void modesGetDifferentDailyPuzzles() {
        assertThat(game.daily(1, GameMode.CLASSIC).word()).isEqualTo("rob");
        assertThat(game.daily(1, GameMode.WARMTH)).isNotEqualTo(game.daily(1, GameMode.CLASSIC));
        assertThat(game.daily(1, GameMode.WORD)).isNotEqualTo(game.daily(1, GameMode.WARMTH));
    }

    @Test
    void everyPuzzleHasBlanks() {
        for (int i = 0; i < repository.count(); i++) {
            assertThat(repository.get(i).slotCount()).as(repository.get(i).word()).isGreaterThan(0);
        }
    }
}
