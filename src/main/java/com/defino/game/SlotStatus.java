package com.defino.game;

public enum SlotStatus {
    /** Right word in the right blank. */
    CORRECT,
    /** The word belongs in a different blank that hasn't been solved yet. */
    PRESENT,
    /** The word is not in the definition. */
    ABSENT,
    /** Nothing was guessed for this blank. */
    EMPTY
}
