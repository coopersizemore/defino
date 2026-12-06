package com.defino.api;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

@SpringBootTest
@AutoConfigureMockMvc
class PuzzleControllerTest {

    @Autowired
    MockMvc mvc;

    @Test
    void dailyHidesAnswers() throws Exception {
        mvc.perform(get("/api/puzzles/daily").param("date", "2026-12-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.number").value(1))
                .andExpect(jsonPath("$.partOfSpeech").value("verb"))
                .andExpect(jsonPath("$.slotCount").value(5))
                .andExpect(jsonPath("$.tokens[0].text").value("to"))
                .andExpect(jsonPath("$.tokens[1].text").doesNotExist())
                .andExpect(jsonPath("$.tokens[1].slot").value(0))
                .andExpect(jsonPath("$.word").doesNotExist());
    }

    @Test
    void completeGuessRevealsWord() throws Exception {
        mvc.perform(post("/api/puzzles/0/guess").contentType(MediaType.APPLICATION_JSON)
                .content("{\"words\":[\"take\",\"something\",\"away\",\"someone\",\"force\"]}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.complete").value(true))
                .andExpect(jsonPath("$.reveal.word").value("rob"));
    }

    @Test
    void partialGuessKeepsWordHidden() throws Exception {
        mvc.perform(post("/api/puzzles/0/guess").contentType(MediaType.APPLICATION_JSON)
                .content("{\"words\":[\"destroy\",\"box\",null,null,\"power\"]}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.complete").value(false))
                .andExpect(jsonPath("$.reveal").doesNotExist())
                .andExpect(jsonPath("$.results[0].status").value("ABSENT"))
                .andExpect(jsonPath("$.results[2].status").value("EMPTY"));
    }

    @Test
    void guessingTheWord() throws Exception {
        mvc.perform(post("/api/puzzles/0/word").contentType(MediaType.APPLICATION_JSON).content("{\"word\":\"Rob\"}"))
                .andExpect(jsonPath("$.correct").value(true))
                .andExpect(jsonPath("$.reveal.definition").value("to take something away from someone by force"));
        mvc.perform(post("/api/puzzles/0/word").contentType(MediaType.APPLICATION_JSON).content("{\"word\":\"steal\"}"))
                .andExpect(jsonPath("$.correct").value(false));
    }

    @Test
    void wordModeShowsTheWord() throws Exception {
        mvc.perform(get("/api/puzzles/0").param("mode", "word"))
                .andExpect(jsonPath("$.mode").value("word"))
                .andExpect(jsonPath("$.word").value("rob"));
        mvc.perform(get("/api/puzzles/0").param("mode", "warmth"))
                .andExpect(jsonPath("$.word").doesNotExist());
    }

    @Test
    void warmthModeRatesGuesses() throws Exception {
        mvc.perform(post("/api/puzzles/0/guess").param("mode", "warmth").contentType(MediaType.APPLICATION_JSON)
                .content("{\"words\":[\"grab\",null,null,null,null]}"))
                .andExpect(jsonPath("$.results[0].rank").isNumber())
                .andExpect(jsonPath("$.results[0].warmth").isNumber());
        mvc.perform(post("/api/puzzles/0/guess").contentType(MediaType.APPLICATION_JSON)
                .content("{\"words\":[\"grab\",null,null,null,null]}"))
                .andExpect(jsonPath("$.results[0].warmth").doesNotExist());
    }

    @Test
    void unknownPuzzleIs404() throws Exception {
        mvc.perform(get("/api/puzzles/9999")).andExpect(status().isNotFound());
    }
}
