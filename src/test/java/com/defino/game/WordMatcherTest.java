package com.defino.game;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

class WordMatcherTest {

    @ParameterizedTest
    @CsvSource({
            "force, force", "Force, force", "forced, force", "forcing, force", "forces, force",
            "take, take", "taking, take", "takes, take", "stopped, stop", "parties, party",
            "person's, person", "'away', away"
    })
    void matchesInflections(String guess, String answer) {
        assertThat(WordMatcher.matches(guess, answer)).isTrue();
    }

    @ParameterizedTest
    @CsvSource({ "power, force", "tale, take", "'', take", "box, something" })
    void rejectsDifferentWords(String guess, String answer) {
        assertThat(WordMatcher.matches(guess, answer)).isFalse();
    }
}
