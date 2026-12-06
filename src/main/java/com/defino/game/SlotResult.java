package com.defino.game;

/**
 * Outcome for one blank. {@code answer} is only filled in when the guess was correct.
 * {@code rank}/{@code warmth} are only filled in Warmth mode, for wrong guesses: rank is the guess's
 * position among words related to this blank's answer (null = cold), warmth is 0-100.
 */
public record SlotResult(int slot, String guess, SlotStatus status, String answer, Integer rank, Integer warmth) {

    public SlotResult(int slot, String guess, SlotStatus status, String answer) {
        this(slot, guess, status, answer, null, null);
    }

    public SlotResult withWarmth(Integer rank) {
        return new SlotResult(slot, guess, status, answer, rank, WarmthIndex.warmth(rank));
    }
}
