package com.defino.game;

import java.util.Locale;
import java.util.Set;

/** Words that are given away to the player rather than hidden as blanks. */
public final class FillerWords {

    private static final Set<String> WORDS = Set.of(
            "a", "an", "the",
            "of", "to", "in", "on", "at", "by", "for", "from", "with", "into", "onto", "upon",
            "about", "over", "through", "off", "as", "than",
            "and", "or", "but", "nor", "so", "that", "which", "who", "whom", "whose", "when", "it",
            "its", "is", "are", "be", "was", "were", "this", "these", "those", "one", "one's",
            "not", "no");

    private FillerWords() {
    }

    public static boolean isFiller(String word) {
        return WORDS.contains(word.toLowerCase(Locale.ROOT));
    }
}
