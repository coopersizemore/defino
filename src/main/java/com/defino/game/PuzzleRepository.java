package com.defino.game;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Repository;

/** Loads puzzles from {@code puzzles.txt}: one {@code word | part of speech | definition} per line. */
@Repository
public class PuzzleRepository {

    private final List<Puzzle> puzzles;

    public PuzzleRepository() {
        this.puzzles = load("puzzles.txt");
    }

    static List<Puzzle> load(String resource) {
        List<Puzzle> result = new ArrayList<>();
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(
                new ClassPathResource(resource).getInputStream(), StandardCharsets.UTF_8))) {
            String line;
            while ((line = reader.readLine()) != null) {
                line = line.strip();
                if (line.isEmpty() || line.startsWith("#")) {
                    continue;
                }
                String[] parts = line.split("\\|", 3);
                if (parts.length != 3) {
                    throw new IllegalStateException("Malformed puzzle line: " + line);
                }
                result.add(Puzzle.of(result.size(), parts[0].strip(), parts[1].strip(), parts[2].strip()));
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
        if (result.isEmpty()) {
            throw new IllegalStateException("No puzzles found in " + resource);
        }
        return List.copyOf(result);
    }

    public Optional<Puzzle> find(int id) {
        return id >= 0 && id < puzzles.size() ? Optional.of(puzzles.get(id)) : Optional.empty();
    }

    public Puzzle get(int index) {
        return puzzles.get(Math.floorMod(index, puzzles.size()));
    }

    public int count() {
        return puzzles.size();
    }
}
