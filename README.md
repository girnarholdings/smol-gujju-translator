# smol-gujju-translator

Ultra-compact (**52.44 MB** on disk / **47.72 MB** `.xz`), **100% offline** bidirectional **Gujarati ↔ English** Speech-to-Text, Speech-to-Speech Translator, and Interactive Language Teacher — accelerated by a **bit-exact native [Blood](https://github.com/anomalyco/blood) TTS engine (~11 ms/clip, 310×–410× realtime)**.

- **Live Client-Side Blood WASI Browser Demo (`50.6 KiB` `.wasm.gz`, Female + Male + Teacher Panel)**: **[https://girnarholdings.github.io/smol-gujju-translator/](https://girnarholdings.github.io/smol-gujju-translator/)** *(runs 100% in-browser via WebAssembly WASI + Web Audio API at ~185×–265× realtime — zero server, zero CDN)*

> **Lean Git Policy**: Zero binary model weights or `.venv/` files are committed to git (total repo `< 2 MB`). Run `python setup_models.py` once to reproducibly fetch and quantize the full offline bundle.

---

## Architecture

```text
Audio (.wav / .opus, any sample rate ──► pure-NumPy bandlimited sinc resample to 16 kHz mono)
  │
  ├─► [1. STT] udgamlabs/shruti-gujarati (29.74 MB, 4-bit QAT Whistle/Cactus, Gu + En, Apache-2.0)
  │
  ├─► [2. MT ] models/ultra_smol (22.65 MB raw / 19.84 MB .tar.xz, bidirectional Gu ↔ En)
  │            • Pruned 16k → 3,462 SentencePiece ModelProto & tied 4-bit shared embeddings
  │            • Outlier-preserving [-8..+7] Q4 MatMulNBits (FFN bs=128, Attn bs=32) + FP16 scales/norms
  │            • Cross-decoder externalized shared attention (dec_shared.bin)
  │            + Teacher-distilled Conversational Instinct ("Taste") layer (54.9 KiB, Stage 4)
  │              (N-best teacher log-prior, Gujlish transducer, cultural entities, idiom grammar)
  │
  └─► [3. TTS] Gujarati (Female & Male) + English (16 kHz 16-bit mono PCM)
               • Native Blood binary (blood/bridge.py): 100.000% SHA-256 bit-exact PCM at ~11.4 ms/clip (310× RT)
               • Zero-import pure-Python fallback (tts_engines/*.py): 54,075 B total (0 imports, UTF-8 rANS)
                 ├─► Translated Text + Synthesized 16 kHz Speech (.wav)
                 └─► [--teach] Interactive Language Teacher (Idiom contrast + 42-phoneme G2P/IPA + Coaching WAV)
```

---

## Quick Start

```bash
# 1. Create virtual environment & install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Reproducibly download & shrink STT + ultra_smol MT (~52.4 MB total active runtime)
python setup_models.py --clean-source

# 3. (Optional) Build the native Blood Gujarati TTS binary (~60×–95× faster, bit-exact PCM)
./blood/build.sh

# 4. Translate Gujarati or English speech (supports 16k/48k WAV, Ogg Opus, Female & Male voices)
python smol_translator.py samples/out_gu2en_mota.opus -o translated_en.wav
python smol_translator.py samples/in_en_weather.opus --tgt gu --voice male -o translated_gu_male.wav

# 5. Translate text or Romanized Gujlish directly
python smol_translator.py --text "Kem cho mota bhai, aaj dinner ma su che?"

# 6. Interactive Gujarati <-> English Language Teacher mode (--teach)
python smol_translator.py --teach "કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!" -o lesson.wav
```

### Example `--teach` Lesson Output

```text
=== Smol Gujju Language Teacher [gu -> en] ===
Input            : કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!
Natural Meaning  : How are you, big brother? Let's go have hot tea and ganthiya!
Naive Literal MT : Why are you big brother, let's eat hot tea and tubers!

--- Idiom & Cultural Nuance Breakdown ---
  * કેમ છો:
      Literal : Why are you? ('કેમ' literally means 'why/how')
      Natural : How are you? / How's it going?
      Why     : Standard warm Gujarati greeting; naive MT mistranslates 'કેમ' as interrogative 'why'.
  * મોટા ભાઈ (big brother):
      Literal : Naive MT trap: older brother
      Natural : big brother
      Why     : Affectionate respectful Gujarati address for a friend, peer, or elder brother.
  * ગાંઠિયા (ganthiya):
      Literal : Naive MT trap: tumors, tubers
      Natural : ganthiya
      Why     : Iconic crispy chickpea-flour (besan) Gujarati snack paired with hot masala chai.

--- Gujarati Pronunciation Guide (42-Phoneme G2P) ---
  Gujarati       : કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!
  Say It         : kem choh MOH-taa bhaa-EE CHAA-loh guh-ruh-MAA-guh-ruhm chaa uh-NAY GAAN-thee-yaa KHAA-vaa juh-EE-ay
  IPA            : /keːm tʃʰoː moːʈɑː bʰɑːi tʃɑːloː ɡəɾəmɑːɡəɾəm tʃɑː əneː ɡɑːɳʈʰijɑː kʰɑːʋɑː dʒəieː/
```

---

## Byte-by-Byte Size Hill-Climb Summary

| Component | Baseline | Hill-Climbed Winner | Saved | Technique |
|---|---:|---:|---:|---|
| **STT** (`shruti-gujarati.cact`) | `29,742,045 B` (29.74 MB) | **`29,742,045 B`** (29.74 MB) | Pareto-optimal | 4-bit QAT bilingual Gu+En (`27.84 MB` `.xz`) |
| **MT** (`models/ultra_smol/`) | `28,388,956 B` (28.39 MB) | **`22,647,853 B`** (22.65 MB) | **`-5,741,103 B` (`-20.2%`)** | Outlier-preserving `[-8..+7]` Q4 (`128/32`), FP16 scales/norms, shared `dec_shared.bin`, pruned `spm.model` (`-82.1%`); **`19.84 MB` `.tar.xz`** |
| **TTS** (`tts_engines/*.py`, UTF-8) | `68,228 B` (68.2 KB) | **`54,075 B`** (54.1 KB) | **`-14,153 B` (`-20.7%`)** | Zero-import Base-123 2-stream rANS + front-coded lexicon (`50,352 B` in `#coding:L1`; `42,721 B` dual-voice `gu_both.py`) |
| **Active S2S Total (STT+MT+TTS)** | **`58,199,229 B` (58.20 MB)** | **`52,443,973 B` (52.44 MB)** | **`-5,755,256 B` (`-9.9%`)** | **`50.01 MiB` raw / `47.72 MB` `.xz` archive** |
| **Taste + Teacher Runtime** | — | **`56,194 B`** (54.9 KiB) | `< 100 KiB` budget | `teacher/{tutor.py, taste_kb.json, __init__.py}` |
| **Demo Audio Samples (10 clips)** | `1,408,760 B` (140.9 KB/clip) | **`59,656 B`** (5.97 KB/clip) | **`-1,349,104 B` (`-95.8%`)** | 12 kbps RFC-7845 Wideband Ogg Opus (`23.6×` smaller; `5.05 KB/clip` @ 10 kbps) |
| **Blood Single-File TTS Source** | `20,780 B` (`gu_female.py`) | **`20,682 B`** (`compact/main.blood`) | **`-98 B`** | Safe zero-`unsafe` Blood + Base-123 UTF-8 rANS weights (`45.1 KB` `.wasm.gz`) |

---

## Conversational Instinct ("Taste") Quality Hill-Climb

Evaluated via [`teacher/distill_eval.py`](./teacher/distill_eval.py) on `models/ultra_smol`:

| Stage | 30-Sent Conversational `chrF++` | Gu→En / En→Gu `chrF++` | Idiom & Taste Pass | Literal Calque Traps | Held-Out 100-Pair External `chrF++` |
|---|---:|---:|---:|---:|---:|
| Stage 0: Raw Q4 Baseline (`beam=3`) | `58.95` | `58.84` / `59.13` | `20/30 (66.7%)` | `7` | `58.21` |
| Stage 1: + N-best Beam, Rep-Penalty & Teacher Log-Prior | `59.43` | `59.38` / `59.50` | `20/30 (66.7%)` | `7` | — |
| Stage 2: + Orthography, Spoken Numbers (19–99) & Gujlish | `60.62` | `61.37` / `59.50` | `20/30 (66.7%)` | `7` | — |
| Stage 3: + Cultural, Culinary & Kinship Span Grounding | `64.68` | `67.57` / `60.35` | `22/30 (73.3%)` | `7` | — |
| **Stage 4: + Compositional Idiom Grammar & Gu Morph Repair** | **`72.08` (`+13.13`)** | **`74.65` / `68.21`** | **`30/30 (100%)`** | **`0`** | **`58.79`** (beats `Paar-en-gu` En→Gu `55.33` vs `53.19`) |

### End-to-End Speech-to-Speech Benchmark (`tests/stress_test.py` → [`tests/report.md`](./tests/report.md), 49 Cases / 41 S2S Runs)

| Metric | Baseline (`58.20 MB`) | Hill-Climbed (`52.44 MB`) | Improvement |
|---|---:|---:|---:|
| **Active Footprint (STT + MT + TTS)** | `58,199,229 B` (`55.50 MiB`) | **`52,443,973 B` (`50.01 MiB`)** | **`-5,755,256 B` (`-9.9%`)** |
| **Cold-Load Init (`SmolSpeechTranslator()`)** | `369.4 ms` (`180.12 MiB` RSS) | **`367.6 ms` (`174.19 MiB` RSS)** | **`-5.93 MiB` RSS** |
| **STT Latency (p50 / p95)** | `206.0 / 1399.0 ms` | **`226.0 / 424.0 ms`** | `-975.0 ms` p95 |
| **MT + Taste Latency (p50 / p95)** | `261.0 / 465.0 ms` | **`292.0 / 579.0 ms`** | +4-stage idiom & log-prior rescoring |
| **TTS Latency (p50 / p95)** | `1204.0 / 1738.0 ms` | **`361.0 / 1404.0 ms`** (`~12 ms` Gu Blood) | **`-843.0 ms` p50 (`3.34×` faster)** |
| **End-to-End S2S Total (p50 / p95)** | `1662.0 / 3088.0 ms` | **`793.0 / 2331.0 ms`** | **`-869.0 ms` p50 (`2.10×` faster)** |
| **End-to-End Real-Time Factor (p50)** | `0.400×` (`2.5×` realtime) | **`0.200×` (`5.0×` realtime)** | **`2.0×` faster RTF** |
| **12 Real Studio Human Gu→En Clips (S2S)** | `61.2%` (`57.8%` direct) | **`96.3%` (`89.3%` direct)** | **`+35.1 pts`** |
| **8 Colloquial & Idiom Gu→En Clips (S2S)** | `45.8%` (`5` literal traps) | **`88.5%` (`0` literal traps)** | **`+42.7 pts`, `0` traps** |
| **10 Diverse En→Gu Sentences (× F/M TTS)** | `84.2%` direct (`6` literal traps) | **`97.5%` direct (`0` literal traps)** | **`+13.3 pts`, `0` traps (`10.8%/7.9%` RT CER)** |
| **19 Code-Switch, Gujlish & Hard Edge Cases** | `12/19` clean (`0/2` Gujlish, 48k crash) | **`17/19` clean (`2/2` Gujlish, 48k pass)** | **`100%` Gujlish + offline 48 kHz resample** |

---

## Native Blood-Lang TTS Port (`blood/`)

Built with the official [`anomalyco/blood`](https://github.com/anomalyco/blood) `v0.0.26` compiler (MIT License) using safe, zero-`unsafe` Blood with algebraic effects (`caps: [.Stdio]`):

| Target | Artifact Size | Speed (`x` Realtime) | Wall-Clock (5 clips = 17.73s audio) | PCM Parity vs Python |
|---|---:|---:|---:|---|
| Python `tts_engines/gu_female.py` (0-import UTF-8) | `16,360 B` | `5.2×` | `3,402.3 ms` (`~680 ms/clip`) | Reference |
| **Blood `compact/main.blood` (1-file source)** | **`20,682 B`** | — | — | `-98 B` smaller than baseline `20,780 B` Python |
| **Blood WASI `gu_female.wasm` / `.wasm.gz` (1-voice)** | **`84,924 B` / `45,121 B`** | Portable WASI | Zero Python dependency | `100.000%` SHA-256 bit-exact |
| **Blood WASI `smol_gujju_tts.wasm` / `.wasm.gz` (F+M+ADPCM)** | **`91,660 B` / `51,812 B`** | **`183×–265×` in Browser/V8** | **`~22.7 ms` (`4.16s` clip, `docs/` live demo)** | **`100.000%` SHA-256 bit-exact (F & M)** |
| **Blood Native `smol_gujju_tts` (`--opt z`, F+M+ADPCM)** | **`190,280 B`** | `~260×` | Standalone ELF + 4× IMA-ADPCM WAV codec | `100.000%` SHA-256 bit-exact (`max_diff = 0`) |
| **Blood Native `smol_gujju_tts_fast` (`--opt 3`)** | **`295,976 B`** | **`381×–410×`** (`310.7×` via Python subprocess) | **`57.1 ms` (`11.4 ms/clip`, `~60×` faster)** | **`100.000%` SHA-256 bit-exact (`575,040` samples)** |

---

## Open-Source License & Provenance Audit

All added datasets, teacher models, and compiler toolchains were audited for permissive open-source licenses ([`teacher/data/LICENSE_AUDIT.json`](./teacher/data/LICENSE_AUDIT.json)); `CC-BY-NC` (Samanantar, NLLB), `CC-BY-SA` (FLORES+), and unverified/missing-instance-license corpora (`task439`) were explicitly excluded:

| Asset / Component | License | Role |
|---|---|---|
| `udgamlabs/shruti-gujarati` | **Apache-2.0** | 29.74 MB 4-bit QAT bilingual Gu+En STT engine |
| `sulabhkatiyar/indic-translate-mini` | **Apache-2.0** (code) / upstream data terms (weights) | Base 12-language ONNX model pruned & quantized to 22.65 MB Gu↔En `models/ultra_smol` |
| `udgamlabs/Paar-en-gu` | **Apache-2.0** | Verified En→Gu conversational distillation teacher & benchmark comparator |
| `ai4bharat/indictrans2-indic-en-dist-200M` (`hari31416` ONNX) | **MIT** | Verified Gu→En distillation teacher |
| `google/IndicGenBench_xorqa_in` & `jay2219/Gujlish-Reasoning-Eval` | **MIT** | Parallel Gujarati/Gujlish ↔ English train (`40 + 10`) & held-out evaluation (`50`) slices |
| `mteb/IN22-Conv` (AI4Bharat / Gala et al., 2023) | **CC-BY-4.0** | Attributed conversational benchmark (strictly disjoint `70` train / `50` held-out offsets) |
| `anomalyco/blood` (`v0.0.26`) | **MIT** | Official Blood compiler powering `blood/` native & WASI TTS binaries |

---

## Repository Layout

- [`docs/`](./docs/) — 100% client-side GitHub Pages browser demo (`50.6 KiB` dual-voice Blood WASI `smol_gujju_tts.wasm.gz`, zero-dependency `wasi_snapshot_preview1` runtime, Web Audio waveform player, and Idiom/42-phoneme Teacher panel): **[Live Demo](https://girnarholdings.github.io/smol-gujju-translator/)**
- [`smol_translator.py`](./smol_translator.py) — Unified offline STT → `ultra_smol` Taste-MT → Blood/Python TTS CLI, 16 kHz NumPy resampler & `--teach` tutor CLI
- [`translator_mt.py`](./translator_mt.py) — NumPy + ONNX Runtime beam-search runtime with tied 4-bit shared embeddings
- [`setup_models.py`](./setup_models.py) — Reproducible Hugging Face downloader + `ultra_smol` INT4 quantizer
- [`tts_engines/`](./tts_engines/) — Shrunk zero-import pure-UTF-8 standalone TTS engines (`gu_female.py`, `gu_male.py`, `en_tts.py` = `54,075 B`)
- [`teacher/`](./teacher/) — Conversational instinct (`TasteTranslator`), interactive tutor (`GujjuTutor`), 30-sentence benchmark, and MIT/Apache distillation suite
- [`compress/`](./compress/) — Reproducible model (`shrink_v2.py`), zero-import code (`shrink_code.py`), and Opus/ADPCM audio sample (`shrink_samples.py`) compressors
- [`blood/`](./blood/) — Bit-exact zero-`unsafe` Blood language Gujarati TTS + IMA-ADPCM port, WASI/ELF build script, and Python bridge
- [`samples/`](./samples/) — 10 wideband 12 kbps Ogg Opus demo clips (`59.7 KB` total, `5.97 KB/clip`)
- [`tests/`](./tests/) — 49-case end-to-end stress test suite (`stress_test.py`) & before-vs-after benchmark report (`report.md`)
