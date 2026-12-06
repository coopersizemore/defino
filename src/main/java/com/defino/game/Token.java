package com.defino.game;

/**
 * One piece of a definition. Hidden tokens are blanks the player must guess;
 * {@code slot} numbers the blanks from 0, and is -1 for visible tokens.
 */
public record Token(String text, boolean hidden, int slot) {
}
