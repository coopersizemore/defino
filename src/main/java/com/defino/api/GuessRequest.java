package com.defino.api;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/** A free-text guess at the definition. */
public record GuessRequest(@NotBlank @Size(max = 300) String text) {
}
