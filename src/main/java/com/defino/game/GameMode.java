package com.defino.game;

import java.util.Locale;

public enum GameMode {
    /** Guess the definition; the word is hidden. */
    CLASSIC,
    /** Like classic, but wrong words get a warmth rating. */
    WARMTH,
    /** The word is shown; just complete its definition. */
    WORD;

    public static GameMode parse(String value) {
        if (value == null || value.isBlank()) {
            return CLASSIC;
        }
        try {
            return valueOf(value.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException e) {
            return CLASSIC;
        }
    }

    public boolean showsWord() {
        return this == WORD;
    }

    public boolean givesWarmth() {
        return this == WARMTH;
    }

    /** Spreads the modes' daily puzzles apart so playing one mode doesn't spoil another the same day. */
    public int dailyOffset(int puzzleCount) {
        return ordinal() * (puzzleCount / values().length);
    }
}
