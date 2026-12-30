import {
  BloodWasiTts,
  analyzeTeacherNotes,
  formatCompactKiB,
  transliterateGujlish,
} from "./wasi_tts.js";

const FALLBACK_KB = {
  presets: [
    {
      id: "greeting-weather",
      label: "Warm Greeting",
      script_badge: "ગુજરાતી",
      text: "કેમ છો? મજામાં? આજે હવામાન બહુ સરસ છે.",
      gujarati: "કેમ છો? મજામાં? આજે હવામાન બહુ સરસ છે.",
      natural_en: "How are you? Doing great? The weather is really lovely today.",
      literal_trap_en: "Why are you? Inside enjoyment? Today climate very nice is.",
    },
    {
      id: "gujlish-mota-bhai",
      label: "Gujlish Greeting",
      script_badge: "Gujlish",
      text: "Kem Cho Mota Bhai",
      gujarati: "કેમ છો મોટા ભાઈ",
      natural_en: "How are you, big brother?",
      literal_trap_en: "Why are you older brother?",
    },
    {
      id: "gujlish-sleepy",
      label: "Sleepy Commute",
      script_badge: "Gujlish",
      text: "Mane bauj ungh aave chhe, Ghare Kyare pohchisu?",
      gujarati: "મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?",
      natural_en: "I'm feeling really sleepy — when will we reach home?",
      literal_trap_en: "To me very much sleep is coming, at home when will we arrive?",
    },
    {
      id: "chai-ganthiya",
      label: "Chai & Ganthiya",
      script_badge: "ગુજરાતી",
      text: "ચાલો, ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!",
      gujarati: "ચાલો, ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!",
      natural_en: "Come on, let's go have piping hot tea and crispy ganthiya!",
      literal_trap_en: "Come on, let's go eat hot tea and tumors / tubers!",
    },
    {
      id: "twenty-kb-model",
      label: "20 KB Voice Intro",
      script_badge: "ગુજરાતી",
      text: "નમસ્તે, હું વીસ કિલોબાઇટનું ગુજરાતી વોઇસ મોડેલ છું.",
      gujarati: "નમસ્તે, હું વીસ કિલોબાઇટનું ગુજરાતી વોઇસ મોડેલ છું.",
      natural_en: "Namaste, I am a twenty-kilobyte Gujarati voice model.",
      literal_trap_en: "Hello, I am a Gujarati voice model of twenty kilowbyte / 20 kg.",
    },
  ],
  gujlish_markers: ["kem", "cho", "chho", "che", "chhe", "mota", "bhai", "mane", "bauj", "ungh", "aave", "ghare", "kyare", "pohchisu", "chalo", "majama", "ganthiya"],
  gujlish_map: {
    kem: "કેમ", cho: "છો", chho: "છો", che: "છે", chhe: "છે", mota: "મોટા", bhai: "ભાઈ",
    mane: "મને", bauj: "બહુ જ", ungh: "ઊંઘ", aave: "આવે", ghare: "ઘરે", kyare: "ક્યારે", pohchisu: "પહોંચીશું",
  },
  teaching_idioms: [],
  cultural_entities: [],
};

const tts = new BloodWasiTts({
  wasmUrl: new URL("./smol_gujju_tts.wasm.gz", import.meta.url),
  fallbackWasmUrl: new URL("./smol_gujju_tts.wasm", import.meta.url),
});

const state = {
  kb: FALLBACK_KB,
  lastResult: null,
  audioCtx: null,
  audioBuffer: null,
  activeSource: null,
  isPlaying: false,
  playStartedAtCtxTime: 0,
  playOffsetSec: 0,
  rafId: 0,
  wavBlobUrl: null,
  imaBlobUrl: null,
};

// DOM Elements
const els = {
  wasmBadge: document.getElementById("wasm-size-badge"),
  wasmBadgeText: document.getElementById("wasm-badge-text"),
  themeToggleBtn: document.getElementById("theme-toggle-btn"),
  presetStrip: document.getElementById("preset-strip"),
  form: document.getElementById("tts-form"),
  textarea: document.getElementById("tts-input"),
  charCount: document.getElementById("char-count"),
  gujlishPill: document.getElementById("gujlish-pill"),
  gujlishPreviewText: document.getElementById("gujlish-preview-text"),
  applyGujaratiBtn: document.getElementById("apply-gujarati-btn"),
  playBtn: document.getElementById("play-btn"),
  playBtnLabel: document.getElementById("play-btn-label"),
  stopBtn: document.getElementById("stop-btn"),
  downloadWavBtn: document.getElementById("download-wav-btn"),
  downloadWavLabel: document.getElementById("download-wav-label"),
  downloadImaBtn: document.getElementById("download-ima-btn"),
  metricSynthMs: document.getElementById("metric-synth-ms"),
  metricRtf: document.getElementById("metric-rtf"),
  metricAudioSpec: document.getElementById("metric-audio-spec"),
  timeReadout: document.getElementById("time-readout"),
  canvas: document.getElementById("waveform-canvas"),
  errorBanner: document.getElementById("error-banner"),
  liveAnnouncer: document.getElementById("sr-announcer"),
  contrastContainer: document.getElementById("contrast-container"),
  naturalEnText: document.getElementById("natural-en-text"),
  literalTrapText: document.getElementById("literal-trap-text"),
  idiomList: document.getElementById("idiom-list"),
  idiomCountBadge: document.getElementById("idiom-count-badge"),
  pronSayIt: document.getElementById("pron-say-it"),
  pronIpa: document.getElementById("pron-ipa"),
  pron42p: document.getElementById("pron-42p"),
  wordDrillStrip: document.getElementById("word-drill-strip"),
  tipsList: document.getElementById("tips-list"),
};

function getSelectedVoice() {
  const checked = document.querySelector('input[name="voice"]:checked');
  return checked && checked.value === "male" ? "male" : "female";
}

function showError(msg) {
  if (!msg) {
    els.errorBanner.hidden = true;
    els.errorBanner.textContent = "";
    return;
  }
  els.errorBanner.textContent = msg;
  els.errorBanner.hidden = false;
}

function announcePolite(msg) {
  if (!els.liveAnnouncer) return;
  els.liveAnnouncer.textContent = "";
  window.setTimeout(() => {
    els.liveAnnouncer.textContent = msg;
  }, 40);
}

/* ============================================================================
 * Dark / Light Theme Toggle (Modern Web Guidance two-state override pattern)
 * ============================================================================ */

function initThemeToggle() {
  const meta = document.querySelector('meta[name="color-scheme"]');
  const mql = window.matchMedia("(prefers-color-scheme: dark)");

  const getRenderedScheme = () => {
    const content = meta?.content || "light dark";
    if (content === "dark" || content === "light") return content;
    return mql.matches ? "dark" : "light";
  };

  els.themeToggleBtn.addEventListener("click", () => {
    const current = getRenderedScheme();
    const target = current === "dark" ? "light" : "dark";
    const systemPref = mql.matches ? "dark" : "light";

    try {
      if (target === systemPref) {
        localStorage.removeItem("color-scheme");
        meta.content = "light dark";
      } else {
        localStorage.setItem("color-scheme", target);
        meta.content = target;
      }
    } catch {
      meta.content = target;
    }
    drawWaveform(getCurrentPlayProgress());
  });

  mql.addEventListener("change", () => {
    drawWaveform(getCurrentPlayProgress());
  });

  window.addEventListener("storage", (e) => {
    if (e.key === "color-scheme" && meta) {
      meta.content = e.newValue === "light" || e.newValue === "dark" ? e.newValue : "light dark";
      drawWaveform(getCurrentPlayProgress());
    }
  });
}

/* ============================================================================
 * Web Audio API Playback & Interactive <canvas> Waveform Visualizer
 * ============================================================================ */

function ensureAudioContext() {
  if (!state.audioCtx) {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    state.audioCtx = new Ctx();
  }
  if (state.audioCtx.state === "suspended") {
    state.audioCtx.resume();
  }
  return state.audioCtx;
}

function stopPlayback() {
  if (state.rafId) {
    cancelAnimationFrame(state.rafId);
    state.rafId = 0;
  }
  if (state.activeSource) {
    try {
      state.activeSource.onended = null;
      state.activeSource.stop();
      state.activeSource.disconnect();
    } catch {}
    state.activeSource = null;
  }
  state.isPlaying = false;
  state.playOffsetSec = 0;
  els.playBtnLabel.textContent = "Synthesize & Play";
  els.stopBtn.setAttribute("aria-disabled", "true");
  updateTimeReadout(0);
  drawWaveform(0);
}

function getCurrentPlayProgress() {
  if (!state.isPlaying || !state.audioCtx || !state.audioBuffer) return 0;
  const elapsed = state.playOffsetSec + (state.audioCtx.currentTime - state.playStartedAtCtxTime);
  const dur = state.audioBuffer.duration || 1;
  return Math.min(1, Math.max(0, elapsed / dur));
}

function updateTimeReadout(progress) {
  const dur = state.lastResult ? state.lastResult.durationSec : 0;
  const cur = dur * Math.min(1, Math.max(0, progress));
  els.timeReadout.textContent = `${cur.toFixed(2)}s / ${dur.toFixed(2)}s`;
}

async function playCurrentResult(offsetSec = 0) {
  if (!state.lastResult) return;
  const ctx = ensureAudioContext();
  stopPlayback();

  if (!state.audioBuffer) {
    state.audioBuffer = await tts.decodeToAudioBuffer(ctx, state.lastResult);
  }

  const clampedOffset = Math.max(0, Math.min(offsetSec, Math.max(0, state.audioBuffer.duration - 0.02)));
  const src = ctx.createBufferSource();
  src.buffer = state.audioBuffer;
  src.connect(ctx.destination);

  state.activeSource = src;
  state.isPlaying = true;
  state.playOffsetSec = clampedOffset;
  state.playStartedAtCtxTime = ctx.currentTime;
  els.playBtnLabel.textContent = "Replay Speech";
  els.stopBtn.setAttribute("aria-disabled", "false");

  src.onended = () => {
    if (state.activeSource === src) {
      state.activeSource = null;
      state.isPlaying = false;
      state.playOffsetSec = 0;
      if (state.rafId) cancelAnimationFrame(state.rafId);
      state.rafId = 0;
      els.stopBtn.setAttribute("aria-disabled", "true");
      updateTimeReadout(1);
      drawWaveform(1);
    }
  };

  src.start(0, clampedOffset);

  const tick = () => {
    if (!state.isPlaying) return;
    const prog = getCurrentPlayProgress();
    updateTimeReadout(prog);
    drawWaveform(prog);
    state.rafId = requestAnimationFrame(tick);
  };
  state.rafId = requestAnimationFrame(tick);
}

function drawWaveform(progress = 0) {
  const canvas = els.canvas;
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const width = Math.max(200, Math.floor(rect.width));
  const height = Math.max(80, Math.floor(rect.height));

  if (canvas.width !== Math.floor(width * dpr) || canvas.height !== Math.floor(height * dpr)) {
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
  }

  const ctx = canvas.getContext("2d");
  ctx.save();
  ctx.scale(dpr, dpr);

  const styles = getComputedStyle(document.documentElement);
  const bg = styles.getPropertyValue("--wave-bg").trim() || "#efe9dc";
  const gridColor = styles.getPropertyValue("--wave-grid").trim() || "#d7cebe";
  const idleColor = styles.getPropertyValue("--wave-idle").trim() || "#6b6155";
  const playedColor = styles.getPropertyValue("--wave-played").trim() || "#b83a14";

  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, width, height);

  const midY = height / 2;
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, midY);
  ctx.lineTo(width, midY);
  ctx.stroke();

  const samples = state.lastResult?.samples;
  if (!samples || samples.length === 0) {
    ctx.restore();
    return;
  }

  const barStep = 4;
  const barWidth = 2.4;
  const numBars = Math.max(24, Math.floor((width - 8) / barStep));
  const samplesPerBar = Math.max(1, Math.floor(samples.length / numBars));
  const maxAmp = Math.max(0.18, state.lastResult.peak || 0.5);

  for (let b = 0; b < numBars; b++) {
    const start = b * samplesPerBar;
    const end = Math.min(samples.length, start + samplesPerBar);
    let localPeak = 0;
    for (let i = start; i < end; i++) {
      const a = Math.abs(samples[i]);
      if (a > localPeak) localPeak = a;
    }
    const norm = Math.min(1, localPeak / maxAmp);
    const barHeight = Math.max(2, norm * (height * 0.84));
    const x = 4 + b * barStep;
    const y = midY - barHeight / 2;
    const barRatio = (b + 0.5) / numBars;

    ctx.fillStyle = progress > 0 && barRatio <= progress ? playedColor : idleColor;
    ctx.beginPath();
    if (typeof ctx.roundRect === "function") {
      ctx.roundRect(x, y, barWidth, barHeight, 1.2);
    } else {
      ctx.rect(x, y, barWidth, barHeight);
    }
    ctx.fill();
  }

  if (progress > 0 && progress < 1) {
    const playX = 4 + progress * (numBars * barStep);
    ctx.strokeStyle = playedColor;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(playX, 4);
    ctx.lineTo(playX, height - 4);
    ctx.stroke();
  }

  ctx.restore();
}

/* ============================================================================
 * Download Blob Helpers (16 kHz PCM .wav & optional 4x IMA-ADPCM .ima.wav)
 * ============================================================================ */

function updateDownloadLinks(text, result) {
  if (state.wavBlobUrl) {
    URL.revokeObjectURL(state.wavBlobUrl);
    state.wavBlobUrl = null;
  }
  if (state.imaBlobUrl) {
    URL.revokeObjectURL(state.imaBlobUrl);
    state.imaBlobUrl = null;
  }

  const wavBlob = new Blob([result.wavBytes], { type: "audio/wav" });
  state.wavBlobUrl = URL.createObjectURL(wavBlob);
  els.downloadWavBtn.href = state.wavBlobUrl;
  els.downloadWavBtn.download = `smol_gujju_${result.voice}_16khz.wav`;
  els.downloadWavBtn.removeAttribute("aria-disabled");
  els.downloadWavLabel.textContent = `Download .wav (${formatCompactKiB(result.wavBytes.byteLength)})`;

  try {
    const imaRes = tts.synthesizeSync(text, { voice: result.voice, ima: true });
    const imaBlob = new Blob([imaRes.wavBytes], { type: "audio/wav" });
    state.imaBlobUrl = URL.createObjectURL(imaBlob);
    els.downloadImaBtn.href = state.imaBlobUrl;
    els.downloadImaBtn.download = `smol_gujju_${result.voice}_adpcm.ima.wav`;
    els.downloadImaBtn.removeAttribute("aria-disabled");
    els.downloadImaBtn.textContent = `4× ADPCM (${formatCompactKiB(imaRes.wavBytes.byteLength)})`;
  } catch {
    els.downloadImaBtn.setAttribute("aria-disabled", "true");
  }
}

/* ============================================================================
 * Teacher / Idiom Breakdown & 42-Phoneme G2P UI Renderer
 * ============================================================================ */

function updatePresetActiveState(currentText) {
  const clean = currentText.trim();
  for (const btn of els.presetStrip.querySelectorAll(".preset-btn")) {
    const isMatch = btn.dataset.presetText === clean;
    btn.setAttribute("aria-pressed", isMatch ? "true" : "false");
  }
}

function renderTeacherPanel(text) {
  const raw = String(text ?? "").trim();
  els.charCount.textContent = `${Array.from(raw).length} chars`;
  updatePresetActiveState(raw);

  const analysis = analyzeTeacherNotes(raw, state.kb);

  // 1. Live Gujlish detection & Gujarati script preview
  if (analysis.wasGujlish && analysis.gujaratiScript) {
    els.gujlishPreviewText.textContent = analysis.gujaratiScript;
    els.gujlishPill.hidden = false;
  } else {
    els.gujlishPill.hidden = true;
  }

  // 2. Natural vs Naive Literal translation card (for presets / matched phrases)
  if (analysis.matchedPreset) {
    els.naturalEnText.textContent = analysis.matchedPreset.natural_en;
    els.literalTrapText.textContent = analysis.matchedPreset.literal_trap_en;
    els.contrastContainer.hidden = false;
  } else {
    els.contrastContainer.hidden = true;
  }

  // 3. Idiom & Cultural Nuance items
  els.idiomList.replaceChildren();
  if (analysis.notes.length > 0) {
    els.idiomCountBadge.textContent = `${analysis.notes.length} matched`;
    for (const note of analysis.notes) {
      const li = document.createElement("li");
      li.className = "idiom-item";

      const head = document.createElement("div");
      head.className = "idiom-head";

      const phraseEl = document.createElement("span");
      phraseEl.className = "idiom-phrase gu-script";
      phraseEl.lang = "gu";
      phraseEl.textContent = note.phrase;

      const glossEl = document.createElement("span");
      glossEl.className = "idiom-gloss";

      const badEl = document.createElement("span");
      badEl.className = "gloss-bad";
      badEl.textContent = note.literal;

      const goodEl = document.createElement("span");
      goodEl.className = "gloss-good";
      goodEl.textContent = `→ ${note.natural}`;

      glossEl.append(badEl, goodEl);
      head.append(phraseEl, glossEl);

      const why = document.createElement("p");
      why.className = "idiom-why";
      why.textContent = note.explanation;

      li.append(head, why);
      els.idiomList.appendChild(li);
    }
  } else {
    els.idiomCountBadge.textContent = "Try an idiom";
    const li = document.createElement("li");
    li.className = "idiom-item";
    const p = document.createElement("p");
    p.className = "idiom-why";
    p.textContent =
      "Type or pick a Gujarati / Gujlish phrase with idioms or snacks (e.g. 'કેમ છો', 'મજામાં', 'ઊંઘ આવે છે', 'ગાંઠિયા', 'ફાફડા-જલેબી', 'માથું ના ખા') to see literal-vs-natural MT traps.";
    li.appendChild(p);
    els.idiomList.appendChild(li);
  }

  // 4. 42-Phoneme G2P Pronunciation Coach & clickable word drills
  const pron = analysis.pronunciation;
  els.pronSayIt.textContent = pron.learnerGuide || "—";
  els.pronIpa.textContent = pron.ipa || "—";
  els.pron42p.textContent = pron.compact42p || "—";

  els.wordDrillStrip.replaceChildren();
  for (const w of pron.words.slice(0, 14)) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "word-chip-btn";
    btn.setAttribute("aria-label", `Pronounce word ${w.word} (${w.phonetic})`);

    const guSpan = document.createElement("span");
    guSpan.className = "word-chip-gu";
    guSpan.lang = "gu";
    guSpan.textContent = w.word;

    const phSpan = document.createElement("span");
    phSpan.className = "word-chip-ph";
    phSpan.textContent = w.phonetic;

    btn.append(guSpan, phSpan);
    btn.addEventListener("click", () => {
      runSynthesis(w.word, { autoPlay: true, updateMainDownload: false });
    });
    els.wordDrillStrip.appendChild(btn);
  }

  els.tipsList.replaceChildren();
  for (const tip of pron.tips) {
    const li = document.createElement("li");
    li.textContent = tip;
    els.tipsList.appendChild(li);
  }
}

/* ============================================================================
 * Core Synthesis Orchestration
 * ============================================================================ */

async function runSynthesis(inputText, { autoPlay = true, updateMainDownload = true } = {}) {
  const text = String(inputText ?? "").trim();
  showError("");
  if (!text) {
    showError("Please enter Gujarati script or Romanized Gujlish text first.");
    els.textarea.focus();
    return;
  }

  const voice = getSelectedVoice();
  els.wasmBadge.dataset.state = "busy";
  stopPlayback();

  try {
    const res = await tts.synthesize(text, { voice });
    state.lastResult = res;
    state.audioBuffer = null;

    els.wasmBadge.dataset.state = "ready";
    els.metricSynthMs.textContent = `${res.synthMs.toFixed(1)} ms`;
    els.metricRtf.textContent = `${Math.round(res.realtimeFactor)}× realtime`;
    els.metricAudioSpec.textContent = `${res.durationSec.toFixed(2)}s · 16 kHz PCM · ${res.peakDb.toFixed(1)} dBFS`;
    updateTimeReadout(0);
    drawWaveform(0);

    if (updateMainDownload) {
      updateDownloadLinks(text, res);
    }

    announcePolite(
      `Synthesized ${res.durationSec.toFixed(1)} seconds of ${voice} Gujarati speech in ${res.synthMs.toFixed(1)} milliseconds.`
    );

    if (autoPlay) {
      await playCurrentResult(0);
    }
  } catch (err) {
    els.wasmBadge.dataset.state = "error";
    showError(err instanceof Error ? err.message : String(err));
  }
}

function buildPresetButtons(presets) {
  els.presetStrip.replaceChildren();
  for (const preset of presets) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "preset-btn";
    btn.id = `preset-${preset.id}`;
    btn.dataset.presetText = preset.text;
    btn.setAttribute("aria-pressed", "false");

    const tag = document.createElement("span");
    tag.className = "preset-tag";
    tag.textContent = preset.script_badge;

    const label = document.createElement("span");
    if (preset.script_badge === "ગુજરાતી") {
      label.lang = "gu";
      label.className = "gu-script";
    }
    label.textContent = preset.text;

    btn.append(tag, label);
    btn.addEventListener("click", () => {
      els.textarea.value = preset.text;
      renderTeacherPanel(preset.text);
      runSynthesis(preset.text, { autoPlay: true });
    });
    els.presetStrip.appendChild(btn);
  }
}

async function bootstrap() {
  initThemeToggle();

  // Load compact Teacher KB via relative URL (fallback already populated)
  try {
    const kbResp = await fetch(new URL("./taste_kb_mini.json", import.meta.url));
    if (kbResp.ok) {
      state.kb = await kbResp.json();
    }
  } catch {
    // Offline file:// fallback remains active
  }

  buildPresetButtons(state.kb.presets || FALLBACK_KB.presets);
  renderTeacherPanel(els.textarea.value);

  // Event bindings
  els.textarea.addEventListener("input", () => {
    showError("");
    renderTeacherPanel(els.textarea.value);
  });

  // IME-safe Ctrl/Cmd + Enter shortcut
  els.textarea.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !e.isComposing) {
      e.preventDefault();
      runSynthesis(els.textarea.value, { autoPlay: true });
    }
  });

  els.applyGujaratiBtn.addEventListener("click", () => {
    const converted = transliterateGujlish(els.textarea.value, state.kb);
    if (converted) {
      els.textarea.value = converted;
      renderTeacherPanel(converted);
      runSynthesis(converted, { autoPlay: false });
    }
  });

  els.form.addEventListener("submit", (e) => {
    e.preventDefault();
    runSynthesis(els.textarea.value, { autoPlay: true });
  });

  for (const radio of document.querySelectorAll('input[name="voice"]')) {
    radio.addEventListener("change", () => {
      if (tts.module && els.textarea.value.trim()) {
        runSynthesis(els.textarea.value, { autoPlay: false });
      }
    });
  }

  els.stopBtn.addEventListener("click", () => {
    if (els.stopBtn.getAttribute("aria-disabled") === "true") return;
    stopPlayback();
  });

  for (const dlLink of [els.downloadWavBtn, els.downloadImaBtn]) {
    dlLink.addEventListener("click", (e) => {
      if (dlLink.getAttribute("aria-disabled") === "true") {
        e.preventDefault();
      }
    });
  }

  // Click anywhere on waveform canvas to seek & play from that position
  els.canvas.addEventListener("click", (e) => {
    if (!state.lastResult) return;
    const rect = els.canvas.getBoundingClientRect();
    const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(1, rect.width)));
    playCurrentResult(ratio * state.lastResult.durationSec);
  });

  if (typeof ResizeObserver === "function") {
    const ro = new ResizeObserver(() => drawWaveform(getCurrentPlayProgress()));
    ro.observe(els.canvas);
  }

  // Preload & compile Blood WASI .wasm.gz immediately and pre-synthesize the initial preset silently
  try {
    const stats = await tts.init();
    const gzKiB = (stats.transferBytes / 1024).toFixed(1);
    const rawKiB = (stats.wasmBytes / 1024).toFixed(1);
    els.wasmBadge.dataset.state = "ready";
    els.wasmBadgeText.textContent = `${gzKiB} KiB .wasm.gz (${stats.transferBytes.toLocaleString("en-US")} B → ${rawKiB} KiB WASI)`;

    await runSynthesis(els.textarea.value, { autoPlay: false });
  } catch (err) {
    els.wasmBadge.dataset.state = "error";
    els.wasmBadgeText.textContent = "WASI load failed";
    showError(err instanceof Error ? err.message : String(err));
  }
}

bootstrap();
