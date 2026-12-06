package com.defino.game;

/** Outcome for one blank. {@code answer} is only filled in when the guess was correct. */
public record SlotResult(int slot, String guess, SlotStatus status, String answer) {
}
