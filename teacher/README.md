# Smol Gujju Teacher & Conversational Instinct ("Taste") Layer

Tiny (**~52 KiB** active runtime: `taste_kb.json` + `tutor.py`) offline teacher-distilled conversational grounding layer and interactive bidirectional Gujarati ↔ English Language Teacher.

## 1. Verified Open-Source License Audit (`teacher/data/LICENSE_AUDIT.json`)

| Resource | Kind | License | Provenance & Role |
|---|---|---|---|
| `udgamlabs/Paar-en-gu` | Model (17.3M, 17.7 MB int8) | **Apache-2.0** | Verified `LICENSE` + `NOTICE`; distilled from MIT `IndicTrans2-200M` on `CC0-1.0` `IndicCorpV2`. Live En→Gu teacher & comparator (unidirectional En→Gu only). |
| `hari31416/indictrans2-indic-en-dist-200M-ONNX-int8` | Model (200M ONNX int8) | **MIT** | Official MIT `ai4bharat/indictrans2-indic-en-dist-200M` weights. Offline Gu→En distillation teacher. |
| `google/IndicGenBench_xorqa_in` | Dataset (`xorqa_gu_{train,dev}`) | **MIT** | First-party Google Research Gujarati↔English QA questions (40 train / 50 held-out dev eval). |
| `jay2219/Gujlish-Reasoning-Eval` | Dataset (`benchmark_v1`) | **MIT** | Verified MIT `LICENSE`; parallel English ↔ Romanized Gujlish prompts (10 train). |
| `mteb/IN22-Conv` (AI4Bharat) | Dataset (`guj_Gujr↔eng_Latn`) | **CC-BY-4.0** | Expert-authored everyday Indian conversation benchmark (attribution: AI4Bharat / Gala et al., 2023; strictly disjoint 70 train / 50 held-out eval). |
| `task439`, `samanantar`, `nllb-200`, `flores_plus`, `indic-talks`, `Hemanth-thunder/*`, `Samvaad_Eng_Guj` | Audited & Excluded | **REJECTED** | Flagged and excluded due to `Instance License: Unknown` (`task439` / `shahparth123`), `CC-BY-NC-4.0` (Samanantar/NLLB), `CC-BY-SA-4.0` (FLORES+), TED `CC-BY-NC-ND` (`indic-talks`), or unverified re-uploads. |

## 2. 5-Stage Hill-Climb Results (`python teacher/distill_eval.py`)

### A. 30-Sentence Conversational Instinct Benchmark (`teacher/bench_gu_en.json`)
| Stage | Overall chrF++ | Gu→En chrF++ | En→Gu chrF++ | Idiom/Taste Pass | Calque Traps | Avg Latency |
|---|---:|---:|---:|---:|---:|---:|
| Stage 0: Raw Baseline Student (`beam=3`) | 58.95 | 58.84 | 59.13 | 20/30 (66.7%) | 7 | 323.7 ms |
| Stage 1: + N-best Beam, Rep-Penalty & Teacher Log-Prior | 59.43 | 59.38 | 59.50 | 20/30 (66.7%) | 7 | 292.8 ms |
| Stage 2: + Orthography, Numbers (19–99) & Gujlish Transducer | 60.62 | 61.37 | 59.50 | 20/30 (66.7%) | 7 | 318.2 ms |
| Stage 3: + Cultural, Culinary & Kinship Span Grounding | 64.68 | 67.57 | 60.35 | 22/30 (73.3%) | 7 | 273.3 ms |
| **Stage 4: + Compositional Idiom Grammar & Gu Morph Repair** | **72.08** | **74.65** | **68.21** | **30/30 (100.0%)** | **0** | **303.9 ms** |
| *Comparator*: `udgamlabs/Paar-en-gu` (Apache-2.0, En→Gu only) | — | — | 62.47 | — | 1 | 64.3 ms |
| *Comparator*: `IndicTrans2-dist-200M` (MIT, 235 MB, Gu→En) | — | 59.31 | — | — | 2 | 112.5 ms |

### B. Strictly Held-Out 100-Pair External Eval (50 MIT `IndicGenBench` + 50 CC-BY-4.0 `IN22-Conv` = 200 Unseen Translations)
- **Baseline Stage 0**: `58.21` mean chrF++ (`61.06` Gu→En | `55.35` En→Gu; MIT `IndicGenBench` = `69.27`, CC-BY-4.0 `IN22-Conv` = `47.15`)
- **Hill-Climbed Student**: **`58.79` mean chrF++** (`62.24` Gu→En | **`55.33` En→Gu**, beating `udgamlabs/Paar-en-gu`'s `53.19` on held-out En→Gu by **+2.14 chrF++**; MIT `IndicGenBench` = **`69.54`**, CC-BY-4.0 `IN22-Conv` = **`48.03`**)

### C. `@stress-tester` Real Failure Suite Before → After
- **Suite 1 (12 Real Studio Human Gu→En Clips)**: Direct `57.8% → 89.3%` | S2S `61.2% → 96.2%`
- **Suite 2 (8 Colloquial/Idiom Gu→En Clips)**: Direct `71.9% → 95.8%` | S2S `45.8% → 88.5%` | Traps `5 → 0`
- **Suite 3 (10 Diverse En→Gu Sentences)**: Direct `84.2% → 97.5%` | S2S `62.7% → 78.5%` | Traps `6 → 0`
- **Suite 4 (Romanized Gujlish)**: Auto lang-detect `0/2 → 2/2`, Concept Recall `16.7% → 100.0%`

## 3. Drop-In Integration & Language Teacher API

```python
from teacher import TasteTranslator, GujjuTutor, detect_lang_with_gujlish, format_lesson

# 1. Drop-in conversational MT wrapper (preserves .dir and .translate(text, src, tgt, beam))
mt = TasteTranslator(SmolGujjuMT(model_dir))
lang = detect_lang_with_gujlish(text, stt_lang)

# 2. Interactive Language Teacher mode (--teach)
tutor = GujjuTutor(mt=mt)
lesson = tutor.teach("કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!", out_wav="lesson.wav")
print(format_lesson(lesson))
```
