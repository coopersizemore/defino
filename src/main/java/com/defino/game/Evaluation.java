package com.defino.game;

import java.util.List;

/**
 * How one free-text guess scores against a puzzle's blanks.
 *
 * @param words every content word in the guess, with the blank it came closest to
 * @param slots for every blank, the guessed word closest to it
 */
public record Evaluation(List<WordScore> words, List<SlotScore> slots) {

    /**
     * @param known      false if the word isn't in the vocabulary (so it can only match exactly)
     * @param slot       the blank this word is closest to, or null if it's unknown
     * @param similarity 0-100, where 100 means it is that blank's word
     */
    public record WordScore(String word, boolean known, Integer slot, int similarity) {
    }

    /**
     * @param closest    the guessed word nearest in meaning to this blank's word, or null if none
     * @param similarity 0-100; 100 only when {@code closest} is the blank's word itself
     * @param rank       closest word's position among the blank word's 1000 nearest words, if it's there
     * @param answer     the blank's word, only when it was guessed
     */
    public record SlotScore(int slot, String closest, int similarity, Integer rank, boolean correct, String answer) {
    }
}
