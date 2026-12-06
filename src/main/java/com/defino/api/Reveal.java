package com.defino.api;

import com.defino.game.Puzzle;

public record Reveal(String word, String partOfSpeech, String definition) {

    public static Reveal of(Puzzle puzzle) {
        return new Reveal(puzzle.word(), puzzle.partOfSpeech(), puzzle.definition());
    }
}
