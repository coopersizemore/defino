package com.defino.api;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record WordGuessRequest(@NotBlank @Size(max = 40) String word) {
}
