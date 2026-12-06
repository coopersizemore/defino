package com.defino.game;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public record Puzzle(int id, String word, String partOfSpeech, String definition, List<Token> tokens,
        List<String> answers) {

    private static final Pattern TOKEN = Pattern.compile("[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z\\s]+");

    public static Puzzle of(int id, String word, String partOfSpeech, String definition) {
        List<Token> tokens = new ArrayList<>();
        List<String> answers = new ArrayList<>();
        Matcher m = TOKEN.matcher(definition);
        while (m.find()) {
            String text = m.group();
            boolean isWord = Character.isLetter(text.charAt(0));
            if (isWord && !FillerWords.isFiller(text)) {
                tokens.add(new Token(text, true, answers.size()));
                answers.add(text);
            } else {
                tokens.add(new Token(text, false, -1));
            }
        }
        return new Puzzle(id, word, partOfSpeech, definition, List.copyOf(tokens), List.copyOf(answers));
    }

    public int slotCount() {
        return answers.size();
    }
}
