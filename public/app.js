"use strict";

const $ = (id) => document.getElementById(id);

let puzzle = null;   // { id, mode, number, word, partOfSpeech }
let kind = "daily";  // "daily" | "practice"
let mode = "easy";   // "easy" | "hard"
let state = null;    // persisted progress for this puzzle

// ---------- persistence ----------

const storageKey = (id = puzzle.id) => `defino:v6:${id}`;
const MODES = ["easy", "hard"];
const capitalize = (s) => s[0].toUpperCase() + s.slice(1);

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey()));
    if (saved && Array.isArray(saved.history)) return { hints: [], hintTotal: null, ...saved };
  } catch { /* fall through */ }
  return { history: [], hints: [], hintTotal: null, status: "playing", definition: null };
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

function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

const guessCount = (n) => `${n} ${n === 1 ? "guess" : "guesses"}`;
const hintCount = (n) => `${n} ${n === 1 ? "hint" : "hints"}`;
const HINT_BELOW = 90;  // past this, the "sounds like" word is more noise than help

/** Closeness (0-100) -> hue: cool blue when far off, through purple, to hot red when nearly there. */
const scoreHue = (score) => Math.round(215 + 145 * Math.min(1, Math.max(0, score / 100)));

function scoreEmoji(entry) {
  if (entry.correct) return "✅";
  if (entry.score >= 90) return "🟥";
  if (entry.score >= 70) return "🟧";
  if (entry.score >= 40) return "🟪";
  return "🟦";
}

function scoreBadge(entry) {
  const badge = el("span", "rank", String(entry.score));
  badge.title = "Closeness to the meaning (100 = correct)";
  badge.style.setProperty("--h", scoreHue(entry.score));
  return badge;
}

function verdict(entry) {
  if (entry.tooShort) return "Close, but that's a synonym. Write it out as a definition.";
  if (entry.score >= 90) return "Very close. Sharpen it a little.";
  if (entry.score >= 70) return "Warm: you're near the meaning.";
  if (entry.score >= 40) return "Lukewarm: something's there, but it's off.";
  return "Cold: that's a different meaning.";
}

// ---------- rendering ----------

function renderFeedback() {
  const box = $("feedback");
  const last = state.history[state.history.length - 1];
  box.replaceChildren();
  box.hidden = !last || last.correct || state.status !== "playing";
  if (box.hidden) return;

  box.append(el("p", "verdict", scoreBadge(last), " ", verdict(last)));
  if (last.score < HINT_BELOW) {
    box.append(
      el("p", "standing", "Your definition sounds more like ", el("strong", "word", last.closest.word), "."),
      el("p", "sense", el("em", null, last.closest.word), ` (${puzzle.partOfSpeech}): ${last.closest.definition}`),
    );
    if (last.nearby.length) box.append(el("p", "nearby", "Also like: ", last.nearby.join(", ")));
  }
}

function renderHistory() {
  const list = $("history");
  list.replaceChildren(...[...state.history].reverse().map((entry) => {
    const li = el("li", entry.correct ? "correct" : null, el("span", "guess-text", `“${entry.text}”`));
    if (entry.correct) {
      li.append(el("span", "arrow", "→"), el("span", "match correct", puzzle.word, " ✓"));
    } else {
      li.append(scoreBadge(entry));
      if (entry.score < HINT_BELOW) li.append(el("span", "like", `like ${entry.closest.word}`));
    }
    return li;
  }));
  $("history-section").hidden = state.history.length === 0;
  $("guess-count").textContent = state.history.length ? `(${state.history.length})` : "";
}

function renderHints() {
  const used = state.hints.length;
  $("hints").replaceChildren(...state.hints.map((h) => el("li", null, h)));
  $("hints").hidden = used === 0;
  const btn = $("hint-btn");
  const left = state.hintTotal === null ? null : state.hintTotal - used;
  btn.hidden = state.status !== "playing" || left === 0;
  btn.textContent = used === 0 ? "Need a hint?" : `Another hint${left ? ` (${left} left)` : ""}`;
}

function renderResult() {
  const over = state.status !== "playing";
  $("result").hidden = !over;
  $("guess-form").hidden = over;
  $("giveup-btn").hidden = over;
  $("headword").classList.toggle("done", over);
  if (!over) return;

  const n = state.history.length;
  if (state.status === "won") {
    $("result-kicker").textContent = n <= 2 ? "Brilliant." : n <= 6 ? "Well defined." : "Got there.";
    const hints = state.hints.length ? ` with ${hintCount(state.hints.length)}` : "";
    $("result-stats").textContent = `Defined in ${guessCount(n)}${hints}.`;
  } else {
    $("result-kicker").textContent = "Here's the definition.";
    const best = Math.max(...state.history.map((h) => h.score));
    $("result-stats").textContent = n
      ? `Your closest was ${best}/100 in ${guessCount(n)}.`
      : "";
  }
  const other = MODES.find((m) => m !== mode);
  $("other-btn").hidden = kind !== "daily" || otherDailyDone(other);
  $("other-btn").textContent = `Play today's ${other} puzzle`;
  $("next-btn").textContent = kind === "practice" ? "Next practice puzzle" : "Play a practice puzzle";
  $("official").replaceChildren(el("strong", null, puzzle.word), " ", el("em", null, puzzle.partOfSpeech), ` ${state.definition}`);
}

function render() {
  $("headword").textContent = puzzle.word;
  $("pos").textContent = puzzle.partOfSpeech;
  $("prompt").replaceChildren("What does ", el("em", null, puzzle.word), " mean? Write a definition.");
  $("edition").textContent = kind === "daily"
    ? `No. ${puzzle.number} · ${new Date().toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}`
    : "Practice puzzle";
  for (const m of MODES) $(`mode-${m}`).setAttribute("aria-pressed", String(m === mode));
  $("kind-daily").setAttribute("aria-pressed", String(kind === "daily"));
  $("kind-practice").setAttribute("aria-pressed", String(kind === "practice"));
  renderHints();
  renderFeedback();
  renderHistory();
  renderResult();
}

// ---------- actions ----------

function flash(text) {
  const box = $("feedback");
  box.hidden = false;
  box.replaceChildren(el("p", "verdict", text));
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

async function submitGuess(e) {
  e.preventDefault();
  if (state.status !== "playing") return;
  const input = $("guess-input");
  const button = $("guess-btn");
  const text = input.value.trim().replace(/\s+/g, " ");
  if (!/[A-Za-z]/.test(text)) {
    flash("Type a definition first.");
    return;
  }

  button.disabled = true;
  button.textContent = "…";
  try {
    const res = await api(`/${puzzle.id}/guess`, { text });
    if (res.usedWord) {
      flash(`You can't use “${puzzle.word}” in its own definition.`);
      return;
    }
    state.history.push({ text, correct: res.correct, score: res.score, tooShort: res.tooShort, closest: res.closest, nearby: res.nearby });
    if (res.correct) {
      state.status = "won";
      state.definition = res.definition;
    }
    saveState();
    input.value = "";
    render();
    if (state.status === "playing") input.focus();
  } catch (err) {
    flash(err.message);
  } finally {
    button.disabled = false;
    button.textContent = "Guess";
  }
}

async function takeHint() {
  if (state.status !== "playing") return;
  const btn = $("hint-btn");
  btn.disabled = true;
  try {
    const res = await api(`/${puzzle.id}/hints/${state.hints.length + 1}`);
    state.hints.push(res.hint);
    state.hintTotal = res.total;
    saveState();
    renderHints();
  } catch (err) {
    toast(err.message);
  } finally {
    btn.disabled = false;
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
    render();
  } catch (err) {
    toast(err.message);
  }
}

function shareText() {
  const title = kind === "daily" ? `Defino ${capitalize(mode)} #${puzzle.number}` : `Defino ${capitalize(mode)} (practice)`;
  let outcome = state.status === "won" ? guessCount(state.history.length) : "gave up";
  if (state.hints.length) outcome += ` · 💡${state.hints.length}`;
  const trail = state.history.map((h) => (h.correct ? "✅" : `${scoreEmoji(h)}${h.score}`)).join(" → ");
  return `${title} · ${puzzle.word} · ${outcome}\n${trail}`;
}

async function share() {
  try {
    await navigator.clipboard.writeText(shareText());
    toast("Copied to clipboard");
  } catch {
    toast("Couldn't copy");
  }
}

/** A random practice puzzle in the given difficulty (by default the current one). */
async function goPractice(m = mode) {
  try {
    localStorage.setItem("defino:mode", m);
    const next = await api(`/random?mode=${m}&exclude=${puzzle?.id ?? ""}`);
    location.search = `?p=${next.id}`;
  } catch (err) {
    toast(err.message);
  }
}

/** Whether today's daily in the other mode is finished, as far as this browser knows. */
function otherDailyDone(other) {
  const id = localStorage.getItem(`defino:daily:${other}:${localDate()}`);
  if (!id) return false;
  try {
    return JSON.parse(localStorage.getItem(storageKey(id)))?.status !== "playing";
  } catch {
    return false;
  }
}

function goDaily(m) {
  localStorage.setItem("defino:mode", m);
  location.search = m === "easy" ? "" : `?mode=${m}`;
}

/** Up arrow in an empty box recalls the last guess, so it's easy to tweak. */
function onGuessKeydown(e) {
  if (e.key === "ArrowUp" && !e.target.value && state.history.length) {
    e.preventDefault();
    e.target.value = state.history[state.history.length - 1].text;
  }
}

// ---------- boot ----------

async function init() {
  $("guess-form").addEventListener("submit", submitGuess);
  $("guess-input").addEventListener("keydown", onGuessKeydown);
  $("giveup-btn").addEventListener("click", giveUp);
  $("share-btn").addEventListener("click", share);
  $("next-btn").addEventListener("click", () => goPractice());
  $("hint-btn").addEventListener("click", takeHint);
  $("kind-daily").addEventListener("click", () => { if (kind !== "daily") goDaily(mode); });
  $("kind-practice").addEventListener("click", () => { if (kind !== "practice") goPractice(); });
  // Switching difficulty keeps you in the same kind of puzzle: daily stays daily, practice practice.
  for (const m of MODES) {
    $(`mode-${m}`).addEventListener("click", () => {
      if (m === mode) return;
      if (kind === "practice") goPractice(m);
      else goDaily(m);
    });
  }
  $("other-btn").addEventListener("click", () => goDaily(MODES.find((m) => m !== mode)));
  $("help-btn").addEventListener("click", () => $("help").showModal());

  const params = new URLSearchParams(location.search);
  const practiceId = params.get("p");
  const asked = params.get("mode");
  mode = MODES.includes(asked) ? asked : (params.has("mode") ? "easy" : localStorage.getItem("defino:mode")) || "easy";
  if (!MODES.includes(mode)) mode = "easy";
  try {
    if (practiceId !== null) {
      kind = "practice";
      puzzle = await api(`/${encodeURIComponent(practiceId)}`);
      mode = puzzle.mode;
    } else {
      puzzle = await api(`/daily?mode=${mode}&date=${localDate()}`);
      localStorage.setItem(`defino:daily:${mode}:${localDate()}`, puzzle.id);
    }
    localStorage.setItem("defino:mode", mode);
  } catch {
    $("prompt").textContent = "Couldn't load the puzzle. Please try again in a moment.";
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
