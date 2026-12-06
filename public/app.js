"use strict";

const TOKEN_RE = /[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z\s]+/g;
const NO_SPACE_BEFORE = /^[,.;:!?)]/;
const EMOJI = { CORRECT: "🟩", PRESENT: "🟨", ABSENT: "⬜", EMPTY: "▫️" };

const $ = (id) => document.getElementById(id);

const MODES = { classic: "Classic", warmth: "Warmth", word: "Word given" };

let puzzle = null;      // PuzzleView from the server (no answers)
let kind = "daily";     // "daily" | "practice"
let gameMode = "classic";
let state = null;    // persisted progress for this puzzle
let freshSlots = new Set();

// ---------- persistence ----------

const storageKey = () => `defino:v2:${gameMode}:${puzzle.id}`;

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey()));
    if (saved && Array.isArray(saved.history)) return saved;
  } catch { /* fall through */ }
  return { history: [], solved: {}, status: "playing", reveal: null };
}

function saveState() {
  localStorage.setItem(storageKey(), JSON.stringify(state));
}

// ---------- api ----------

async function api(path, body) {
  const url = `/api/puzzles${path}${path.includes("?") ? "&" : "?"}mode=${gameMode}`;
  const res = await fetch(url, body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

function localDate() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

// ---------- rendering ----------

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

// ---------- warmth ----------

/** Hue from cool blue through purple to hot red, avoiding the green/yellow used for correct/present. */
const warmHue = (warmth) => Math.round(215 + 145 * (warmth / 100));

function warmChip(text, result, extraClass = "") {
  const chip = el("span", `w ${extraClass}`.trim());
  chip.append(text);
  if (result.rank == null) {
    chip.classList.add("absent");
    chip.append(el("sup", null, "cold"));
  } else {
    chip.classList.add("warm");
    chip.style.setProperty("--h", warmHue(result.warmth));
    chip.append(el("sup", null, `#${result.rank}`));
  }
  return chip;
}

const isRated = (r) => r && r.status === "ABSENT" && r.warmth != null;

/** The warmest wrong guess so far for each unsolved blank. */
function warmestTries() {
  const best = {};
  state.history.filter((h) => h.kind === "definition").forEach((h) => {
    Object.values(h.results).filter(isRated).forEach((r) => {
      if (!best[r.slot] || r.warmth > best[r.slot].warmth) best[r.slot] = r;
    });
  });
  return best;
}

function warmthEmoji(r) {
  if (!isRated(r)) return EMOJI[r?.status ?? "EMPTY"];
  if (r.rank == null) return "⬜";
  return r.warmth >= 67 ? "🟥" : r.warmth >= 34 ? "🟧" : "🟦";
}

/** Appends tokens to `parent`, with sensible spacing around punctuation. */
function appendTokens(parent, tokens, renderToken) {
  tokens.forEach((token, i) => {
    const isPunct = token.text != null && NO_SPACE_BEFORE.test(token.text);
    if (i > 0 && !isPunct) parent.append(" ");
    parent.append(renderToken(token, i));
  });
}

/** Answers for every blank, available once the game is over. */
function revealedAnswers() {
  if (!state.reveal) return {};
  const words = state.reveal.definition.match(TOKEN_RE) || [];
  const answers = {};
  puzzle.tokens.forEach((t, i) => { if (t.slot != null) answers[t.slot] = words[i]; });
  return answers;
}

function renderDefinition() {
  const container = $("definition");
  container.replaceChildren();
  const over = state.status !== "playing";
  const revealed = revealedAnswers();
  const best = gameMode === "warmth" ? warmestTries() : {};

  appendTokens(container, puzzle.tokens, (token) => {
    if (token.slot == null) return el("span", "filler", token.text);

    const answer = state.solved[token.slot];
    if (answer) {
      return el("span", "solved" + (freshSlots.has(token.slot) ? " fresh" : ""), answer);
    }
    if (over) return el("span", "missed", revealed[token.slot] ?? "?");

    const input = el("input", "blank");
    Object.assign(input, { type: "text", maxLength: 40, spellcheck: false, autocomplete: "off" });
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("aria-label", `Blank ${token.slot + 1}`);
    input.dataset.slot = token.slot;
    input.placeholder = "     ";
    input.addEventListener("input", () => sizeInput(input));
    input.addEventListener("keydown", onBlankKeydown);
    input.addEventListener("paste", onBlankPaste);
    sizeInput(input);
    if (gameMode !== "warmth") return input;

    // Warmth mode: show the warmest try so far under the blank.
    const wrap = el("span", "blank-wrap");
    const b = best[token.slot];
    wrap.append(input, b ? warmChip(b.guess, b, "best") : el("span", "w best placeholder", "\u00a0"));
    return wrap;
  });
  freshSlots = new Set();
}

function sizeInput(input) {
  input.style.width = `${Math.max(4, input.value.length) + 1.5}ch`;
}

function renderHistory() {
  const list = $("history");
  list.replaceChildren();
  $("history-section").hidden = state.history.length === 0;
  $("guess-count").textContent = state.history.length ? `(${state.history.length})` : "";

  [...state.history].reverse().forEach((entry) => {
    const li = el("li");
    if (entry.kind === "word") {
      li.className = "word-try";
      li.append("the word is ");
      li.append(el("span", entry.correct ? "w correct" : "w absent", entry.word));
    } else {
      appendTokens(li, puzzle.tokens, (token) => {
        if (token.slot == null) return el("span", "filler", token.text);
        const r = entry.results[token.slot];
        if (!r || r.status === "EMPTY") return el("span", "w empty", "___");
        if (isRated(r)) return warmChip(r.guess, r);
        return el("span", `w ${r.status.toLowerCase()}`, r.status === "CORRECT" ? r.answer : r.guess);
      });
    }
    list.append(li);
  });
}

function renderWordMisses() {
  const misses = state.history.filter((h) => h.kind === "word" && !h.correct);
  const box = $("word-misses");
  box.replaceChildren();
  misses.forEach((m) => box.append(el("s", null, m.word)));
}

function renderResult() {
  const over = state.status !== "playing";
  $("result").hidden = !over;
  $("guess-actions").hidden = over;
  $("word-guess").hidden = over;
  $("word-form").hidden = Boolean(puzzle.word);

  const headword = $("headword");
  if (puzzle.word) {
    headword.textContent = puzzle.word;
    headword.classList.toggle("revealed", over);
    headword.classList.toggle("given", !over);
  } else if (over && state.reveal) {
    headword.textContent = state.reveal.word;
    headword.classList.add("revealed");
  } else {
    headword.textContent = "· · ·";
    headword.classList.remove("revealed");
  }
  if (!over) return;

  const guesses = state.history.length;
  const found = Object.keys(state.solved).length;
  if (state.status === "won") {
    $("result-kicker").textContent = guesses <= 3 ? "Brilliant." : guesses <= 8 ? "Well defined." : "Got there.";
    $("result-stats").textContent = `Solved in ${guesses} ${guesses === 1 ? "guess" : "guesses"}.`;
  } else if (puzzle.word) {
    $("result-kicker").textContent = "Here's the full definition.";
    $("result-stats").textContent = `You found ${found} of ${puzzle.slotCount} blanks in ${guesses} ${guesses === 1 ? "guess" : "guesses"}.`;
  } else {
    $("result-kicker").textContent = `The word was “${state.reveal.word}.”`;
    $("result-stats").textContent = `You found ${found} of ${puzzle.slotCount} blanks in ${guesses} ${guesses === 1 ? "guess" : "guesses"}.`;
  }
}

function render() {
  $("pos").textContent = puzzle.partOfSpeech;
  $("edition").textContent = kind === "daily"
    ? `No. ${puzzle.number} · ${new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}`
    : "Practice puzzle";
  $("daily-btn").hidden = kind === "daily";
  document.querySelectorAll(".modes [data-mode]").forEach((b) => {
    b.setAttribute("aria-selected", String(b.dataset.mode === gameMode));
  });
  renderDefinition();
  renderHistory();
  renderWordMisses();
  renderResult();
}

// ---------- blank navigation ----------

const blanks = () => [...document.querySelectorAll(".blank")];

function focusRelative(input, step) {
  const all = blanks();
  const next = all[all.indexOf(input) + step];
  if (next) {
    next.focus();
    const pos = step > 0 ? 0 : next.value.length;
    next.setSelectionRange(pos, pos);
  }
  return Boolean(next);
}

function onBlankKeydown(e) {
  const input = e.target;
  const atStart = input.selectionStart === 0 && input.selectionEnd === 0;
  const atEnd = input.selectionStart === input.value.length;

  if (e.key === " ") {
    e.preventDefault();
    if (input.value.trim()) focusRelative(input, 1);
  } else if (e.key === "Backspace" && input.value === "") {
    if (focusRelative(input, -1)) e.preventDefault();
  } else if (e.key === "ArrowRight" && atEnd) {
    if (focusRelative(input, 1)) e.preventDefault();
  } else if (e.key === "ArrowLeft" && atStart) {
    if (focusRelative(input, -1)) e.preventDefault();
  }
}

/** Pasting several words spreads them across this blank and the ones after it. */
function onBlankPaste(e) {
  const words = (e.clipboardData.getData("text") || "").trim().split(/\s+/).filter(Boolean);
  if (words.length < 2) return;
  e.preventDefault();
  const all = blanks();
  let i = all.indexOf(e.target);
  for (const word of words) {
    if (i >= all.length) break;
    all[i].value = word;
    sizeInput(all[i]);
    i++;
  }
  all[Math.min(i, all.length) - 1].focus();
}

function focusFirstBlank() {
  const first = blanks().find((b) => !b.value) || blanks()[0];
  if (first) first.focus();
}

// ---------- actions ----------

function flash(text) {
  $("message").textContent = text;
  const entry = $("entry");
  entry.classList.remove("shake");
  void entry.offsetWidth;
  entry.classList.add("shake");
}

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, 2200);
}

function finish(status, reveal) {
  state.status = status;
  state.reveal = reveal;
}

async function submitGuess(e) {
  e.preventDefault();
  if (state.status !== "playing") return;

  const words = Array.from({ length: puzzle.slotCount }, (_, i) => state.solved[i] ?? null);
  let typed = 0;
  blanks().forEach((b) => {
    const v = b.value.trim();
    if (v) { words[Number(b.dataset.slot)] = v; typed++; }
  });
  if (typed === 0) {
    flash("Fill in at least one blank.");
    return;
  }

  try {
    const res = await api(`/${puzzle.id}/guess`, { words });
    $("message").textContent = "";
    const results = {};
    let newlySolved = 0;
    res.results.forEach((r) => {
      results[r.slot] = r;
      if (r.status === "CORRECT" && !state.solved[r.slot]) {
        state.solved[r.slot] = r.answer;
        freshSlots.add(r.slot);
        newlySolved++;
      }
    });
    state.history.push({ kind: "definition", results });
    if (res.complete) finish("won", res.reveal);
    saveState();
    render();
    if (state.status === "playing") {
      const present = res.results.some((r) => r.status === "PRESENT");
      const warmest = res.results.filter((r) => isRated(r) && r.rank != null).sort((a, b) => b.warmth - a.warmth)[0];
      if (gameMode === "warmth" && warmest) {
        $("message").textContent = `Warmest this time: “${warmest.guess}” (#${warmest.rank} for its blank).`;
      } else if (newlySolved === 0) {
        $("message").textContent = present ? "Close — a word you tried belongs in a different blank." : "No new words.";
      }
      focusFirstBlank();
    }
  } catch (err) {
    flash(err.message);
  }
}

async function submitWord(e) {
  e.preventDefault();
  const input = $("word-input");
  const word = input.value.trim();
  if (!word || state.status !== "playing") return;
  try {
    const res = await api(`/${puzzle.id}/word`, { word });
    state.history.push({ kind: "word", word, correct: res.correct });
    if (res.correct) finish("won", res.reveal);
    input.value = "";
    saveState();
    render();
    if (!res.correct) toast(`Not “${word}.”`);
  } catch (err) {
    toast(err.message);
  }
}

async function giveUp() {
  const btn = $("giveup-btn");
  if (!btn.classList.contains("armed")) {
    btn.classList.add("armed");
    btn.textContent = "Sure? Click again to reveal";
    setTimeout(() => {
      btn.classList.remove("armed");
      btn.textContent = "Give up and reveal";
    }, 3000);
    return;
  }
  try {
    finish("revealed", await api(`/${puzzle.id}/reveal`, {}));
    saveState();
    render();
  } catch (err) {
    toast(err.message);
  }
}

function shareText() {
  const name = gameMode === "classic" ? "Defino" : `Defino ${MODES[gameMode]}`;
  const title = kind === "daily" ? `${name} #${puzzle.number}` : `${name} (practice)`;
  const n = state.history.length;
  const outcome = state.status === "won" ? `${n} ${n === 1 ? "guess" : "guesses"}` : "revealed";
  const rows = state.history.map((h) => {
    if (h.kind === "word") return h.correct ? "📖 guessed the word" : "📕";
    return Array.from({ length: puzzle.slotCount }, (_, i) => warmthEmoji(h.results[i])).join("");
  });
  return [`${title} · ${puzzle.partOfSpeech} · ${outcome}`, ...rows].join("\n");
}

async function share() {
  try {
    await navigator.clipboard.writeText(shareText());
    toast("Copied to clipboard");
  } catch {
    toast("Couldn't copy");
  }
}

async function goPractice() {
  try {
    const next = await api(`/random?exclude=${puzzle?.id ?? ""}`);
    location.search = `?mode=${gameMode}&p=${next.id}`;
  } catch (err) {
    toast(err.message);
  }
}

// ---------- boot ----------

async function init() {
  $("guess-form").addEventListener("submit", submitGuess);
  $("word-form").addEventListener("submit", submitWord);
  $("giveup-btn").addEventListener("click", giveUp);
  $("share-btn").addEventListener("click", share);
  $("next-btn").addEventListener("click", goPractice);
  $("practice-btn").addEventListener("click", goPractice);
  $("daily-btn").addEventListener("click", () => { location.search = `?mode=${gameMode}`; });
  document.querySelectorAll(".modes [data-mode]").forEach((b) => {
    b.addEventListener("click", () => { location.search = `?mode=${b.dataset.mode}`; });
  });
  $("help-btn").addEventListener("click", () => $("help").showModal());

  const params = new URLSearchParams(location.search);
  if (MODES[params.get("mode")]) gameMode = params.get("mode");
  const practiceId = params.get("p");
  try {
    if (practiceId !== null) {
      kind = "practice";
      puzzle = await api(`/${encodeURIComponent(practiceId)}`);
    } else {
      puzzle = await api(`/daily?date=${localDate()}`);
    }
  } catch {
    $("definition").textContent = "Couldn't load the puzzle. Is the server running?";
    return;
  }

  state = loadState();
  render();

  if (!localStorage.getItem("defino:seen-help")) {
    localStorage.setItem("defino:seen-help", "1");
    $("help").showModal();
    // The dialog restores focus to the previous element after "close" fires, so defer.
    $("help").addEventListener("close", () => setTimeout(focusFirstBlank), { once: true });
  } else {
    focusFirstBlank();
  }
}

init();
