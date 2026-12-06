package com.defino.game;

import java.io.DataInputStream;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.PriorityQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.zip.GZIPInputStream;

import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Component;

/**
 * Word embeddings (GloVe, trimmed and quantised by {@code scripts/build_vectors.py}) for measuring
 * how close in meaning two words are, Semantle-style.
 */
@Component
public class WordVectors {

    private static final int MAGIC = 0x44454631;
    /** Only the target's nearest words get a rank, like Semantle's top 1000. */
    public static final int RANKED = 1000;

    private final Map<String, float[]> vectors = new HashMap<>();
    private final Map<String, Map<String, Integer>> neighbourRanks = new ConcurrentHashMap<>();

    public WordVectors() {
        this("vectors.bin.gz");
    }

    WordVectors(String resource) {
        try (DataInputStream in = new DataInputStream(
                new GZIPInputStream(new ClassPathResource(resource).getInputStream(), 1 << 16))) {
            if (in.readInt() != MAGIC) {
                throw new IllegalStateException("Not a vectors file: " + resource);
            }
            int count = in.readInt();
            int dim = in.readInt();
            byte[] raw = new byte[dim];
            for (int i = 0; i < count; i++) {
                String word = in.readUTF();
                in.readFully(raw);
                float[] v = new float[dim];
                double norm = 0;
                for (int d = 0; d < dim; d++) {
                    v[d] = raw[d];
                    norm += v[d] * v[d];
                }
                float scale = (float) (1 / Math.sqrt(norm));
                for (int d = 0; d < dim; d++) {
                    v[d] *= scale;
                }
                vectors.put(word, v);
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    /** The vocabulary entry for a word, trying simple base forms ("ships" -> "ship") if needed. */
    public Optional<String> canonical(String word) {
        String w = WordMatcher.normalize(word).replaceAll("'s$", "").replace("'", "");
        for (String candidate : candidates(w)) {
            if (vectors.containsKey(candidate)) {
                return Optional.of(candidate);
            }
        }
        return Optional.empty();
    }

    private static List<String> candidates(String w) {
        java.util.ArrayList<String> c = new java.util.ArrayList<>(List.of(w));
        if (w.endsWith("ies")) c.add(w.substring(0, w.length() - 3) + "y");
        if (w.endsWith("es")) c.add(w.substring(0, w.length() - 2));
        if (w.endsWith("s")) c.add(w.substring(0, w.length() - 1));
        if (w.endsWith("ed")) {
            c.add(w.substring(0, w.length() - 2));
            c.add(w.substring(0, w.length() - 1));
        }
        if (w.endsWith("ing")) {
            c.add(w.substring(0, w.length() - 3));
            c.add(w.substring(0, w.length() - 3) + "e");
        }
        return c;
    }

    public boolean knows(String word) {
        return canonical(word).isPresent();
    }

    /** Cosine similarity in [-1, 1], or empty if either word is unknown. */
    public Optional<Double> similarity(String a, String b) {
        Optional<String> ca = canonical(a);
        Optional<String> cb = canonical(b);
        if (ca.isEmpty() || cb.isEmpty()) {
            return Optional.empty();
        }
        return Optional.of(dot(vectors.get(ca.get()), vectors.get(cb.get())));
    }

    /** Where {@code word} falls among the words nearest to {@code target} (1 = nearest), if in the top 1000. */
    public Optional<Integer> rank(String word, String target) {
        Optional<String> cw = canonical(word);
        Optional<String> ct = canonical(target);
        if (cw.isEmpty() || ct.isEmpty()) {
            return Optional.empty();
        }
        return Optional.ofNullable(neighbourRanks.computeIfAbsent(ct.get(), this::nearest).get(cw.get()));
    }

    private Map<String, Integer> nearest(String target) {
        float[] t = vectors.get(target);
        PriorityQueue<Map.Entry<String, Double>> top = new PriorityQueue<>(Map.Entry.comparingByValue());
        for (Map.Entry<String, float[]> e : vectors.entrySet()) {
            if (e.getKey().equals(target)) {
                continue;
            }
            top.add(Map.entry(e.getKey(), dot(t, e.getValue())));
            if (top.size() > RANKED) {
                top.poll();
            }
        }
        List<Map.Entry<String, Double>> sorted = top.stream()
                .sorted(Comparator.comparing(Map.Entry<String, Double>::getValue).reversed()).toList();
        Map<String, Integer> ranks = new HashMap<>();
        for (int i = 0; i < sorted.size(); i++) {
            ranks.put(sorted.get(i).getKey(), i + 1);
        }
        return ranks;
    }

    private static double dot(float[] a, float[] b) {
        double sum = 0;
        for (int i = 0; i < a.length; i++) {
            sum += a[i] * b[i];
        }
        return sum;
    }
}
