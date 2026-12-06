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
    void dailyShowsWordButHidesDefinition() throws Exception {
        mvc.perform(get("/api/puzzles/daily").param("date", "2026-12-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.number").value(1))
                .andExpect(jsonPath("$.word").value("rob"))
                .andExpect(jsonPath("$.partOfSpeech").value("verb"))
                .andExpect(jsonPath("$.slotCount").value(5))
                .andExpect(jsonPath("$.tokens[0].text").value("to"))
                .andExpect(jsonPath("$.tokens[1].text").doesNotExist())
                .andExpect(jsonPath("$.tokens[1].slot").value(0))
                .andExpect(jsonPath("$.definition").doesNotExist());
    }

    @Test
    void guessScoresEachBlank() throws Exception {
        mvc.perform(post("/api/puzzles/0/guess").contentType(MediaType.APPLICATION_JSON)
                .content("{\"text\":\"to destroy a box from by force\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.slots[4].correct").value(true))
                .andExpect(jsonPath("$.slots[4].answer").value("force"))
                .andExpect(jsonPath("$.slots[0].correct").value(false))
                .andExpect(jsonPath("$.slots[0].answer").doesNotExist())
                .andExpect(jsonPath("$.words[0].word").value("destroy"));
    }

    @Test
    void emptyGuessIsRejected() throws Exception {
        mvc.perform(post("/api/puzzles/0/guess").contentType(MediaType.APPLICATION_JSON).content("{\"text\":\" \"}"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void revealGivesDefinition() throws Exception {
        mvc.perform(post("/api/puzzles/0/reveal"))
                .andExpect(jsonPath("$.definition").value("to take something away from someone by force"));
    }

    @Test
    void unknownPuzzleIs404() throws Exception {
        mvc.perform(get("/api/puzzles/9999")).andExpect(status().isNotFound());
    }
}
