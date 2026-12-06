package com.defino.game;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

/**
 * How semantically close a guess is to an answer word, as a rank among the answer's related words
 * (1 = closest). Data comes from {@code warmth.txt}, built by {@code scripts/build_warmth.py}.
 */
@Component
public class WarmthIndex {

    /** Ranks below this are "cold". */
    public static final int MAX_RANK = 1000;

    /** answer stem -> (related word stem -> rank) */
    private final Map<String, Map<String, Integer>> ranks = new HashMap<>();

    public WarmthIndex() {
        this("warmth.txt");
    }

    WarmthIndex(String resource) {
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                new ClassPathResource(resource).getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                int colon = line.indexOf(':');
                if (line.startsWith("#") || colon < 0) {
                    continue;
                }
                Map<String, Integer> related = new HashMap<>();
                String[] words = line.substring(colon + 1).trim().split("\\s+");
                for (int i = 0; i < words.length && i < MAX_RANK; i++) {
                    if (!words[i].isEmpty()) {
                        related.putIfAbsent(WordMatcher.stem(words[i]), i + 1);
                    }
                }
                ranks.putIfAbsent(WordMatcher.stem(line.substring(0, colon)), related);
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    public boolean covers(String answer) {
        return ranks.containsKey(WordMatcher.stem(answer));
    }

    /** Rank of {@code guess} among words related to {@code answer}, or empty if it's not related. */
    public Optional<Integer> rank(String guess, String answer) {
        Map<String, Integer> related = ranks.get(WordMatcher.stem(answer));
        return related == null ? Optional.empty() : Optional.ofNullable(related.get(WordMatcher.stem(guess)));
    }

    /** 0-100 on a log scale: rank 1 is about 100, rank 10 about 67, rank 100 about 33, cold is 0. */
    public static int warmth(Integer rank) {
        if (rank == null) {
            return 0;
        }
        double w = 100 * (1 - Math.log(rank) / Math.log(MAX_RANK + 1));
        return (int) Math.max(1, Math.round(w));
    }
}
