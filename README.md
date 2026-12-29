# smol-gujju-translator

Ultra-compact, **100% offline** bidirectional **Gujarati ↔ English** Speech-to-Text, Speech-to-Speech, and Language Tutor pipeline.

## Architecture

```text
Audio (.wav, 16 kHz mono PCM)
  ├─► [STT] udgamlabs/shruti-gujarati (29.74 MB, 4-bit QAT Whistle/Cactus, auto Gu/En detection, Apache-2.0)
  ├─► [MT]  Pruned + tied + 4-bit MatMulNBits indic-translate-mini (≤ 28.39 MB, bidirectional Gu ↔ En)
  └─► [TTS] Zero-import pure-Python cepstral neural TTS (tts_engines/: Gu Female 20.8 KB, Gu Male 20.8 KB, En 26.7 KB)
        └─► Translated Text + Synthesized 16 kHz Speech (.wav)
```

## Quick Start

```bash
# 1. Install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Download & shrink models reproducibly (no binary weights stored in git)
python setup_models.py

# 3. Translate Gujarati or English speech offline
python smol_translator.py input.wav -o translated.wav
python smol_translator.py english.wav --tgt gu --voice male -o gujarati_male.wav
```

## Footprint Summary (Baseline)

| Component | Engine / Format | Disk Size |
|---|---|---:|
| **STT** (Gu + En) | `shruti-gujarati.cact` (4-bit QAT) | 29.74 MB |
| **MT** (Gu ↔ En) | Pruned 3,460-tok + tied 4-bit embeddings + Q4 `MatMulNBits` ONNX | 28.39 MB |
| **TTS** (Gu F/M + En) | Standalone zero-import pure-Python MLPs + cepstral vocoder | 0.07 MB (68.2 KB) |
| **Total Offline Bundle** | **End-to-end bidirectional S2ST** | **58.20 MB** |

## Repository Layout

- `smol_translator.py` — End-to-end offline STT → MT → TTS CLI & `SmolSpeechTranslator` API
- `translator_mt.py` — Compact NumPy + ONNX Runtime beam-search decoder with tied 4-bit shared embeddings
- `shrink_mt.py` — Vocabulary pruner (16,000 → 3,460 Gu+En tokens) and INT8 → INT4 `MatMulNBits` graph rewriter
- `setup_models.py` — Reproducible model fetcher and local quantizer
- `tts_engines/` — Zero-import standalone pure-Python TTS engines (`gu_female.py`, `gu_male.py`, `en_tts.py`)
