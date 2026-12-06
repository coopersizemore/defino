package com.defino.api;

import java.util.List;

import com.defino.game.Puzzle;

/** What the player is shown: the word, filler words, punctuation, and numbered blanks. */
public record PuzzleView(int id, Integer number, String word, String partOfSpeech, int slotCount,
        List<TokenView> tokens) {

    public record TokenView(String text, Integer slot) {
    }

    public static PuzzleView of(Puzzle puzzle, Integer number) {
        List<TokenView> tokens = puzzle.tokens().stream()
                .map(t -> t.hidden() ? new TokenView(null, t.slot()) : new TokenView(t.text(), null))
                .toList();
        return new PuzzleView(puzzle.id(), number, puzzle.word(), puzzle.partOfSpeech(), puzzle.slotCount(), tokens);
    }
}
