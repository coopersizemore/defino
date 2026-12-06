package com.defino.game;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Clock;
import java.time.LocalDate;
import java.time.ZoneOffset;

import org.junit.jupiter.api.Test;

import com.defino.game.Evaluation.SlotScore;
import com.defino.game.Evaluation.WordScore;

class GameServiceTest {

    static final WordVectors VECTORS = new WordVectors();

    private final PuzzleRepository repository = new PuzzleRepository();
    private final GameService game = new GameService(repository, VECTORS,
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
    void contentWordsDropFillerAndDuplicates() {
        assertThat(GameService.contentWords("To destroy a box, from by POWER and power"))
                .containsExactly("destroy", "box", "power");
    }

    @Test
    void exactWordsSolveBlanksInAnyOrder() {
        Evaluation e = game.evaluate(rob, "by force they take it");
        SlotScore take = e.slots().get(0);
        SlotScore force = e.slots().get(4);
        assertThat(take.correct()).isTrue();
        assertThat(take.answer()).isEqualTo("take");
        assertThat(force.correct()).isTrue();
        assertThat(force.similarity()).isEqualTo(100);
        assertThat(e.slots().get(1).correct()).isFalse();
        assertThat(e.slots().get(1).answer()).isNull();
    }

    @Test
    void inflectionsCountAsTheWord() {
        assertThat(game.evaluate(rob, "forcing").slots().get(4).correct()).isTrue();
    }

    @Test
    void closestWordWinsEachBlank() {
        Evaluation e = game.evaluate(rob, "to destroy a box from by power");
        SlotScore force = e.slots().get(4);
        assertThat(force.closest()).isEqualTo("power");
        assertThat(force.correct()).isFalse();
        assertThat(force.similarity()).isBetween(1, 99);
        assertThat(force.answer()).isNull();
    }

    @Test
    void relatedWordsScoreHigherThanUnrelated() {
        assertThat(game.similarity("power", "force")).isGreaterThan(game.similarity("banana", "force"));
        assertThat(game.similarity("grab", "take")).isGreaterThan(game.similarity("purple", "take"));
        assertThat(game.similarity("ocean", "sea")).isGreaterThan(50);
    }

    @Test
    void nearWordsGetARank() {
        SlotScore sea = game.evaluate(Puzzle.of(0, "x", "noun", "the sea"), "ocean").slots().get(0);
        assertThat(sea.rank()).isNotNull().isLessThan(50);
    }

    @Test
    void unknownWordsAreReportedAndIgnored() {
        Evaluation e = game.evaluate(rob, "qwzxv");
        WordScore w = e.words().get(0);
        assertThat(w.known()).isFalse();
        assertThat(w.slot()).isNull();
        assertThat(e.slots()).allSatisfy(s -> assertThat(s.closest()).isNull());
    }

    @Test
    void dailyAdvancesOncePerDay() {
        assertThat(game.dailyNumber()).isEqualTo(3);
        assertThat(game.daily(1).word()).isEqualTo("rob");
    }

    @Test
    void everyBlankHasAVector() {
        for (int i = 0; i < repository.count(); i++) {
            for (String answer : repository.get(i).answers()) {
                assertThat(VECTORS.knows(answer)).as("vector for '%s' (run scripts/build_vectors.py)", answer).isTrue();
            }
        }
    }
}
