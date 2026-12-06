package com.defino.game;

import java.util.Locale;

/**
 * Loose word comparison: case-insensitive and tolerant of simple inflections,
 * so "forced" or "forcing" count as a match for "force".
 */
public final class WordMatcher {

    private WordMatcher() {
    }

    public static String normalize(String word) {
        return word == null ? "" : word.trim().toLowerCase(Locale.ROOT).replaceAll("[^a-z']", "");
    }

    public static String stem(String word) {
        String w = normalize(word);
        if (w.endsWith("'s")) {
            w = w.substring(0, w.length() - 2);
        }
        w = w.replace("'", "");
        if (w.length() > 4 && w.endsWith("ies")) {
            w = w.substring(0, w.length() - 3) + "y";
        } else if (w.length() > 5 && w.endsWith("ing")) {
            w = w.substring(0, w.length() - 3);
        } else if (w.length() > 4 && w.endsWith("ed")) {
            w = w.substring(0, w.length() - 2);
        } else if (w.length() > 3 && w.endsWith("s") && !w.endsWith("ss")) {
            w = w.substring(0, w.length() - 1);
        }
        if (w.length() > 3 && w.endsWith("e")) {
            w = w.substring(0, w.length() - 1);
        }
        // "stopped" -> "stopp" -> "stop"
        if (w.length() > 3 && w.charAt(w.length() - 1) == w.charAt(w.length() - 2)
                && "aeiouls".indexOf(w.charAt(w.length() - 1)) < 0) {
            w = w.substring(0, w.length() - 1);
        }
        return w;
    }

    public static boolean matches(String guess, String answer) {
        String g = normalize(guess);
        if (g.isEmpty()) {
            return false;
        }
        return g.equals(normalize(answer)) || stem(g).equals(stem(answer));
    }
}
