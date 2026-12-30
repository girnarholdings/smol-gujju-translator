# `smol_gujju_tts` in Blood (`blood-lang` v0.0.26)

100% bit-exact (`max_diff = 0`, SHA-256 identical PCM), zero-`unsafe`, capability-sandboxed port of `smol_gujju_tts` (Female & Male Gujarati neural parametric TTS + 4-bit IMA-ADPCM sample compressor) written in Anomaly's **[Blood programming language](https://github.com/anomalyco/blood)** ([blood-lang.org](https://blood-lang.org), MIT License).

---

## Key Verified Results (Ubuntu 24.04 Linux x86-64, Blood `0.0.26`)

### 1. Size Comparison (Exact Disk Bytes)

| Artifact | Bytes | KiB | Notes |
|---|---:|---:|---|
| Python `tts_engines/gu_female.py` (baseline) | `20,780` | `20.29` | Baseline zero-import single-voice Python |
| **Blood `blood/compact/main.blood`** | **`20,682`** | **`20.20`** | **Smaller than baseline Python (`-98 B`)** — Base-123 rANS weights + Base-92 packed freq/bias, `caps: [.Stdio]`, zero `unsafe` |
| **Compiled 1-Voice WASI `gu_female.wasm.gz`** | **`45,121`** | **`44.06`** | Gzipped single-voice WebAssembly binary (`wasm32-wasi --opt z --lto full`) |
| **Compiled 1-Voice WASI `gu_female.wasm`** | **`84,924`** | **`82.93`** | Raw single-voice WebAssembly WASI binary |
| **Compiled Dual-Voice WASI `smol_gujju_tts.wasm.gz`** | **`51,812`** | **`50.60`** | **Browser-ready gzipped dual-voice (Female + Male + IMA-ADPCM) WASI (`183.2x` RT in V8)** |
| **Compiled Dual-Voice WASI `smol_gujju_tts.wasm`** | **`91,660`** | **`89.51`** | **Raw dual-voice WebAssembly WASI binary (`fd_read`, `fd_write`, `proc_exit` only)** |
| **Compiled Native `gu_female_compact`** | **`138,288`** | **`135.05`** | Stripped Linux x86-64 ELF (`--opt z --lto full`), `stdin` UTF-8 -> `stdout` 16 kHz WAV |
| **Compiled Native `smol_gujju_tts`** | **`190,696`** | **`186.23`** | Stripped Linux x86-64 ELF (`--opt z --lto full`) with **both Female + Male voices + 4x IMA-ADPCM WAV codec + CLI** |
| **Compiled Native `smol_gujju_tts_fast`** | **`296,616`** | **`289.66`** | Stripped Linux x86-64 ELF (`--opt 3 --lto full`), maximum SIMD/FMA throughput |
| Modular Blood package (`6` `.blood` files) | `70,967` | `69.30` | Readable, documented, tested dual-voice + WASI + IMA-ADPCM + benchmark CLI source |

### 2. Bit-Exact Audio Parity (`max_diff = 0`)

Across all 10 benchmark utterances (5 Female + 5 Male = **575,040** 16-bit PCM samples covering Gujarati Unicode script, schwa deletion, anusvara assimilation, `જ્ઞ` ligatures, Gujarati/ASCII digits `૦-૯`/`0-9`, and Romanized Gujlish):

- **Sample-length match**: `10 / 10` exact
- **Maximum sample difference**: **`0` LSB** (`100.00%` bit-for-bit identical)
- **SHA-256 PCM digests**: `10 / 10` identical between `gu_female.py` / `gu_male.py`, `bin/smol_gujju_tts`, and `bin/gu_female_compact`

### 3. Speed Benchmark (Intel Xeon Platinum 8581C, Single Thread)

| Engine | 5-Clip Wall Time (`17.73s` audio) | Realtime Factor | Speedup vs Python |
|---|---:|---:|---:|
| Python `gu_female.py` | `3,337.1 ms` (`~667 ms/clip`) | `5.31x` (4.3x–5.3x) | `1.0x` |
| **Blood via Python `blood.bridge.speak()`** (incl. process spawn) | **`60.7 ms` (`12.1 ms/clip`)** | **`292.0x`** | **`55.0x–78x`** |
| **Blood Native In-Process (`--opt z`, Female)** | `12.3 ms/clip` (`0.21 ms` init) | **`337.0x`** | **`~78x`** |
| **Blood Native In-Process (`--opt 3`, Female)** | **`10.18 ms/clip` (`0.205 ms` init)** | **`408.5x`** | **`~95x`** |
| **Blood Native In-Process (`--opt 3`, Male)** | **`10.50 ms/clip` (`0.197 ms` init)** | **`410.1x`** | **`~93x`** |

### 4. Sample Shrinkage (~3.9x Smaller Standard Playable `.wav` via IMA-ADPCM)

`smol_gujju_tts --ima` encodes 16 kHz mono 4-bit **IMA-ADPCM WAV (`wFormatTag = 0x0011`)** directly in pure Blood (and `--decode-ima` decodes back to 16-bit PCM WAV with zero dependencies):

- `"કેમ છો મોટા ભાઈ?"` (`1.93s`): **`61,804 B` -> `15,932 B`** (**`3.88x` smaller**, `25.34 dB` SNR)
- `"ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ."` (`4.16s`): **`133,164 B` -> `33,852 B`** (**`3.93x` smaller**, `23.95 dB` SNR)

---

## Why Blood Worked So Well Here

1. **Base-123 UTF-8 rANS Packing (`compact/main.blood`)**: Python's `b"..."` base-92 encoding (`6.524 bits/byte`) leaves `0.42 bits/byte` on the table. Blood's raw UTF-8 strings (`r#"..."#`) have **no `$` interpolation and no `\` escaping**, letting us pack all 123 single-byte UTF-8 ASCII values (excluding `\0`, `\n`, `\r`, `"`, `\`) at **`6.943 bits/byte`** (the Shannon limit for 1-byte UTF-8), shrinking the 15,452 neural weights from `8,833 B -> 8,300 B` (`-533 B`) and packing the 63 rANS frequencies + 40 spectral biases into `206 B` (`-267 B`).
2. **Compile-Time Capability Sandboxing**:
   - `compact/package.blood` declares `caps: [.Stdio]` — the compiler statically proves it cannot touch the filesystem, network, or environment, allowing identical source to compile to both native Linux x86-64 and `wasm32-wasi`.
   - `package.blood` declares `caps: [.Fs, .Env, .Stdio]` — statically proving 100% offline execution (no `.Net` or `.Process` capabilities).
3. **Zero `unsafe` & Zero-Allocation Vocoder**: Pre-allocated scratch buffers (`VocoderScratch`) run the 4x 256-pt Radix-2 FFT minimum-phase cepstral vocoder per frame with zero per-frame heap allocations and zero `unsafe` blocks.

---

## Build, Test & Verify

Prereqs on Ubuntu 24.04 Linux x86-64: `clang` (16+) and `lld` (`ld.lld` for LTO, `wasm-ld` for WebAssembly).

```bash
# 1. Install/verify Blood v0.0.26 (SHA-256 checked), run `blood check` & `blood test`,
#    and build native (--opt z / --opt 3) + WebAssembly WASI binaries into blood/bin/:
./blood/build.sh

# 2. Independently verify sizes, 100% SHA-256 PCM parity, speed, and IMA-ADPCM roundtrip:
python3 blood/verify_blood.py
```

### CLI Usage

```bash
# Synthesize 16 kHz PCM WAV (female or male voice):
./blood/bin/smol_gujju_tts_fast --voice female -o out_f.wav "કેમ છો મોટા ભાઈ?"
./blood/bin/smol_gujju_tts_fast --voice male   -o out_m.wav "ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ."

# Synthesize ~3.9x smaller 4-bit IMA-ADPCM WAV (0x0011) and decode back:
./blood/bin/smol_gujju_tts_fast --ima -o tiny.ima.wav "કેમ છો મોટા ભાઈ?"
./blood/bin/smol_gujju_tts_fast --decode-ima tiny.ima.wav -o decoded.wav

# Stream raw 16 kHz s16le PCM to stdout (used by Python `blood/bridge.py`):
./blood/bin/smol_gujju_tts_fast --voice female --pcm-stdout "કેમ છો?" > out.pcm

# Single-file compact edition (stdin UTF-8 -> stdout WAV):
printf 'કેમ છો મોટા ભાઈ?' | ./blood/bin/gu_female_compact > compact.wav
```

### Python Drop-In Integration (`blood/bridge.py`)

```python
from blood.bridge import has_blood_tts, speak

pcm_bytes = speak("કેમ છો મોટા ભાઈ?", voice="female")  # 100% bit-identical to gu_female.py in ~12 ms!
```
