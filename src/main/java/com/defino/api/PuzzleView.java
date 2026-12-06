package com.defino.api;

import java.util.List;

import com.defino.game.GameMode;
import com.defino.game.Puzzle;

/** What the player is allowed to see: filler words, punctuation, and numbered blanks. */
/** {@code word} is only included in Word mode. */
public record PuzzleView(int id, Integer number, String mode, String word, String partOfSpeech, int slotCount,
        List<TokenView> tokens) {

    public record TokenView(String text, Integer slot) {
    }

    public static PuzzleView of(Puzzle puzzle, Integer number, GameMode mode) {
        List<TokenView> tokens = puzzle.tokens().stream()
                .map(t -> t.hidden() ? new TokenView(null, t.slot()) : new TokenView(t.text(), null))
                .toList();
        return new PuzzleView(puzzle.id(), number, mode.name().toLowerCase(), mode.showsWord() ? puzzle.word() : null,
                puzzle.partOfSpeech(), puzzle.slotCount(), tokens);
    }
}
