/**
 * Zero-dependency WebAssembly WASI (wasi_snapshot_preview1) runtime, WAV parser,
 * Web Audio decoder, and 42-phoneme Gujarati G2P / Teacher analyzer for
 * smol-gujju-translator's Blood-compiled dual-voice TTS engine.
 *
 * Works identically in modern browsers and Node.js 20+ using relative URLs.
 */

const WASI_ESUCCESS = 0;
const WASI_EBADF = 8;
const WASI_EINVAL = 28;
const WASI_ENOSYS = 52;
const WASI_ESPIPE = 70;

const TEXT_ENCODER = new TextEncoder();
const TEXT_DECODER = new TextDecoder("utf-8", { fatal: false });

export class WasiProcExit extends Error {
  constructor(code) {
    super(`WASI proc_exit(${code})`);
    this.name = "WasiProcExit";
    this.code = code >>> 0;
  }
}

export function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return "0 B";
  if (bytes < 1024) return `${bytes} B`;
  const kib = bytes / 1024;
  return `${kib.toFixed(1)} KiB (${bytes.toLocaleString("en-US")} B)`;
}

export function formatCompactKiB(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return "0 KiB";
  return `${(bytes / 1024).toFixed(1)} KiB`;
}

function concatChunks(chunks, totalBytes) {
  const out = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    out.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return out;
}

/**
 * Decompresses gzip bytes via native DecompressionStream('gzip') when the
 * RFC-1952 magic header (0x1f 0x8b) is present. Passes already-decompressed
 * WebAssembly bytes (\0asm) straight through so static hosts with or without
 * Content-Encoding: gzip work identically.
 */
export async function gunzipIfNeeded(rawBytes) {
  const u8 = rawBytes instanceof Uint8Array ? rawBytes : new Uint8Array(rawBytes);
  if (u8.byteLength >= 2 && u8[0] === 0x1f && u8[1] === 0x8b) {
    if (typeof DecompressionStream !== "function") {
      throw new Error("This browser lacks DecompressionStream('gzip') support.");
    }
    const stream = new Blob([u8]).stream().pipeThrough(new DecompressionStream("gzip"));
    const ab = await new Response(stream).arrayBuffer();
    return new Uint8Array(ab);
  }
  return u8;
}

/**
 * Creates a clean, memory-grow-safe wasi_snapshot_preview1 import table
 * wiring UTF-8 stdin (fd=0), binary WAV stdout (fd=1), and UTF-8 stderr (fd=2).
 */
export function createWasiPreview1({ stdinBytes, args = ["smol_gujju_tts"] }) {
  let memoryRef = null;
  let stdinOffset = 0;
  const stdoutChunks = [];
  let stdoutTotal = 0;
  const stderrChunks = [];
  let stderrTotal = 0;

  const encodedArgs = args.map((a) => {
    const body = TEXT_ENCODER.encode(String(a));
    const nulTerminated = new Uint8Array(body.byteLength + 1);
    nulTerminated.set(body, 0);
    return nulTerminated;
  });
  const totalArgBytes = encodedArgs.reduce((acc, b) => acc + b.byteLength, 0);

  const memView = () => {
    if (!memoryRef) throw new Error("WASI memory not bound");
    return new DataView(memoryRef.buffer);
  };
  const memBytes = () => {
    if (!memoryRef) throw new Error("WASI memory not bound");
    return new Uint8Array(memoryRef.buffer);
  };

  const syscalls = {
    args_sizes_get(argcPtr, argvBufSizePtr) {
      const dv = memView();
      dv.setUint32(argcPtr, encodedArgs.length, true);
      dv.setUint32(argvBufSizePtr, totalArgBytes, true);
      return WASI_ESUCCESS;
    },

    args_get(argvPtr, argvBufPtr) {
      const dv = memView();
      const u8 = memBytes();
      let bufOffset = argvBufPtr >>> 0;
      for (let i = 0; i < encodedArgs.length; i++) {
        dv.setUint32(argvPtr + i * 4, bufOffset, true);
        u8.set(encodedArgs[i], bufOffset);
        bufOffset += encodedArgs[i].byteLength;
      }
      return WASI_ESUCCESS;
    },

    environ_sizes_get(countPtr, bufSizePtr) {
      const dv = memView();
      dv.setUint32(countPtr, 0, true);
      dv.setUint32(bufSizePtr, 0, true);
      return WASI_ESUCCESS;
    },

    environ_get() {
      return WASI_ESUCCESS;
    },

    clock_res_get(_clockId, resPtr) {
      memView().setBigUint64(resPtr, 1000n, true);
      return WASI_ESUCCESS;
    },

    clock_time_get(clockId, _precision, timePtr) {
      const nowMs = clockId === 0 ? Date.now() : performance.now();
      const ns = BigInt(Math.max(0, Math.round(nowMs * 1e6)));
      memView().setBigUint64(timePtr, ns, true);
      return WASI_ESUCCESS;
    },

    fd_read(fd, iovsPtr, iovsLen, nreadPtr) {
      if (fd !== 0) return WASI_EBADF;
      const dv = memView();
      const u8 = memBytes();
      let totalRead = 0;
      for (let i = 0; i < iovsLen; i++) {
        const ptr = dv.getUint32(iovsPtr + i * 8, true);
        const len = dv.getUint32(iovsPtr + i * 8 + 4, true);
        if (len === 0) continue;
        const avail = stdinBytes.byteLength - stdinOffset;
        if (avail <= 0) break;
        const toCopy = Math.min(len, avail);
        u8.set(stdinBytes.subarray(stdinOffset, stdinOffset + toCopy), ptr);
        stdinOffset += toCopy;
        totalRead += toCopy;
        if (toCopy < len) break;
      }
      dv.setUint32(nreadPtr, totalRead, true);
      return WASI_ESUCCESS;
    },

    fd_write(fd, iovsPtr, iovsLen, nwrittenPtr) {
      if (fd !== 1 && fd !== 2) return WASI_EBADF;
      const dv = memView();
      const u8 = memBytes();
      let totalWritten = 0;
      for (let i = 0; i < iovsLen; i++) {
        const ptr = dv.getUint32(iovsPtr + i * 8, true);
        const len = dv.getUint32(iovsPtr + i * 8 + 4, true);
        if (len === 0) continue;
        const copy = u8.slice(ptr, ptr + len);
        if (fd === 1) {
          stdoutChunks.push(copy);
          stdoutTotal += len;
        } else {
          stderrChunks.push(copy);
          stderrTotal += len;
        }
        totalWritten += len;
      }
      dv.setUint32(nwrittenPtr, totalWritten, true);
      return WASI_ESUCCESS;
    },

    fd_fdstat_get(fd, statPtr) {
      if (fd < 0 || fd > 2) return WASI_EBADF;
      const u8 = memBytes();
      u8.fill(0, statPtr, statPtr + 24);
      // Character / pipe stdio stream filetype = 2
      u8[statPtr] = 2;
      return WASI_ESUCCESS;
    },

    fd_fdstat_set_flags(fd) {
      return fd >= 0 && fd <= 2 ? WASI_ESUCCESS : WASI_EBADF;
    },

    fd_prestat_get() {
      return WASI_EBADF;
    },

    fd_prestat_dir_name() {
      return WASI_EBADF;
    },

    fd_close(fd) {
      return fd >= 0 && fd <= 2 ? WASI_ESUCCESS : WASI_EBADF;
    },

    fd_seek(fd) {
      return fd >= 0 && fd <= 2 ? WASI_ESPIPE : WASI_EBADF;
    },

    fd_tell(fd) {
      return fd >= 0 && fd <= 2 ? WASI_ESPIPE : WASI_EBADF;
    },

    random_get(bufPtr, bufLen) {
      const slice = memBytes().subarray(bufPtr, bufPtr + bufLen);
      if (globalThis.crypto && typeof globalThis.crypto.getRandomValues === "function") {
        globalThis.crypto.getRandomValues(slice);
      } else {
        for (let i = 0; i < slice.length; i++) slice[i] = (Math.random() * 256) | 0;
      }
      return WASI_ESUCCESS;
    },

    sched_yield() {
      return WASI_ESUCCESS;
    },

    proc_exit(code) {
      throw new WasiProcExit(code);
    },
  };

  const wasiImportProxy = new Proxy(syscalls, {
    get(target, prop) {
      if (prop in target) return target[prop];
      return () => WASI_ENOSYS;
    },
  });

  return {
    wasi_snapshot_preview1: wasiImportProxy,
    bindMemory(memory) {
      memoryRef = memory;
    },
    getStdout() {
      return concatChunks(stdoutChunks, stdoutTotal);
    },
    getStderrText() {
      if (stderrTotal === 0) return "";
      return TEXT_DECODER.decode(concatChunks(stderrChunks, stderrTotal)).trim();
    },
  };
}

/**
 * Parses and validates a RIFF/WAVE byte buffer (supports 16-bit PCM format=1
 * as well as 4-bit IMA-ADPCM format=0x0011 metadata inspection).
 */
export function parseWav(wavBytes) {
  const u8 = wavBytes instanceof Uint8Array ? wavBytes : new Uint8Array(wavBytes);
  if (u8.byteLength < 44) {
    throw new Error(`Invalid WAV output: expected >= 44 bytes, got ${u8.byteLength} B`);
  }
  const dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength);
  const riff = String.fromCharCode(u8[0], u8[1], u8[2], u8[3]);
  const wave = String.fromCharCode(u8[8], u8[9], u8[10], u8[11]);
  if (riff !== "RIFF" || wave !== "WAVE") {
    throw new Error(`Invalid RIFF/WAVE magic header: "${riff}...${wave}"`);
  }

  let audioFormat = 0;
  let channels = 0;
  let sampleRate = 0;
  let byteRate = 0;
  let blockAlign = 0;
  let bitsPerSample = 0;
  let dataOffset = -1;
  let dataByteLength = 0;

  let pos = 12;
  while (pos + 8 <= u8.byteLength) {
    const id = String.fromCharCode(u8[pos], u8[pos + 1], u8[pos + 2], u8[pos + 3]);
    const chunkSize = dv.getUint32(pos + 4, true);
    const bodyStart = pos + 8;
    if (id === "fmt " && chunkSize >= 16 && bodyStart + 16 <= u8.byteLength) {
      audioFormat = dv.getUint16(bodyStart, true);
      channels = dv.getUint16(bodyStart + 2, true);
      sampleRate = dv.getUint32(bodyStart + 4, true);
      byteRate = dv.getUint32(bodyStart + 8, true);
      blockAlign = dv.getUint16(bodyStart + 12, true);
      bitsPerSample = dv.getUint16(bodyStart + 14, true);
    } else if (id === "data") {
      dataOffset = bodyStart;
      dataByteLength = Math.min(chunkSize, u8.byteLength - bodyStart);
      break;
    }
    pos = bodyStart + chunkSize + (chunkSize & 1);
  }

  if (dataOffset < 0 || sampleRate <= 0) {
    throw new Error("WAV file missing fmt or data chunk");
  }

  if (audioFormat === 1 && bitsPerSample === 16) {
    const numSamples = Math.floor(dataByteLength / (2 * Math.max(1, channels)));
    const samples = new Float32Array(numSamples);
    let peak = 0;
    let sumSq = 0;
    let nonZeroCount = 0;
    const stride = 2 * Math.max(1, channels);
    for (let i = 0; i < numSamples; i++) {
      const s16 = dv.getInt16(dataOffset + i * stride, true);
      if (s16 !== 0) nonZeroCount++;
      const f = s16 / 32768;
      samples[i] = f;
      const abs = Math.abs(f);
      if (abs > peak) peak = abs;
      sumSq += f * f;
    }
    const rms = numSamples > 0 ? Math.sqrt(sumSq / numSamples) : 0;
    const peakDb = peak > 0 ? 20 * Math.log10(peak) : -Infinity;
    const rmsDb = rms > 0 ? 20 * Math.log10(rms) : -Infinity;
    const durationSec = numSamples / sampleRate;
    return {
      audioFormat,
      channels,
      sampleRate,
      byteRate,
      blockAlign,
      bitsPerSample,
      dataOffset,
      dataByteLength,
      numSamples,
      durationSec,
      peak,
      rms,
      peakDb,
      rmsDb,
      nonZeroCount,
      isNonSilent: nonZeroCount > 0 && peak > 0.005,
      samples,
    };
  }

  // IMA-ADPCM (format 0x0011) metadata summary
  const approxDurationSec = byteRate > 0 ? dataByteLength / byteRate : 0;
  return {
    audioFormat,
    channels,
    sampleRate,
    byteRate,
    blockAlign,
    bitsPerSample,
    dataOffset,
    dataByteLength,
    numSamples: Math.round(approxDurationSec * sampleRate),
    durationSec: approxDurationSec,
    peak: 0,
    rms: 0,
    peakDb: -Infinity,
    rmsDb: -Infinity,
    nonZeroCount: dataByteLength,
    isNonSilent: dataByteLength > 0,
    samples: new Float32Array(0),
  };
}

async function loadBinaryAsset(assetUrl) {
  const resolved = assetUrl instanceof URL ? assetUrl : new URL(assetUrl, import.meta.url);
  if (resolved.protocol === "file:") {
    const fsMod = await import("node:" + "fs/promises");
    const urlMod = await import("node:" + "url");
    const buf = await fsMod.readFile(urlMod.fileURLToPath(resolved));
    return new Uint8Array(buf.buffer, buf.byteOffset, buf.byteLength);
  }
  const resp = await fetch(resolved);
  if (!resp.ok) {
    throw new Error(`Failed to fetch WASI binary (${resp.status} ${resp.statusText})`);
  }
  return new Uint8Array(await resp.arrayBuffer());
}

export class BloodWasiTts {
  constructor(options = {}) {
    this.wasmUrl = options.wasmUrl || new URL("./smol_gujju_tts.wasm.gz", import.meta.url);
    this.fallbackWasmUrl = options.fallbackWasmUrl || new URL("./smol_gujju_tts.wasm", import.meta.url);
    this.module = null;
    this.stats = null;
    this._initPromise = null;
  }

  async init() {
    if (this.module) return this.stats;
    if (this._initPromise) return this._initPromise;

    this._initPromise = (async () => {
      const t0 = performance.now();
      let rawBytes;
      let loadedUrl = this.wasmUrl;
      try {
        rawBytes = await loadBinaryAsset(this.wasmUrl);
      } catch (primaryErr) {
        rawBytes = await loadBinaryAsset(this.fallbackWasmUrl);
        loadedUrl = this.fallbackWasmUrl;
      }

      const wasGzipped = rawBytes.byteLength >= 2 && rawBytes[0] === 0x1f && rawBytes[1] === 0x8b;
      const compressedBytes = rawBytes.byteLength;
      const wasmBytes = await gunzipIfNeeded(rawBytes);

      if (
        wasmBytes.byteLength < 8 ||
        wasmBytes[0] !== 0x00 ||
        wasmBytes[1] !== 0x61 ||
        wasmBytes[2] !== 0x73 ||
        wasmBytes[3] !== 0x6d
      ) {
        throw new Error("Decompressed WASI payload is not a valid WebAssembly binary (missing \\0asm magic).");
      }

      const mod = await WebAssembly.compile(wasmBytes);
      const loadAndCompileMs = performance.now() - t0;

      this.module = mod;
      this.stats = {
        url: String(loadedUrl),
        wasGzipped,
        transferBytes: compressedBytes,
        wasmBytes: wasmBytes.byteLength,
        loadAndCompileMs,
        imports: WebAssembly.Module.imports(mod),
        exports: WebAssembly.Module.exports(mod),
      };
      return this.stats;
    })();

    try {
      return await this._initPromise;
    } catch (err) {
      this._initPromise = null;
      throw err;
    }
  }

  synthesizeSync(text, { voice = "female", ima = false } = {}) {
    if (!this.module) {
      throw new Error("BloodWasiTts module is not initialized; call await tts.init() first.");
    }
    const cleanText = String(text ?? "").trim();
    if (!cleanText) {
      throw new Error("Please enter Gujarati or Romanized Gujlish text to synthesize.");
    }

    const normalizedVoice = voice === "male" ? "male" : "female";
    const directive = ima ? `voice:${normalizedVoice},ima\n` : `voice:${normalizedVoice}\n`;
    const stdinBytes = TEXT_ENCODER.encode(directive + cleanText);
    const cliArgs = ["smol_gujju_tts", "--voice", normalizedVoice];
    if (ima) cliArgs.push("--ima");

    const wasi = createWasiPreview1({ stdinBytes, args: cliArgs });
    const t0 = performance.now();
    const instance = new WebAssembly.Instance(this.module, {
      wasi_snapshot_preview1: wasi.wasi_snapshot_preview1,
    });

    if (!instance.exports.memory || typeof instance.exports._start !== "function") {
      throw new Error("WASI module missing expected `memory` or `_start` exports.");
    }
    wasi.bindMemory(instance.exports.memory);

    let exitCode = 0;
    try {
      instance.exports._start();
    } catch (err) {
      if (err instanceof WasiProcExit) {
        exitCode = err.code;
      } else {
        const stderrText = wasi.getStderrText();
        throw new Error(`Blood WASI runtime trap: ${err.message}${stderrText ? ` (${stderrText})` : ""}`);
      }
    }
    const synthMs = performance.now() - t0;
    const stderr = wasi.getStderrText();

    if (exitCode !== 0) {
      throw new Error(stderr || `Blood TTS exited with non-zero WASI code ${exitCode}.`);
    }

    const wavBytes = wasi.getStdout();
    const parsed = parseWav(wavBytes);
    const realtimeFactor = synthMs > 0 ? parsed.durationSec / (synthMs / 1000) : 0;

    return {
      voice: normalizedVoice,
      ima,
      wavBytes,
      synthMs,
      realtimeFactor,
      stderr,
      ...parsed,
    };
  }

  async synthesize(text, options = {}) {
    await this.init();
    return this.synthesizeSync(text, options);
  }

  async decodeToAudioBuffer(audioContext, synthesisResult) {
    const { wavBytes, samples, sampleRate } = synthesisResult;
    try {
      const copy = wavBytes.buffer.slice(wavBytes.byteOffset, wavBytes.byteOffset + wavBytes.byteLength);
      return await audioContext.decodeAudioData(copy);
    } catch {
      const buf = audioContext.createBuffer(1, samples.length, sampleRate);
      buf.getChannelData(0).set(samples);
      return buf;
    }
  }
}

/* ============================================================================
 * 42-Phoneme Gujarati & Romanized Gujlish G2P + Pronunciation / Idiom Coach
 * Faithfully mirrors blood/g2p.blood & teacher/tutor.py for offline UI tips.
 * ============================================================================ */

const PHONES = " @AiueEoOYWkKgGcCjJTXDQNtFZdnpfbBmyrlLvSsh";
const VOWEL_SET = new Set(["@", "A", "i", "u", "e", "E", "o", "O", "Y", "W"]);
const CN_MAP = "kKgGncCjJnTXDQNtFdZn pfbBmyr lL vSSsh";
const IV_MAP = ["@", "A", "i", "i", "u", "u", "ru", "", "E", "", "e", "Y", "O", "", "o", "W"];
const MT_MAP = ["A", "i", "i", "u", "u", "ru", "ru", "E", "", "e", "Y", "O", "", "o", "W"];
const DG_MAP = ["Suny@", "ek", "be", "tr@N", "cAr", "pAnc", "C@", "sAt", "AX", "n@v"];
const RM1 = ["@", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n", "o", "p", "k", "r", "s", "t", "u", "v", "v", "ks", "y", "j"];

const RW_OVERRIDES = {
  cho: "Co", chho: "Co", che: "Ce", chhe: "Ce", chu: "Cu", chhu: "Cu",
  bhai: "BAi", mota: "moTA", kyare: "kyAre", bau: "b@hu", bauj: "b@huj",
  pohchisu: "p@honciSu",
};

const P42_TO_READABLE = {
  "@": "uh", A: "aa", i: "ee", u: "oo", e: "ay", E: "ae",
  o: "oh", O: "aw", Y: "ai", W: "au",
  k: "k", K: "kh", g: "g", G: "gh", c: "ch", C: "chh",
  j: "j", J: "jh", T: "t", X: "th", D: "d", Q: "dh", N: "n",
  t: "t", F: "th", d: "d", Z: "dh", n: "n",
  p: "p", f: "ph", b: "b", B: "bh", m: "m",
  y: "y", r: "r", l: "l", L: "l", v: "v",
  S: "sh", s: "s", h: "h",
};

const P42_TO_IPA = {
  "@": "ə", A: "ɑː", i: "i", u: "u", e: "eː", E: "æ",
  o: "oː", O: "ɔ", Y: "əi", W: "əu",
  k: "k", K: "kʰ", g: "ɡ", G: "ɡʰ", c: "tʃ", C: "tʃʰ",
  j: "dʒ", J: "dʒʰ", T: "ʈ", X: "ʈʰ", D: "ɖ", Q: "ɖʰ", N: "ɳ",
  t: "t̪", F: "t̪ʰ", d: "d̪", Z: "d̪ʰ", n: "n",
  p: "p", f: "f", b: "b", B: "bʰ", m: "m",
  y: "j", r: "ɾ", l: "l", L: "ɭ", v: "ʋ",
  S: "ʃ", s: "s", h: "ɦ",
};

function mtLookup(cp) {
  return cp >= 0x0abe && cp <= 0x0acc ? MT_MAP[cp - 0x0abe] : "";
}

function ivLookup(cp) {
  return cp >= 0x0a85 && cp <= 0x0a94 ? IV_MAP[cp - 0x0a85] : "";
}

function cnLookup(cp) {
  if (cp >= 0x0a95 && cp <= 0x0ab9) {
    const ch = CN_MAP[cp - 0x0a95];
    return ch !== " " ? ch : "";
  }
  return "";
}

function dgLookup(cp) {
  if (cp >= 0x30 && cp <= 0x39) return DG_MAP[cp - 0x30];
  if (cp >= 0x0ae6 && cp <= 0x0aef) return DG_MAP[cp - 0x0ae6];
  return "";
}

export function g2pGujaratiWord(word) {
  const cps = Array.from(word, (ch) => ch.codePointAt(0));
  const n = cps.length;
  const toks = [];
  let i = 0;

  while (i < n) {
    const ch = cps[i];
    if (ch === 0x0a9c && i + 2 < n && cps[i + 1] === 0x0acd && cps[i + 2] === 0x0a9e) {
      toks.push({ kind: "C", ph: "g", explicit: true });
      toks.push({ kind: "C", ph: "n", explicit: false });
      i += 3;
      if (i < n && cps[i] === 0x0acd) {
        toks[toks.length - 1].explicit = true;
        i += 1;
      } else if (i < n && mtLookup(cps[i])) {
        for (const s of mtLookup(cps[i])) {
          toks.push({ kind: VOWEL_SET.has(s) ? "V" : "C", ph: s, explicit: true });
        }
        i += 1;
      } else {
        toks.push({ kind: "V", ph: "@", explicit: false });
      }
    } else if (cnLookup(ch)) {
      const c = cnLookup(ch);
      i += 1;
      if (i < n && cps[i] === 0x0abc) i += 1;
      if (i < n && cps[i] === 0x0acd) {
        toks.push({ kind: "C", ph: c, explicit: true });
        i += 1;
      } else if (i < n && mtLookup(cps[i])) {
        toks.push({ kind: "C", ph: c, explicit: false });
        for (const s of mtLookup(cps[i])) {
          toks.push({ kind: VOWEL_SET.has(s) ? "V" : "C", ph: s, explicit: true });
        }
        i += 1;
      } else {
        toks.push({ kind: "C", ph: c, explicit: false });
        toks.push({ kind: "V", ph: "@", explicit: false });
      }
    } else if (ivLookup(ch)) {
      for (const s of ivLookup(ch)) {
        toks.push({ kind: VOWEL_SET.has(s) ? "V" : "C", ph: s, explicit: true });
      }
      i += 1;
    } else if (ch === 0x0a81 || ch === 0x0a82) {
      toks.push({ kind: "N", ph: "n", explicit: true });
      i += 1;
    } else if (ch === 0x0a83) {
      toks.push({ kind: "C", ph: "h", explicit: true });
      i += 1;
    } else {
      i += 1;
    }
  }

  if (toks.length === 0) return "";

  const res = [];
  for (let idx = 0; idx < toks.length; idx++) {
    const t = toks[idx];
    if (t.kind === "N") {
      let nxt = "";
      for (let k = idx + 1; k < toks.length; k++) {
        if (toks[k].kind === "C") {
          nxt = toks[k].ph;
          break;
        }
      }
      if (nxt) {
        const ph = "pfbBm".includes(nxt) ? "m" : "TXDQN".includes(nxt) ? "N" : "n";
        res.push({ kind: "C", ph, explicit: true });
      }
    } else {
      res.push(t);
    }
  }

  const tl = res.length;
  if (tl === 0) return "";

  let vowelCount = 0;
  for (const t of res) if (t.kind === "V") vowelCount++;
  const keep = new Array(tl).fill(true);

  if (vowelCount >= 2 && res[tl - 1].kind === "V" && res[tl - 1].ph === "@" && !res[tl - 1].explicit) {
    const cluster = tl >= 3 && res[tl - 2].kind === "C" && res[tl - 3].kind === "C" && res[tl - 3].explicit;
    if (!cluster) keep[tl - 1] = false;
  }

  if (tl >= 5) {
    for (let idx = tl - 3; idx >= 2; idx--) {
      if (
        keep[idx] &&
        res[idx].kind === "V" &&
        res[idx].ph === "@" &&
        !res[idx].explicit &&
        res[idx - 1].kind === "C" &&
        !res[idx - 1].explicit &&
        res[idx - 2].kind === "V" &&
        keep[idx - 2] &&
        res[idx + 1].kind === "C" &&
        !res[idx + 1].explicit &&
        res[idx + 2].kind === "V" &&
        keep[idx + 2] &&
        res[idx - 1].ph !== "h"
      ) {
        keep[idx] = false;
      }
    }
  }

  let out = "";
  for (let j = 0; j < tl; j++) {
    if (keep[j] && PHONES.indexOf(res[j].ph) >= 1) {
      out += res[j].ph;
    }
  }
  return out;
}

export function readWord42p(word) {
  const cps = Array.from(word, (ch) => ch.codePointAt(0));
  if (cps.length === 1 && dgLookup(cps[0])) return dgLookup(cps[0]);
  if (cps.some((cp) => cp >= 0x0a80 && cp <= 0x0aff)) return g2pGujaratiWord(word);

  const low = word.toLowerCase();
  if (RW_OVERRIDES[low]) return RW_OVERRIDES[low];

  const rules = [
    ["ngh", "nG"], ["chh", "C"], ["kh", "K"], ["gh", "G"], ["ch", "c"],
    ["jh", "J"], ["th", "F"], ["dh", "Z"], ["ph", "f"], ["bh", "B"],
    ["sh", "S"], ["aa", "A"], ["ee", "i"], ["ii", "i"], ["oo", "u"],
    ["uu", "u"], ["ai", "Y"], ["au", "W"], ["ng", "n"], ["ny", "n"],
  ];

  let out = "";
  let i = 0;
  const n = low.length;
  while (i < n) {
    if (i + 2 === n && low.slice(i) === "ai") {
      out += "Ai";
      break;
    }
    if (i + 1 === n && low[i] === "a" && n > 1) {
      out += "A";
      break;
    }
    let matched = false;
    for (const [pat, rep] of rules) {
      if (low.startsWith(pat, i)) {
        out += rep;
        i += pat.length;
        matched = true;
        break;
      }
    }
    if (!matched) {
      const code = low.charCodeAt(i);
      if (code >= 97 && code <= 122) out += RM1[code - 97];
      i += 1;
    }
  }
  return out;
}

export function extractWords(text) {
  const words = [];
  let cur = "";
  for (const ch of String(text ?? "").trim()) {
    const cp = ch.codePointAt(0);
    const isGuWord = cp >= 0x0a80 && cp <= 0x0aff && !(cp >= 0x0ae6 && cp <= 0x0aef);
    const isAsciiAlpha = (cp >= 0x41 && cp <= 0x5a) || (cp >= 0x61 && cp <= 0x7a);
    if (isGuWord || isAsciiAlpha) {
      cur += ch;
    } else {
      if (cur) {
        words.push(cur);
        cur = "";
      }
      if (dgLookup(cp)) words.push(ch);
    }
  }
  if (cur) words.push(cur);
  return words;
}

export function analyzePronunciation(text) {
  const words = extractWords(text);
  const wordItems = [];
  const codesAll = [];
  const learnerWords = [];
  const ipaWords = [];
  const seen = new Set();

  for (const w of words) {
    const code = readWord42p(w);
    if (!code) continue;
    codesAll.push(code);
    for (const ch of code) seen.add(ch);

    const vowelIndices = [];
    for (let idx = 0; idx < code.length; idx++) {
      if (VOWEL_SET.has(code[idx])) vowelIndices.push(idx);
    }
    let stressIdx = vowelIndices.length > 0 ? vowelIndices[0] : -1;
    for (const vi of vowelIndices) {
      if (code[vi] !== "@") {
        stressIdx = vi;
        break;
      }
    }

    const sylls = [];
    let curS = "";
    let curStressed = false;
    for (let idx = 0; idx < code.length; idx++) {
      const ch = code[idx];
      curS += P42_TO_READABLE[ch] || ch;
      if (idx === stressIdx && vowelIndices.length > 1) curStressed = true;
      if (VOWEL_SET.has(ch)) {
        sylls.push(curStressed ? curS.toUpperCase() : curS);
        curS = "";
        curStressed = false;
      }
    }
    if (curS) {
      if (sylls.length > 0) sylls[sylls.length - 1] += curS;
      else sylls.push(curS);
    }

    const phonetic = sylls.join("-");
    const ipaWord = Array.from(code, (c) => P42_TO_IPA[c] || c).join("");
    learnerWords.push(phonetic);
    ipaWords.push(ipaWord);
    wordItems.push({ word: w, code42p: code, phonetic, ipa: `/${ipaWord}/` });
  }

  const tips = [];
  if (["T", "X", "D", "Q", "N", "L"].some((c) => seen.has(c))) {
    tips.push("Retroflex consonants (ટ/ઠ/ડ/ઢ/ણ/ળ): curl the tongue tip slightly back against the hard palate.");
  }
  if (["K", "G", "C", "J", "X", "Q", "F", "Z", "B"].some((c) => seen.has(c))) {
    tips.push("Aspirated stops (ખ/ઘ/છ/ઝ/થ/ધ/ભ): release a crisp puff of breath right after the stop.");
  }
  if (seen.has("@")) {
    tips.push("Inherent schwa '@' (અ = 'uh'): Gujarati naturally drops word-final schwa (e.g. 'કેમ' = kem, never kema).");
  }

  return {
    compact42p: codesAll.join(" "),
    learnerGuide: learnerWords.join(" "),
    ipa: ipaWords.length ? `/${ipaWords.join(" ")}/` : "",
    words: wordItems,
    tips,
  };
}

const ROMAN_DIGRAPHS = [
  ["chh", "છ"], ["kh", "ખ"], ["gh", "ઘ"], ["ch", "ચ"], ["jh", "ઝ"],
  ["th", "થ"], ["dh", "ધ"], ["ph", "ફ"], ["bh", "ભ"], ["sh", "શ"],
];
const ROMAN_CONS = {
  k: "ક", g: "ગ", c: "ચ", j: "જ", t: "ત", d: "દ", n: "ન",
  p: "પ", f: "ફ", b: "બ", m: "મ", y: "ય", r: "ર", l: "લ",
  v: "વ", w: "વ", s: "સ", h: "હ", z: "ઝ",
};
const ROMAN_VOW_INIT = [
  ["aa", "આ"], ["ee", "ઈ"], ["ii", "ઈ"], ["oo", "ઊ"], ["uu", "ઊ"],
  ["ai", "ઐ"], ["au", "ઔ"], ["a", "અ"], ["i", "ઇ"], ["u", "ઉ"], ["e", "એ"], ["o", "ઓ"],
];
const ROMAN_MATRA = [
  ["aa", "ા"], ["ee", "ી"], ["ii", "ી"], ["oo", "ૂ"], ["uu", "ૂ"],
  ["ai", "ૈ"], ["au", "ૌ"], ["a", ""], ["i", "િ"], ["u", "ુ"], ["e", "ે"], ["o", "ો"],
];

function phoneticRomanToGu(word) {
  const w = word.toLowerCase();
  let out = "";
  let i = 0;
  let afterCons = false;
  while (i < w.length) {
    let matched = false;
    for (const [dg, guC] of ROMAN_DIGRAPHS) {
      if (w.startsWith(dg, i)) {
        if (afterCons) out += "્";
        out += guC;
        i += dg.length;
        afterCons = true;
        matched = true;
        break;
      }
    }
    if (matched) continue;
    if (ROMAN_CONS[w[i]]) {
      if (afterCons) out += "્";
      out += ROMAN_CONS[w[i]];
      i += 1;
      afterCons = true;
      continue;
    }
    const vlist = afterCons ? ROMAN_MATRA : ROMAN_VOW_INIT;
    for (const [vg, guV] of vlist) {
      if (w.startsWith(vg, i)) {
        if (afterCons && vg === "a" && i + 1 === w.length && w.length > 2) {
          out += "ા";
        } else {
          out += guV;
        }
        i += vg.length;
        afterCons = false;
        matched = true;
        break;
      }
    }
    if (!matched) {
      out += w[i];
      i += 1;
      afterCons = false;
    }
  }
  return out;
}

export function isGujlishText(text, kb) {
  const str = String(text ?? "");
  for (const ch of str) {
    const cp = ch.codePointAt(0);
    if (cp >= 0x0a80 && cp <= 0x0aff) return false;
  }
  const toks = (str.match(/[A-Za-z']+/g) || []).map((t) => t.toLowerCase());
  if (toks.length === 0) return false;
  const markers = new Set(kb?.gujlish_markers || []);
  const hits = toks.filter((t) => markers.has(t)).length;
  return hits >= 1;
}

export function transliterateGujlish(text, kb) {
  const gmap = kb?.gujlish_map || {};
  const parts = String(text ?? "").match(/[A-Za-z']+|\s+|[^A-Za-z'\s]+/g) || [];
  const out = parts.map((p) => {
    if (/^[A-Za-z']/.test(p)) {
      const low = p.toLowerCase();
      if (gmap[low]) return gmap[low];
      return phoneticRomanToGu(low);
    }
    return p;
  });
  return out.join("").replace(/ગરમા ગરમ/g, "ગરમાગરમ");
}

export function analyzeTeacherNotes(text, kb) {
  const raw = String(text ?? "").trim();
  const gujlish = isGujlishText(raw, kb);
  const guScript = gujlish ? transliterateGujlish(raw, kb) : raw;
  const lowRaw = raw.toLowerCase();

  const matchedPreset = (kb?.presets || []).find(
    (p) => p.text.toLowerCase() === lowRaw || p.gujarati === guScript
  );

  const notes = [];
  for (const item of kb?.teaching_idioms || []) {
    if (
      (item.trigger_gu && guScript.includes(item.trigger_gu)) ||
      (item.trigger_en && lowRaw.includes(item.trigger_en.toLowerCase()))
    ) {
      notes.push({
        phrase: item.trigger_gu,
        literal: item.literal,
        natural: item.natural,
        explanation: item.explanation,
      });
    }
  }

  for (const ent of kb?.cultural_entities || []) {
    if (
      (ent.gu && guScript.includes(ent.gu)) ||
      (ent.en && lowRaw.includes(ent.en.toLowerCase().split(" ")[0]))
    ) {
      notes.push({
        phrase: `${ent.gu} (${ent.en})`,
        literal: ent.trap,
        natural: ent.en,
        explanation: ent.note,
      });
    }
  }

  return {
    wasGujlish: gujlish,
    gujaratiScript: guScript,
    matchedPreset: matchedPreset || null,
    notes,
    pronunciation: analyzePronunciation(guScript || raw),
  };
}
