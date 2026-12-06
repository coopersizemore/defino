"use strict";

const NO_SPACE_BEFORE = /^[,.;:!?)]/;
const WORD_RE = /[A-Za-z]+(?:'[A-Za-z]+)?/g;

const $ = (id) => document.getElementById(id);

let puzzle = null;   // PuzzleView from the server (the definition's blanks are hidden)
let kind = "daily";  // "daily" | "practice"
let state = null;    // persisted progress for this puzzle
let freshSlots = new Set();

// ---------- persistence ----------

const storageKey = () => `defino:v3:${puzzle.id}`;

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey()));
    if (saved && Array.isArray(saved.history)) return saved;
  } catch { /* fall through */ }
  return { history: [], best: {}, solved: {}, status: "playing", definition: null };
}

function saveState() {
  localStorage.setItem(storageKey(), JSON.stringify(state));
}

// ---------- api ----------

async function api(path, body) {
  const res = await fetch(`/api/puzzles${path}`, body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(res.status === 422 ? "Type a definition first." : `Something went wrong (${res.status}).`);
  return res.json();
}

function localDate() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

// ---------- helpers ----------

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

/** Similarity 0-99 -> hue from cool blue through purple to hot red. */
function heatHue(similarity) {
  const t = Math.min(1, Math.max(0, (similarity - 15) / 70));
  return Math.round(215 + 145 * t);
}

function heatEmoji(slot) {
  if (!slot || slot.closest == null) return "⬜";
  if (slot.correct) return "🟩";
  return slot.similarity >= 70 ? "🟥" : slot.similarity >= 50 ? "🟧" : slot.similarity >= 30 ? "🟦" : "⬜";
}

const guessCount = (n) => `${n} ${n === 1 ? "guess" : "guesses"}`;

// ---------- rendering ----------

/** The answer for every blank, available once the puzzle is over. */
function revealedAnswers() {
  if (!state.definition) return {};
  const words = state.definition.match(/[A-Za-z]+(?:'[A-Za-z]+)?|[^A-Za-z\s]+/g) || [];
  const answers = {};
  puzzle.tokens.forEach((t, i) => { if (t.slot != null) answers[t.slot] = words[i]; });
  return answers;
}

function renderSlot(slot) {
  const answer = state.solved[slot];
  const best = state.best[slot];
  const box = el("span", "slot");

  if (answer) {
    box.classList.add("solved");
    if (freshSlots.has(slot)) box.classList.add("fresh");
    box.append(el("span", "slot-word", answer), el("span", "slot-score", "✓"));
  } else if (state.status !== "playing") {
    box.classList.add("missed");
    box.append(el("span", "slot-word", revealedAnswers()[slot] ?? "?"),
      el("span", "slot-score", best ? `you: ${best.closest} ${best.similarity}` : "—"));
  } else if (best) {
    box.classList.add("heat");
    if (freshSlots.has(slot)) box.classList.add("fresh");
    box.style.setProperty("--h", heatHue(best.similarity));
    box.append(el("span", "slot-word", best.closest),
      el("span", "slot-score", best.rank ? `${best.similarity} · #${best.rank}` : String(best.similarity)));
  } else {
    box.classList.add("empty");
    box.append(el("span", "slot-word", " "), el("span", "slot-score", " "));
  }
  box.title = `Blank ${slot + 1}`;
  return box;
}

function renderBoard() {
  const board = $("board");
  board.replaceChildren();
  puzzle.tokens.forEach((token, i) => {
    const isPunct = token.text != null && NO_SPACE_BEFORE.test(token.text);
    if (i > 0 && !isPunct) board.append(" ");
    board.append(token.slot == null ? el("span", "filler", token.text) : renderSlot(token.slot));
  });
  freshSlots = new Set();
}

/** A past guess, with each content word coloured by its best score. */
function renderGuess(entry) {
  const li = el("li");
  const scores = new Map(entry.words.map((w) => [w.word, w]));
  let last = 0;
  for (const m of entry.text.matchAll(WORD_RE)) {
    li.append(entry.text.slice(last, m.index));
    last = m.index + m[0].length;
    const s = scores.get(m[0].toLowerCase());
    if (!s) {
      li.append(el("span", "filler", m[0]));
    } else if (!s.known && s.slot == null) {
      const chip = el("span", "w unknown", m[0]);
      chip.title = "Not in the vocabulary";
      chip.append(el("sup", null, "?"));
      li.append(chip);
    } else if (s.similarity === 100) {
      li.append(el("span", "w correct", m[0]));
    } else {
      const chip = el("span", "w heat", m[0]);
      chip.style.setProperty("--h", heatHue(s.similarity));
      chip.append(el("sup", null, String(s.similarity)));
      li.append(chip);
    }
  }
  li.append(entry.text.slice(last));
  return li;
}

function renderHistory() {
  const list = $("history");
  list.replaceChildren(...[...state.history].reverse().map(renderGuess));
  $("history-section").hidden = state.history.length === 0;
  $("guess-count").textContent = state.history.length ? `(${state.history.length})` : "";
}

function renderResult() {
  const over = state.status !== "playing";
  $("result").hidden = !over;
  $("guess-form").hidden = over;
  $("giveup-btn").hidden = over;
  $("headword").classList.toggle("done", over);
  if (!over) return;

  const n = state.history.length;
  const found = Object.keys(state.solved).length;
  if (state.status === "won") {
    $("result-kicker").textContent = n <= 3 ? "Brilliant." : n <= 8 ? "Well defined." : "Got there.";
    $("result-stats").textContent = `Defined in ${guessCount(n)}.`;
  } else {
    $("result-kicker").textContent = "Here's the full definition.";
    $("result-stats").textContent = `You found ${found} of ${puzzle.slotCount} words in ${guessCount(n)}.`;
  }
}

function render() {
  $("headword").textContent = puzzle.word;
  $("pos").textContent = puzzle.partOfSpeech;
  $("edition").textContent = kind === "daily"
    ? `No. ${puzzle.number} · ${new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}`
    : "Practice puzzle";
  $("daily-btn").hidden = kind === "daily";
  renderBoard();
  renderHistory();
  renderResult();
}

// ---------- actions ----------

function say(text, shake = false) {
  $("message").textContent = text;
  if (!shake) return;
  const form = $("guess-form");
  form.classList.remove("shake");
  void form.offsetWidth;
  form.classList.add("shake");
}

function toast(text) {
  const t = $("toast");
  t.textContent = text;
  t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, 2200);
}

/** Builds the full definition from the board once every blank is solved. */
function solvedDefinition() {
  return puzzle.tokens.map((t, i) => {
    const text = t.slot == null ? t.text : state.solved[t.slot];
    return (i > 0 && !NO_SPACE_BEFORE.test(text) ? " " : "") + text;
  }).join("");
}

/** A short line about what this guess did. */
function summarize(res, newlySolved, improved) {
  if (newlySolved.length) {
    const words = newlySolved.map((s) => `“${state.solved[s]}”`).join(", ");
    return `Got ${words}!`;
  }
  if (improved.length) {
    const top = improved.sort((a, b) => b.similarity - a.similarity)[0];
    return `Closer: “${top.closest}” scores ${top.similarity}${top.rank ? ` (#${top.rank})` : ""} for blank ${top.slot + 1}.`;
  }
  if (res.words.length && res.words.every((w) => !w.known && w.slot == null)) {
    return "None of those words are in the vocabulary.";
  }
  const best = [...res.words].filter((w) => w.slot != null).sort((a, b) => b.similarity - a.similarity)[0];
  return best ? `No closer this time. Your best word was “${best.word}” (${best.similarity}).` : "Try some more meaningful words.";
}

async function submitGuess(e) {
  e.preventDefault();
  if (state.status !== "playing") return;
  const input = $("guess-input");
  const text = input.value.trim();
  if (!text) {
    say("Type a definition first.", true);
    return;
  }

  try {
    const res = await api(`/${puzzle.id}/guess`, { text });
    if (!res.words.length) {
      say("Those are all connecting words. They're already given; try words that carry meaning.", true);
      return;
    }
    const newlySolved = [];
    const improved = [];
    res.slots.forEach((s) => {
      if (state.solved[s.slot] || s.closest == null) return;
      if (s.correct) {
        state.solved[s.slot] = s.answer;
        delete state.best[s.slot];
        newlySolved.push(s.slot);
        freshSlots.add(s.slot);
      } else if (!state.best[s.slot] || s.similarity > state.best[s.slot].similarity) {
        state.best[s.slot] = { closest: s.closest, similarity: s.similarity, rank: s.rank };
        improved.push(s);
        freshSlots.add(s.slot);
      }
    });
    state.history.push({ text, words: res.words, slots: res.slots });
    if (Object.keys(state.solved).length === puzzle.slotCount) {
      state.status = "won";
      state.definition = solvedDefinition();
    }
    saveState();
    input.value = "";
    say(state.status === "won" ? "" : summarize(res, newlySolved, improved));
    render();
    if (state.status === "playing") input.focus();
  } catch (err) {
    say(err.message, true);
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
    const reveal = await api(`/${puzzle.id}/reveal`, {});
    state.status = "revealed";
    state.definition = reveal.definition;
    saveState();
    say("");
    render();
  } catch (err) {
    toast(err.message);
  }
}

function shareText() {
  const title = kind === "daily" ? `Defino #${puzzle.number}` : "Defino (practice)";
  const outcome = state.status === "won" ? guessCount(state.history.length) : "gave up";
  const rows = state.history.map((h) => h.slots.map(heatEmoji).join(""));
  return [`${title} · ${puzzle.word} · ${outcome}`, ...rows].join("\n");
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
    location.search = `?p=${next.id}`;
  } catch (err) {
    toast(err.message);
  }
}

/** Up arrow in an empty box recalls the last guess, so it's easy to tweak. */
function onGuessKeydown(e) {
  const input = e.target;
  if (e.key === "ArrowUp" && !input.value && state.history.length) {
    e.preventDefault();
    input.value = state.history[state.history.length - 1].text;
  }
}

// ---------- boot ----------

async function init() {
  $("guess-form").addEventListener("submit", submitGuess);
  $("guess-input").addEventListener("keydown", onGuessKeydown);
  $("giveup-btn").addEventListener("click", giveUp);
  $("share-btn").addEventListener("click", share);
  $("next-btn").addEventListener("click", goPractice);
  $("practice-btn").addEventListener("click", goPractice);
  $("daily-btn").addEventListener("click", () => { location.search = ""; });
  $("help-btn").addEventListener("click", () => $("help").showModal());

  const practiceId = new URLSearchParams(location.search).get("p");
  try {
    if (practiceId !== null) {
      kind = "practice";
      puzzle = await api(`/${encodeURIComponent(practiceId)}`);
    } else {
      puzzle = await api(`/daily?date=${localDate()}`);
    }
  } catch {
    $("board").textContent = "Couldn't load the puzzle. Please try again in a moment.";
    return;
  }

  state = loadState();
  render();

  const input = $("guess-input");
  if (!localStorage.getItem("defino:seen-help")) {
    localStorage.setItem("defino:seen-help", "1");
    $("help").showModal();
    // The dialog restores focus to the previous element after "close" fires, so defer.
    $("help").addEventListener("close", () => setTimeout(() => input.focus()), { once: true });
  } else if (state.status === "playing") {
    input.focus();
  }
}

init();
