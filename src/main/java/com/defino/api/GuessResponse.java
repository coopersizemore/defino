package com.defino.api;

import java.util.List;

import com.defino.game.SlotResult;

/** {@code reveal} is set once every blank is correct. */
public record GuessResponse(List<SlotResult> results, boolean complete, Reveal reveal) {
}
