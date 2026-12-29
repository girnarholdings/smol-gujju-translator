# `compress/` — Size Hill-Climb & Lossless Code/Audio Compression Suite

Reproducible extreme size-crushing scripts and verified artifacts for `smol-gujju-translator`.

## 1. MT Model Size Hill-Climb (`compress/shrink_v2.py` → `models/ultra_smol/`)

| Iteration | Configuration | Disk Bytes | Disk MB | vs 60.1 MB INT8 (20-sent chrF) | Core-7 Fidelity |
|---|---|---:|---:|---:|---|
| Source FP32 | `indic-translate-mini` (12 langs, FP32) | `237,753,988` | `237.75` | — | Reference |
| Source INT8 | `models/itm/` (12 langs, INT8 + `outproj.onnx`) | `60,087,484` | `60.09` | `100.00%` | Reference |
| **Baseline Q4** | `models/itm_gu_en_q4/` (`bs=32`, FP32 scales, dup dec, 16k `spm.model`) | `28,388,956` | `28.39` | `97.63%` | Baseline |
| Iter 1 | FP16 scales & RMSNorms + Cast→FP32 (`bs=32`) | `25,673,566` | `25.67` | `95.90%` | MSE-clipped |
| Iter 2 | Uniform `bs=64` + FP16 scales | `24,274,532` | `24.27` | `93.46%` | Slight drift |
| Iter 3 | Mixed `ffn_bs=256, attn_bs=128` + FP16 scales | `23,360,120` | `23.36` | `93.84%` | `attn_bs=128` drift |
| Iter 4 | + Cross-decoder shared `dec_shared.bin` (`TensorProto.EXTERNAL`) | `22,140,118` | `22.14` | `93.84%` | Bit-exact vs Iter 3 |
| Iter 5 | + Pruned `spm.model` (`16,000 → 3,462` pieces) + DEFLATE-9 `.npz` (`ffn=128, attn=64`) | `22,311,901` | `22.31` | `97.83%` | Minor verb drift on 2/7 |
| Iter 6 (Q2 probe) | + Signed-scale 2-bit `MatMulNBits` (`bits=2, bs=16`) on 2–4 mid-encoder FFN layers | `20,663,248` | `20.66` | `90.03%` | Rejected (quality gate) |
| **Winner (`ultra_smol`)** | **Outlier-preserving `[-8..+7]` Q4 (`ffn_bs=128, attn_bs=32`) + FP16 scales/norms + `dec_shared.bin` + pruned `spm.model` (`65.5 KB`) + DEFLATE-9 `.npz` + compact ONNX graph** | **`22,647,853`** | **`22.65`** | **`98.27%`** (**beats baseline!**) | **7/7 clean + fixes studio/idiom nouns** |
| Archive (`.tar.gz`) | `gzip -9` of `models/ultra_smol/` | `20,061,526` | `20.06` | `98.27%` | Lossless archive |
| **Archive (`.tar.xz`)** | **`lzma -9e` of `models/ultra_smol/`** | **`19,839,840`** | **`19.84`** | **`98.27%`** | **Lossless archive (< 20 MB!)** |

### File-by-File Breakdown of `models/ultra_smol/` (100% Drop-In with `SmolGujjuMT`)

| File | Baseline `itm_gu_en_q4` (B) | `ultra_smol` (B) | Delta | Notes |
|---|---:|---:|---:|---|
| `encoder.onnx` | `19,091,617` | `16,235,923` | `-2,855,694` | `ffn_bs=128, attn_bs=32`, `[-8..+7]` Q4, FP16 scales/norms |
| `decoder_side0.onnx` | `3,958,070` | `2,099,464` | `-1,858,606` | En FFN inline; shared attn/norms via `dec_shared.bin` |
| `decoder_side1.onnx` | `3,958,070` | `2,099,464` | `-1,858,606` | Gu FFN inline; shared attn/norms via `dec_shared.bin` |
| `dec_shared.bin` | — | `1,334,272` | `+1,334,272` | Shared once across both decoders (64-byte aligned) |
| `vocab_gu_en.npz` | `1,014,904` | `812,988` | `-201,916` | Tied 4-bit embeddings (`bs=64`, FP16 scales, DEFLATE-9) |
| `spm.model` | `365,998` | `65,503` | `-300,495` | Pruned `ModelProto` (`3,462` pieces, **-82.1%**, bit-exact Viterbi) |
| `config.json` | `297` | `239` | `-58` | Minified JSON (`vocab_size: 3462`) |
| **Total MT** | **`28,388,956`** | **`22,647,853`** | **`-5,741,103` (`-20.22%`)** | **Zero runtime edits required** |

---

## 2. Zero-Import Standalone TTS Python Code Hill-Climb (`compress/shrink_code.py`)

All stages pass `ast.parse` **zero-import verification (`0` `Import`, `0` `ImportFrom`)** and produce **100% SHA-256 bit-exact PCM bytes (`max_diff = 0`)** across all Gujarati Female, Gujarati Male, Romanized Gujlish, numeric, and English test utterances:

| Iteration | Output Path | `gu_female.py` | `gu_male.py` | `en_tts.py` | Total Bytes | Savings |
|---|---|---:|---:|---:|---:|---:|
| **Baseline** | `tts_engines/` | `20,780` | `20,777` | `26,671` | **`68,228`** | — |
| Iter 1 | Comment/blank-line strip (Base-92) | `20,418` | `20,415` | `26,174` | `67,007` | `-1.8%` |
| **Iter 2 (Pure UTF-8)** | **`compress/tts_min_utf8/` (Base-123 2-stream rANS + front-coded lexicon)** | **`16,360`** | **`16,334`** | **`21,381`** | **`54,075`** | **`-20.7%` (100% valid UTF-8)** |
| **Iter 3 (`#coding:L1`)** | **`compress/tts_min/` (Base-251 2-stream rANS + front-coded lexicon, drop-in)** | **`15,314`** | **`15,294`** | **`19,744`** | **`50,352`** | **`-26.2%` (drop-in 3-file)** |
| **Iter 4 (Shared Gu F+M)** | **`compress/tts_min/{gu_both.py, en_tts.py}`** (`gu_both.py` = `22,977 B`) | `22,977` (F+M) | *(in `gu_both`)* | `19,744` | **`42,721`** | **`-37.4%` (all 3 voices)** |

---

## 3. Demo Audio Sample Size Hill-Climb (`compress/shrink_samples.py`)

Measured across all 10 clips in `demo_out/` (`45.2s` total speech) and verified end-to-end by decoding back to 16 kHz PCM WAV and transcribing through `shruti-gujarati.cact`:

| Iteration / Codec | Total (10 clips) | Avg / Clip | Compression | Shruti STT Drift CER vs WAV | Notes |
|---|---:|---:|---:|---:|---|
| **Baseline (`wav_16k_pcm`)** | `1,408,760 B` | `140,876 B` (`140.88 KB`) | `1.0x` (`0.00%`) | `0.00%` | 256 kbps raw PCM |
| Iter 1 (`ulaw_8k_xz`) | `251,000 B` | `25,100 B` (`25.10 KB`) | `5.6x` (`-82.18%`) | `10.07%` | Pure Python stdlib G.711 μ-law + LZMA |
| Iter 2 (`adpcm_8k_xz`) | `139,884 B` | `13,988 B` (`13.99 KB`) | `10.1x` (`-90.07%`) | `30.03%` | Pure Python `adpcm_tiny.py` (`< 15 KB/clip` with zero C libs!) |
| Iter 3 (`mp3_16kbps`) | `89,856 B` | `8,986 B` (`8.99 KB`) | `15.7x` (`-93.62%`) | `45.44%` | LAME 16 kbps CBR (low-pass hurts sibilants) |
| **Iter 4 (`opus_16kbps`)** | **`79,242 B`** | **`7,924 B` (`7.92 KB`)** | **`17.8x` (`-94.38%`)** | **`8.32%`** | **RFC-7845 16 kHz Wideband Ogg Opus (high-fidelity `< 8 KB/clip`)** |
| **Iter 5 (`opus_12kbps`)** | **`59,656 B`** | **`5,966 B` (`5.97 KB`)** | **`23.6x` (`-95.77%`)** | **`13.40%`** | **`compress/samples_min/demo_opus12k/` (3.4x cleaner than MP3 at 2/3 size)** |
| **Iter 6 (`opus_10kbps`)** | **`50,519 B`** | **`5,052 B` (`5.05 KB`)** | **`27.9x` (`-96.41%`)** | **`17.39%`** | **`compress/samples_min/demo_opus/` (`~5 KB/clip`, 3x under 15 KB goal!)** |
| Iter 7 (`opus_8kbps`) | `39,950 B` | `3,995 B` (`4.00 KB`) | `35.3x` (`-97.16%`) | `22.82%` | Extreme ultra-low-bitrate wideband speech |

- Also compressed all 10 clips in `/home/antigravity/smol-gujju-tts/samples/` (`1,288,120 B` → **`46,077 B`** total in `compress/samples_min/tts_opus/`, **`4,608 B / clip` = `4.61 KB/clip`, `-96.42%`**).

---

## 4. Pareto Frontier Audit: Open-Source MIT / Apache Gujarati STT & MT Models

| Component | Candidate Model | License | Disk Size | Scope / Notes | Verdict |
|---|---|---|---:|---|---|
| **STT** | **`udgamlabs/shruti-gujarati` (`.cact`)** | **Apache-2.0** | **29.74 MB** (`27.84 MB` `.xz`) | Bilingual **Gu + En** 4-bit QAT; `8.67%` studio CER | **Winner (Pareto-optimal)** |
| STT | `udgamlabs/Shruti-ONNX` (`gu/onnx`) | Apache-2.0 | 32.29 MB | Larger than `.cact` (`onnx-int8` is `53.50 MB`) | Dominated by `.cact` |
| STT | `openai/whisper-tiny` (Q4) | MIT | ~39.0 MB | `>80%` Gujarati WER without fine-tuning | Fails quality |
| STT | `vasista22/whisper-gujarati-base` | Apache-2.0 | 582 MB (~42 MB Q4) | 74M params, Gujarati-only (loses English auto-detect) | Larger & monolingual |
| **MT** | **`models/ultra_smol` (`shrink_v2.py`)** | **Apache-2.0 code / upstream-data weights** | **22.65 MB** (`19.84 MB` `.tar.xz`) | **Bidirectional `Gu <-> En`** in 1 bundle; `98.27%` chrF vs INT8 | **Winner (smallest bidirectional)** |
| MT | `models/itm_gu_en_q4` (`shrink_mt.py` bs=32) | Apache-2.0 code / upstream-data weights | 28.39 MB | Bidirectional `Gu <-> En`; `5.45 MB` FP32 scales + dup dec | `-5.74 MB` saved by `ultra_smol` |
| MT | `udgamlabs/Paar-en-gu` (`ct2-int8` / ONNX) | **Apache-2.0** | 19.66 MB / 27.14 MB | **Unidirectional `En -> Gu` ONLY** (no `Paar-gu-en` exists!) | Unidirectional only |
| MT | Firefox / Bergamot (`en_gu` + `gu_en` int8) | MPL-2.0 / CC-BY | 28.55 MB `.zst` (~38 MB raw) | Two separate C++ `intgemm` models; trails on IN22-Conv | Larger & trails quality |

## Reproducing Everything

```bash
.venv/bin/python compress/shrink_v2.py --archives
.venv/bin/python compress/shrink_code.py
.venv/bin/python compress/shrink_samples.py
```
