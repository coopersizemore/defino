package com.defino.api;

import java.util.List;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

/** One entry per blank, in order; null or empty means no guess for that blank. */
public record GuessRequest(@NotNull @Size(max = 100) List<@Size(max = 40) String> words) {
}
