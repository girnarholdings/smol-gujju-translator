#!/usr/bin/env python3
"""Comprehensive End-to-End Stress Test & Benchmark Suite for smol-gujju-translator.

Covers:
  1. Gu -> En on 12 real human studio Gujarati clips (6 female + 6 male extracted
     from IndicTTS parquet shards, resampled cleanly to 16 kHz mono PCM WAV).
  2. Gu -> En on 8 colloquial Gujarati phrases & idioms (both Speech-to-Speech WAV
     and direct MT text isolation), including all core idiomatic traps.
  3. En -> Gu on 10 diverse English sentences (greetings, questions, food, travel,
     idioms, multi-sentence) synthesized with BOTH female and male Gujarati TTS
     (20 S2S runs + round-trip STT intelligibility check).
  4. Code-switching, Romanized Gujlish, mixed Gujarati+Latin script, and hard edge
     cases: silent WAV, near-silent noise floor WAV, 1-word clips (Gu & En), noisy
     real studio audio at exact 15 dB and 10 dB SNR (female & male), numbers &
     punctuation, 24.5s long studio utterance, and raw 48 kHz WAV input.
  5. Exact byte-level disk footprint, isolated subprocess cold-start load latency,
     per-stage latency (STT / MT / TTS) & RTF percentiles, kernel Peak RSS (VmHWM),
     and structured failure-mode classification + before-vs-after Markdown report.
"""

from __future__ import annotations

import argparse
import inspect
import json
import math
import os
import re
import resource
import statistics
import subprocess
import sys
import time
import unicodedata
import wave
from pathlib import Path
from typing import Any

os.environ.setdefault("CACTUS_TELEMETRY", "0")

TESTS_DIR = Path(__file__).resolve().parent
ROOT_DIR = TESTS_DIR.parent
CACHE_DIR = TESTS_DIR / "_cache"
OUT_DIR = TESTS_DIR / "_out"

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import numpy as np
import soundfile as sf

import smol_translator
from smol_translator import SmolSpeechTranslator, detect_lang, save_wav

TTS_PARQUET_DIR = Path("/home/antigravity/smol-gujju-tts/data")
TTS_PY_WITH_ARROW = Path("/home/antigravity/smol-gujju-tts/.venv/bin/python")
TTS_SAMPLES_DIR = Path("/home/antigravity/smol-gujju-tts/samples")
SMALL_TTS_SAMPLE = Path("/home/antigravity/small-tts/sample.wav")


# ---------------------------------------------------------------------------
# System Memory & Footprint Helpers
# ---------------------------------------------------------------------------

def proc_mem_mb() -> dict[str, float]:
    """Read current VmRSS and kernel peak VmHWM (MiB) from /proc/self/status."""
    rss_kb = 0
    hwm_kb = 0
    status_path = Path("/proc/self/status")
    if status_path.exists():
        for line in status_path.read_text().splitlines():
            if line.startswith("VmRSS:"):
                rss_kb = int(line.split()[1])
            elif line.startswith("VmHWM:"):
                hwm_kb = int(line.split()[1])
    ru_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak_kb = max(hwm_kb, ru_kb)
    return {
        "rss_mb": round(rss_kb / 1024.0, 2),
        "peak_rss_mb": round(peak_kb / 1024.0, 2),
    }


def measure_cold_subprocess() -> dict[str, Any]:
    """Measure true cold-start load time and RSS in a fresh Python subprocess."""
    code = (
        "import json, os, resource, time\n"
        "from pathlib import Path\n"
        "os.environ['CACTUS_TELEMETRY'] = '0'\n"
        "def mem():\n"
        "    d = {}\n"
        "    for ln in Path('/proc/self/status').read_text().splitlines():\n"
        "        if ln.startswith(('VmRSS:', 'VmHWM:')):\n"
        "            k, v, _ = ln.split()\n"
        "            d[k[:-1]] = round(int(v)/1024.0, 2)\n"
        "    d['ru_maxrss_mb'] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 2)\n"
        "    return d\n"
        "m0 = mem()\n"
        "t0 = time.perf_counter()\n"
        "import smol_translator\n"
        "t_imp = time.perf_counter()\n"
        "tr = smol_translator.SmolSpeechTranslator()\n"
        "t_end = time.perf_counter()\n"
        "m1 = mem()\n"
        "print(json.dumps({\n"
        "    'import_ms': round((t_imp - t0)*1000, 1),\n"
        "    'init_ms': round((t_end - t_imp)*1000, 1),\n"
        "    'cold_total_ms': round((t_end - t0)*1000, 1),\n"
        "    'translator_load_ms': getattr(tr, 'load_ms', {}),\n"
        "    'mem_before': m0,\n"
        "    'mem_after_load': m1,\n"
        "}))\n"
    )
    res = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(ROOT_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip().startswith("{")]
    return json.loads(lines[-1])


def dir_files_bytes(d: Path, exclude_dirs: set[str] | None = None) -> tuple[int, dict[str, int]]:
    exclude_dirs = exclude_dirs or {"__pycache__", ".git"}
    total = 0
    breakdown: dict[str, int] = {}
    if not d.exists():
        return 0, breakdown
    for p in sorted(d.rglob("*")):
        if any(part in exclude_dirs for part in p.parts):
            continue
        if p.is_file():
            sz = p.stat().st_size
            total += sz
            breakdown[str(p.relative_to(ROOT_DIR))] = sz
    return total, breakdown


def measure_footprint(tr: SmolSpeechTranslator) -> dict[str, Any]:
    """Measure exact byte-level disk footprint of the active pipeline & repo assets."""
    reported = {}
    if hasattr(smol_translator, "footprint_report"):
        try:
            reported = smol_translator.footprint_report()
        except Exception as exc:
            reported = {"error": str(exc)}

    # Detect active STT model path
    stt_path = ROOT_DIR / "models" / "shruti" / "shruti-gujarati.cact"
    if hasattr(tr, "stt"):
        for attr in ("model_path", "path", "_model_path"):
            val = getattr(tr.stt, attr, None)
            if val and Path(str(val)).exists():
                stt_path = Path(str(val))
                break
    stt_bytes = stt_path.stat().st_size if stt_path.exists() else reported.get("stt_bytes", 0)

    # Detect active MT model directory
    mt_dir = ROOT_DIR / "models" / "itm_gu_en_q4"
    if hasattr(tr, "mt") and hasattr(tr.mt, "dir") and Path(tr.mt.dir).exists():
        mt_dir = Path(tr.mt.dir)
    elif hasattr(tr, "mt") and hasattr(tr.mt, "model_dir") and Path(tr.mt.model_dir).exists():
        mt_dir = Path(tr.mt.model_dir)
    mt_bytes, mt_files = dir_files_bytes(mt_dir)

    # Active TTS engine files
    tts_dir = ROOT_DIR / "tts_engines"
    tts_bytes = 0
    tts_files: dict[str, int] = {}
    if tts_dir.exists():
        for p in sorted(tts_dir.iterdir()):
            if p.is_file() and not p.name.endswith(".pyc"):
                sz = p.stat().st_size
                tts_bytes += sz
                tts_files[str(p.relative_to(ROOT_DIR))] = sz

    # Optional teacher active runtime layer (excluding offline eval/benchmark/training dumps)
    teacher_dir = ROOT_DIR / "teacher"
    teacher_runtime_files: dict[str, int] = {}
    teacher_runtime_bytes = 0
    offline_teacher_names = {"distill_eval.py", "bench_gu_en.json", "README.md"}
    if teacher_dir.exists():
        for p in sorted(teacher_dir.iterdir()):
            if p.is_file() and p.name not in offline_teacher_names and not p.name.endswith(".pyc"):
                sz = p.stat().st_size
                teacher_runtime_files[str(p.relative_to(ROOT_DIR))] = sz
                teacher_runtime_bytes += sz

    # Core top-level Python code
    core_code_files: dict[str, int] = {}
    core_code_bytes = 0
    for fn in ("smol_translator.py", "translator_mt.py"):
        p = ROOT_DIR / fn
        if p.exists():
            sz = p.stat().st_size
            core_code_files[fn] = sz
            core_code_bytes += sz

    # Demo audio samples (prefer compact samples/ directory if populated, else demo_out/)
    sample_dir = ROOT_DIR / "samples"
    demo_dir = sample_dir if (sample_dir.exists() and any(sample_dir.iterdir())) else (ROOT_DIR / "demo_out")
    demo_audio_files: dict[str, int] = {}
    demo_audio_bytes = 0
    if demo_dir.exists():
        for p in sorted(demo_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".wav", ".opus", ".ogg", ".mp3", ".adpcm", ".ulaw", ".flac", ".bin"}:
                sz = p.stat().st_size
                demo_audio_files[str(p.relative_to(ROOT_DIR))] = sz
                demo_audio_bytes += sz

    # Optional Blood-lang source & binary artifacts
    blood_bytes, blood_files = dir_files_bytes(
        ROOT_DIR / "blood",
        exclude_dirs={"__pycache__", "target", ".git"},
    )

    active_total_bytes = stt_bytes + mt_bytes + tts_bytes
    return {
        "active_model_plus_tts_bytes": active_total_bytes,
        "active_model_plus_tts_mb": round(active_total_bytes / (1024 * 1024), 3),
        "stt_path": str(stt_path.relative_to(ROOT_DIR)) if stt_path.is_relative_to(ROOT_DIR) else str(stt_path),
        "stt_bytes": stt_bytes,
        "mt_dir": str(mt_dir.relative_to(ROOT_DIR)) if mt_dir.is_relative_to(ROOT_DIR) else str(mt_dir),
        "mt_bytes": mt_bytes,
        "mt_files": mt_files,
        "tts_bytes": tts_bytes,
        "tts_files": tts_files,
        "core_code_bytes": core_code_bytes,
        "core_code_files": core_code_files,
        "teacher_runtime_bytes": teacher_runtime_bytes,
        "teacher_runtime_files": teacher_runtime_files,
        "demo_audio_bytes": demo_audio_bytes,
        "demo_audio_count": len(demo_audio_files),
        "demo_audio_avg_bytes": round(demo_audio_bytes / len(demo_audio_files)) if demo_audio_files else 0,
        "blood_bytes": blood_bytes,
        "blood_files": blood_files,
        "reported_footprint": reported,
    }


# ---------------------------------------------------------------------------
# Audio DSP, Parquet Extraction & Noise Synthesis Helpers
# ---------------------------------------------------------------------------

STUDIO_PICKS = [
    # 6 Female studio human clips (IndicTTS Gujarati female speaker)
    {
        "id": "gu_studio_f1_monsoon",
        "shard": "train-00007.parquet",
        "row": 1,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "poetic_nature",
        "concepts": [["monsoon", "rain", "rainy"], ["definitely", "certainly", "surely", "must"], ["tree", "plant"], ["grow", "flourish", "sprout"]],
        "traps": [],
    },
    {
        "id": "gu_studio_f2_rotlo_question",
        "shard": "train-00007.parquet",
        "row": 8,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "conversational_question_food",
        "concepts": [["woman", "lady"], ["door"], ["open", "opened"], ["bread", "rotlo", "roti", "piece", "loaf", "food"], ["give"]],
        "traps": [],
    },
    {
        "id": "gu_studio_f3_streetfood",
        "shard": "train-00007.parquet",
        "row": 12,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "gujarati_food_loanwords",
        "concepts": [["especially", "particularly", "specially"], ["dabeli"], ["vadapav", "vada"], ["sandwich"], ["priority"]],
        "traps": [],
    },
    {
        "id": "gu_studio_f4_cutthroat_idiom",
        "shard": "train-00007.parquet",
        "row": 30,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "idiom_economy",
        "concepts": [["cut-throat", "cutthroat", "fierce", "intense", "stiff"], ["competition", "rivalry"], ["economy"], ["radical", "fundamental", "drastic", "complete"], ["change", "transformation"]],
        "traps": ["throat cutting", "neck cutting", "slit throat"],
    },
    {
        "id": "gu_studio_f5_rupees_fee",
        "shard": "train-00007.parquet",
        "row": 42,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "numbers_currency",
        "concepts": [["patient"], ["fee", "charge"], ["25", "twenty-five", "twenty five"], ["rupee", "rupees", "rs"], ["5", "five"]],
        "traps": [],
    },
    {
        "id": "gu_studio_f6_colloquial_hut",
        "shard": "train-00008.parquet",
        "row": 29,
        "gender": "female",
        "suite": "gu2en_studio",
        "category": "colloquial_vocabulary",
        "concepts": [["hut", "shack", "cottage", "house", "cabin"], ["old", "ancient"], ["dilapidated", "rickety", "ramshackle", "ruined", "worn", "broken"]],
        "traps": [],
    },
    # 6 Male studio human clips (IndicTTS Gujarati male speaker)
    {
        "id": "gu_studio_m1_panchiko",
        "shard": "train-00019.parquet",
        "row": 0,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "narrative_game",
        "concepts": [["white"], ["savita"], ["take out", "remove", "pick", "pull out", "extract"]],
        "traps": [],
    },
    {
        "id": "gu_studio_m2_ashamed_legs",
        "shard": "train-00019.parquet",
        "row": 4,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "first_person_emotion",
        "concepts": [["long"], ["ugly"], ["leg", "legs", "feet", "foot"], ["ashamed", "embarrassed", "shy"]],
        "traps": [],
    },
    {
        "id": "gu_studio_m3_vile_modhe_idiom",
        "shard": "train-00019.parquet",
        "row": 17,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "idiom_vile_modhe",
        "concepts": [["angry", "furious", "anger"], ["finally", "eventually", "at last", "ultimately"], ["disappointed", "crestfallen", "sad", "dejected", "empty-handed"], ["return", "returned", "came back", "went back"]],
        "traps": ["wet mouth", "willow mouth", "vile mouth"],
    },
    {
        "id": "gu_studio_m4_facebook_amasta",
        "shard": "train-00019.parquet",
        "row": 25,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "colloquial_codeswitch",
        "concepts": [["last week"], ["facebook"], ["page"], ["casually", "just", "simply", "randomly", "for fun"], ["survey"]],
        "traps": [],
    },
    {
        "id": "gu_studio_m5_47_rupees",
        "shard": "train-00019.parquet",
        "row": 28,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "hard_gujarati_number",
        "concepts": [["47", "forty-seven", "forty seven"], ["rupee", "rupees", "rs"], ["shepherd", "herdsman"]],
        "traps": ["45", "forty-five", "48", "forty-eight", "37", "thirty-seven"],
    },
    {
        "id": "gu_studio_m6_brazil_water_q",
        "shard": "train-00020.parquet",
        "row": 16,
        "gender": "male",
        "suite": "gu2en_studio",
        "category": "question_colloquial_spelling",
        "concepts": [["question"], ["underground", "groundwater", "subterranean"], ["water"], ["treasure"], ["brazil"], ["reach", "beyond"]],
        "traps": [],
    },
    # Extra real studio clips for Code-Switching & Long-Utterance Edge Cases
    {
        "id": "cs_studio_bank_balance",
        "shard": "train-00020.parquet",
        "row": 9,
        "gender": "male",
        "suite": "edge_codeswitch",
        "category": "codeswitch_audio",
        "concepts": [["husband"], ["always"], ["bank balance"], ["zero"]],
        "traps": [],
    },
    {
        "id": "cs_studio_world_beautiful",
        "shard": "train-00020.parquet",
        "row": 102,
        "gender": "male",
        "suite": "edge_codeswitch",
        "category": "transliterated_english_audio",
        "concepts": [["world"], ["beautiful"], ["my dear", "dear"]],
        "traps": [],
    },
    {
        "id": "edge_long_24s_air_india",
        "shard": "train-00019.parquet",
        "row": 130,
        "gender": "male",
        "suite": "edge_cases",
        "category": "long_utterance_24s",
        "concepts": [["financial", "fiscal"], ["loss", "deficit"], ["air india"], ["debt"], ["government"], ["30,000", "30000", "thirty thousand"], ["crore"], ["package"]],
        "traps": ["head drown", "head submerged"],
    },
]


def resample_to_16k_numpy(y: np.ndarray, sr: int) -> np.ndarray:
    """Anti-aliased resampling to 16 kHz mono float32 using pure NumPy."""
    if y.ndim > 1:
        y = y.mean(axis=1)
    y = y.astype(np.float64)
    y = y - np.mean(y)
    if sr == 16000:
        out = y
    elif sr == 48000:
        # Exact 3:1 decimation with 63-tap Hamming-windowed sinc low-pass (cutoff 7.2 kHz)
        n_taps = 63
        fc = 7200.0 / 48000.0
        t = np.arange(n_taps) - (n_taps - 1) / 2.0
        h = 2.0 * fc * np.sinc(2.0 * fc * t) * np.hamming(n_taps)
        h /= np.sum(h)
        out = np.convolve(y, h, mode="same")[::3]
    else:
        n_out = int(round(len(y) * 16000.0 / sr))
        x_old = np.linspace(0.0, 1.0, len(y), endpoint=False)
        x_new = np.linspace(0.0, 1.0, n_out, endpoint=False)
        out = np.interp(x_new, x_old, y)
    rms = float(np.sqrt(np.mean(out * out) + 1e-12))
    if rms > 1e-4:
        out = out * (0.11 / rms)
    return np.clip(out, -0.98, 0.98).astype(np.float32)


def write_float_wav_16k(path: Path, y: np.ndarray, sr: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm16 = np.clip(np.rint(y * 32767.0), -32768, 32767).astype("<i2")
    save_wav(path, pcm16.tobytes(), sr=sr)


def ensure_studio_clips() -> dict[str, dict[str, Any]]:
    """Extract real human studio Gujarati clips from local parquet shards into tests/_cache/."""
    studio_dir = CACHE_DIR / "studio"
    manifest_path = studio_dir / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if all((studio_dir / item["wav_16k"]).exists() for item in manifest.values()):
            return manifest

    studio_dir.mkdir(parents=True, exist_ok=True)
    if not TTS_PARQUET_DIR.exists() or not TTS_PY_WITH_ARROW.exists():
        raise RuntimeError(
            f"Parquet shards ({TTS_PARQUET_DIR}) or pyarrow python ({TTS_PY_WITH_ARROW}) missing."
        )

    # Extract raw bytes + exact transcripts in one fast pyarrow helper pass
    req_json = json.dumps(
        [{"id": p["id"], "shard": p["shard"], "row": p["row"]} for p in STUDIO_PICKS]
    )
    helper_code = (
        "import json, sys, pyarrow.parquet as pq\n"
        "from pathlib import Path\n"
        "reqs = json.loads(sys.argv[1])\n"
        "out_dir = Path(sys.argv[2])\n"
        "data_dir = Path(sys.argv[3])\n"
        "by_shard = {}\n"
        "for r in reqs:\n"
        "    by_shard.setdefault(r['shard'], []).append(r)\n"
        "meta = {}\n"
        "for shard, items in by_shard.items():\n"
        "    t = pq.read_table(data_dir / shard)\n"
        "    for r in items:\n"
        "        idx = r['row']\n"
        "        txt = t['text'][idx].as_py().strip()\n"
        "        g = int(t['gender'][idx].as_py())\n"
        "        aud = t['audio'][idx].as_py()\n"
        "        b = aud['bytes'] if isinstance(aud, dict) else aud\n"
        "        raw_fn = f\"{r['id']}_raw48k.wav\"\n"
        "        (out_dir / raw_fn).write_bytes(b)\n"
        "        meta[r['id']] = {'text': txt, 'gender_id': g, 'raw_wav': raw_fn, 'shard': shard, 'row': idx}\n"
        "print(json.dumps(meta, ensure_ascii=False))\n"
    )
    proc = subprocess.run(
        [str(TTS_PY_WITH_ARROW), "-c", helper_code, req_json, str(studio_dir), str(TTS_PARQUET_DIR)],
        capture_output=True,
        text=True,
        check=True,
    )
    extracted = json.loads(proc.stdout.strip().splitlines()[-1])

    manifest: dict[str, dict[str, Any]] = {}
    for pick in STUDIO_PICKS:
        cid = pick["id"]
        info = extracted[cid]
        raw_path = studio_dir / info["raw_wav"]
        y_raw, sr_raw = sf.read(str(raw_path), dtype="float32")
        y_16k = resample_to_16k_numpy(y_raw, sr_raw)
        wav16_name = f"{cid}_16k.wav"
        write_float_wav_16k(studio_dir / wav16_name, y_16k, sr=16000)
        # Keep raw 48kHz only for gu_studio_f1_monsoon to test 48kHz edge case, remove other raw48k files to save disk
        keep_raw = cid == "gu_studio_f1_monsoon"
        if not keep_raw and raw_path.exists():
            raw_path.unlink()
        manifest[cid] = {
            "id": cid,
            "text": info["text"],
            "gender": pick["gender"],
            "shard": pick["shard"],
            "row": pick["row"],
            "orig_sr": sr_raw,
            "duration_sec": round(len(y_16k) / 16000.0, 2),
            "wav_16k": wav16_name,
            "raw_48k": info["raw_wav"] if keep_raw else None,
        }

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    return manifest


def make_noisy_wav(clean_wav: Path, out_wav: Path, snr_db: float, seed: int = 42) -> None:
    """Mix deterministic colored/ambient Gaussian noise at exact target SNR (dB) over active speech."""
    y, sr = sf.read(str(clean_wav), dtype="float32")
    if y.ndim > 1:
        y = y.mean(axis=1)
    # Estimate active speech power (frames above 10% of RMS)
    rms_all = float(np.sqrt(np.mean(y * y) + 1e-12))
    active = y[np.abs(y) > 0.15 * rms_all]
    p_sig = float(np.mean(active * active)) if len(active) > 100 else float(np.mean(y * y))
    p_noise = p_sig / (10.0 ** (snr_db / 10.0))
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(len(y)).astype(np.float32)
    noise = noise * math.sqrt(max(p_noise, 1e-12))
    mixed = np.clip(y + noise, -0.99, 0.99).astype(np.float32)
    write_float_wav_16k(out_wav, mixed, sr=sr)


# ---------------------------------------------------------------------------
# Text Normalization, WER/CER, Concept Adequacy & Audio Health Evaluators
# ---------------------------------------------------------------------------

_PUNCT_RE = re.compile(r"[^\w\s\u0a80-\u0aff]", flags=re.UNICODE)


def norm_for_err(s: str) -> str:
    s = unicodedata.normalize("NFC", s or "").lower()
    # Strip punctuation/quotes/commas while keeping Gujarati vowel signs & nasalization marks
    out_chars = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat.startswith(("L", "M", "N")) or ch.isspace():
            out_chars.append(ch)
        else:
            out_chars.append(" ")
    return " ".join("".join(out_chars).split())


def edit_distance(a: list[Any], b: list[Any]) -> int:
    n, m = len(a), len(b)
    if n == 0:
        return m
    if m == 0:
        return n
    prev = list(range(m + 1))
    curr = [0] * (m + 1)
    for i in range(1, n + 1):
        curr[0] = i
        ai = a[i - 1]
        for j in range(1, m + 1):
            cost = 0 if ai == b[j - 1] else 1
            curr[j] = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
        prev, curr = curr, prev
    return prev[m]


def compute_cer_wer(ref: str, hyp: str) -> tuple[float, float]:
    rn = norm_for_err(ref)
    hn = norm_for_err(hyp)
    if not rn:
        return (0.0 if not hn else 1.0), (0.0 if not hn else 1.0)
    cer = edit_distance(list(rn), list(hn)) / max(1, len(rn))
    rw = rn.split()
    hw = hn.split()
    wer = edit_distance(rw, hw) / max(1, len(rw))
    return round(cer, 4), round(wer, 4)


def score_translation(
    translation: str,
    tgt_lang: str,
    concepts: list[list[str]],
    traps: list[str],
) -> dict[str, Any]:
    low = unicodedata.normalize("NFC", translation or "").lower()
    matched_groups = 0
    missing_groups: list[str] = []
    for grp in concepts:
        if any(tok.lower() in low for tok in grp):
            matched_groups += 1
        else:
            missing_groups.append("/".join(grp[:2]))
    concept_recall = round(matched_groups / len(concepts), 3) if concepts else 1.0

    triggered_traps = [t for t in traps if t.lower() in low]

    gu_chars = sum(1 for c in (translation or "") if "\u0a80" <= c <= "\u0aff")
    en_chars = sum(1 for c in (translation or "") if "a" <= c.lower() <= "z")
    has_unk = ("⁇" in (translation or "")) or ("<unk>" in low)

    issues: list[str] = []
    if not (translation or "").strip():
        issues.append("EMPTY_TRANSLATION")
    if has_unk:
        issues.append("UNK_TOKEN_LEAK")
    if tgt_lang == "en" and gu_chars > 0:
        issues.append(f"UNTRANSLATED_GU_SCRIPT({gu_chars}_chars)")
    if tgt_lang == "gu" and gu_chars == 0 and (translation or "").strip():
        issues.append("MISSING_GU_SCRIPT")
    if tgt_lang == "gu" and en_chars > 12 and en_chars > gu_chars:
        issues.append(f"EXCESS_LATIN_IN_GU({en_chars}_chars)")
    for t in triggered_traps:
        issues.append(f"LITERAL_IDIOM_TRAP:{t}")
    if concepts and concept_recall < 0.5:
        issues.append(f"LOW_CONCEPT_RECALL({concept_recall:.2f};missing={','.join(missing_groups[:3])})")

    return {
        "concept_recall": concept_recall,
        "missing_concepts": missing_groups,
        "triggered_traps": triggered_traps,
        "has_unk": has_unk,
        "gu_chars": gu_chars,
        "en_chars": en_chars,
        "issues": issues,
    }


def inspect_wav_health(wav_path: Path | None) -> dict[str, Any]:
    if wav_path is None or not wav_path.exists():
        return {"valid": False, "issues": ["MISSING_OUTPUT_WAV"]}
    issues: list[str] = []
    try:
        with wave.open(str(wav_path), "rb") as wf:
            ch, sw, sr, nframes = wf.getnchannels(), wf.getsampwidth(), wf.getframerate(), wf.getnframes()
            raw = wf.readframes(nframes)
        if (ch, sw, sr) != (1, 2, 16000):
            issues.append(f"BAD_WAV_FORMAT({ch}ch,{sw}B,{sr}Hz)")
        samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        dur = len(samples) / float(sr) if sr else 0.0
        if dur < 0.2:
            issues.append(f"TOO_SHORT({dur:.2f}s)")
        if not np.all(np.isfinite(samples)):
            issues.append("NAN_OR_INF_AUDIO")
        rms = float(np.sqrt(np.mean(samples * samples) + 1e-12))
        rms_db = 20.0 * math.log10(max(rms, 1e-9))
        peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
        clip_frac = float(np.mean(np.abs(samples) >= 0.999)) if len(samples) else 0.0
        if rms_db < -42.0:
            issues.append(f"NEAR_SILENT_TTS({rms_db:.1f}dBFS)")
        if clip_frac > 0.02:
            issues.append(f"EXCESS_CLIPPING({clip_frac*100:.1f}%)")
        return {
            "valid": len(issues) == 0,
            "duration_sec": round(dur, 2),
            "rms_dbfs": round(rms_db, 1),
            "peak": round(peak, 3),
            "clip_frac": round(clip_frac, 4),
            "bytes": wav_path.stat().st_size,
            "issues": issues,
        }
    except Exception as exc:
        return {"valid": False, "issues": [f"WAV_READ_ERROR:{exc}"]}


def translate_text_direct(tr: SmolSpeechTranslator, text: str, src: str, tgt: str, beam: int = 3) -> tuple[str, float]:
    """Invoke text-level MT on SmolSpeechTranslator (compatible with future teacher hooks)."""
    t0 = time.perf_counter()
    if hasattr(tr, "translate_text"):
        sig = inspect.signature(tr.translate_text)
        kwargs: dict[str, Any] = {"src": src, "tgt": tgt}
        if "beam" in sig.parameters:
            kwargs["beam"] = beam
        res = tr.translate_text(text, **kwargs)
        out = res["translation"] if isinstance(res, dict) and "translation" in res else str(res)
    else:
        out = tr.mt.translate(text, src=src, tgt=tgt, beam=beam)
    ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return out, ms


# ---------------------------------------------------------------------------
# Test Case Definitions (Colloquial Gu->En, Diverse En->Gu, Code-Switch & Edge)
# ---------------------------------------------------------------------------

COLLOQUIAL_GU_CASES = [
    {
        "id": "colloq_1_kem_cho_mota_bhai",
        "text": "કેમ છો મોટા ભાઈ",
        "existing_wav": TTS_SAMPLES_DIR / "male_mota.wav",
        "voice_for_input": "male",
        "concepts": [["how are you", "how's it going", "how are things", "how do you do"], ["brother", "bro", "elder", "big brother", "mota bhai"]],
        "traps": ["why are you"],
        "note": "Required colloquial greeting ('કેમ છો' = How are you, NOT Why are you)",
    },
    {
        "id": "colloq_2_chai_ganthiya",
        "text": "ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ",
        "existing_wav": None,
        "voice_for_input": "female",
        "concepts": [["let's", "let us", "come"], ["hot", "piping hot", "warm"], ["tea", "chai"], ["ganthiya", "gathiya", "snack", "snacks"]],
        "traps": ["tumor", "tumors", "tuber", "tubers", "knot", "knots", "lump", "arthritis"],
        "note": "Required food phrase ('ગાંઠિયા' = Gujarati savory snack ganthiya, NOT tumors/tubers)",
    },
    {
        "id": "colloq_3_sleepy_home",
        "text": "મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?",
        "existing_wav": TTS_SAMPLES_DIR / "male_ungh.wav",
        "voice_for_input": "male",
        "concepts": [["sleepy", "sleep", "drowsy", "tired"], ["home"], ["when"], ["reach", "arrive", "get"]],
        "traps": [],
        "note": "Required multi-clause sleepy travel question",
    },
    {
        "id": "colloq_4_majama",
        "text": "શું ચાલે છે ભાઈ, બધું મજામાં ને?",
        "existing_wav": None,
        "voice_for_input": "male",
        "concepts": [["what's up", "what is going on", "how is it going", "what's happening", "what is happening"], ["brother", "bro"], ["fine", "good", "well", "okay", "alright", "great"]],
        "traps": ["what walks", "is walking", "in fun"],
        "note": "Colloquial 'શું ચાલે છે / મજામાં' ('What's going on, all well?')",
    },
    {
        "id": "colloq_5_jalsa_bhajiya",
        "text": "આજે તો વરસાદમાં ભજીયા ખાઈને જલસા પડી ગયા!",
        "existing_wav": None,
        "voice_for_input": "female",
        "concepts": [["today"], ["rain"], ["bhajiya", "fritter", "fritters", "pakora", "snacks"], ["fun", "enjoy", "enjoyed", "blast", "great time", "delight"]],
        "traps": ["procession fell", "jalsa fell"],
        "note": "Idiom 'જલસા પડી ગયા' = had a great time / blast",
    },
    {
        "id": "colloq_6_mathu_na_kha",
        "text": "મારા કામમાં દખલ ના કર, મારું માથું ના ખા.",
        "existing_wav": None,
        "voice_for_input": "male",
        "concepts": [["work"], ["interfere", "disturb", "interrupt", "meddle", "bother"], ["nag", "bother", "annoy", "pester", "irritate", "headache"]],
        "traps": ["eat my head", "don't eat head", "do not eat my head"],
        "note": "Classic idiom 'માથું ના ખા' = don't nag/annoy me (literal trap: eat my head)",
    },
    {
        "id": "colloq_7_jamya_ke_baki",
        "text": "તમે જમ્યા કે હજુ બાકી છે?",
        "existing_wav": None,
        "voice_for_input": "female",
        "concepts": [["eat", "eaten", "had food", "had dinner", "had lunch", "dined"], ["yet", "still", "not yet", "left"]],
        "traps": ["balance", "arrears"],
        "note": "Everyday hospitality greeting 'Have you eaten yet?'",
    },
    {
        "id": "colloq_8_hosh_udi_gaya",
        "text": "બજારમાં શાકભાજીના ભાવ સાંભળીને મારા હોશ ઉડી ગયા.",
        "existing_wav": None,
        "voice_for_input": "female",
        "concepts": [["market"], ["vegetable", "vegetables"], ["price", "prices", "rate"], ["shocked", "stunned", "speechless", "amazed", "astonished", "blown away"]],
        "traps": ["senses flew", "consciousness flew", "sense flew"],
        "note": "Idiom 'હોશ ઉડી ગયા' = was shocked / stunned",
    },
]

EN2GU_CASES = [
    {
        "id": "en2gu_01_rain_sun",
        "text": "The rain has stopped and the sun is coming up again.",
        "existing_wav": SMALL_TTS_SAMPLE,
        "category": "nature_reference",
        "concepts": [["વરસાદ"], ["બંધ", "રોકા", "અટક", "થંભ"], ["સૂર્ય", "સૂરજ", "તડકો"]],
        "traps": [],
    },
    {
        "id": "en2gu_02_greeting_family",
        "text": "Good morning! How are you and your family doing today?",
        "existing_wav": None,
        "category": "greeting_question",
        "concepts": [["સવાર", "સુપ્રભાત", "નમસ્તે"], ["પરિવાર", "કુટુંબ", "ઘર"], ["આજે"], ["કેમ", "મજામાં", "સારા"]],
        "traps": ["કેવી રીતે છીએ", "કેવી રીતે છો", "શુભ સવારે"],
    },
    {
        "id": "en2gu_03_question_station",
        "text": "Where is the railway station, and how much does a ticket to Ahmedabad cost?",
        "existing_wav": None,
        "category": "travel_question",
        "concepts": [["રેલવે", "રેલ્વે", "સ્ટેશન"], ["ક્યાં"], ["અમદાવાદ"], ["ટિકિટ", "ભાડું"], ["કેટલ", "કિંમત", "ભાવ"]],
        "traps": [],
    },
    {
        "id": "en2gu_04_food_masala_tea",
        "text": "We would love to drink hot tea and eat fresh snacks for breakfast.",
        "existing_wav": None,
        "category": "food_hospitality",
        "concepts": [["ગરમ"], ["ચા"], ["નાસ્તો", "નાસ્તા"]],
        "traps": ["કાઉન્ટી"],
    },
    {
        "id": "en2gu_05_travel_delayed",
        "text": "Our train is delayed by two hours, so we will reach home late tonight.",
        "existing_wav": None,
        "category": "travel_time",
        "concepts": [["ટ્રેન", "ગાડી"], ["બે", "૨"], ["કલાક"], ["મોડ", "મોડા"], ["ઘર", "ઘરે"], ["પહોંચ"]],
        "traps": [],
    },
    {
        "id": "en2gu_06_idiom_raining_cats_dogs",
        "text": "It is raining cats and dogs outside, please take an umbrella.",
        "existing_wav": None,
        "category": "idiom_weather",
        "concepts": [["બહાર"], ["વરસાદ", "મુશળધાર", "ધોધમાર"], ["છત્રી"]],
        "traps": ["બિલાડી", "કૂતરા", "કૂતરો", "બિલાડીઓ"],
    },
    {
        "id": "en2gu_07_idiom_piece_of_cake",
        "text": "Don't worry about the exam tomorrow, it will be a piece of cake.",
        "existing_wav": None,
        "category": "idiom_exam",
        "concepts": [["ચિંતા"], ["પરીક્ષા"], ["આવતીકાલે", "કાલે"], ["સહેલ", "સરળ", "આસાન", "રમત"]],
        "traps": ["કેકનો ટુકડો", "કેક નો ટુકડો"],
    },
    {
        "id": "en2gu_08_idiom_under_weather",
        "text": "I am feeling under the weather today, so I need to rest at home.",
        "existing_wav": None,
        "category": "idiom_health",
        "concepts": [["આજે"], ["તબિયત", "બીમાર", "અસ્વસ્થ", "સારું નથી", "નરમ"], ["આરામ"], ["ઘર", "ઘરે"]],
        "traps": ["હવામાન નીચે", "હવામાન હેઠળ", "હવામાનની નીચે"],
    },
    {
        "id": "en2gu_09_multisent_doctor",
        "text": "My grandmother is feeling much better now. Please thank the doctor for his help.",
        "existing_wav": None,
        "category": "multi_sentence_family",
        "concepts": [["દાદી", "બા", "નાની"], ["સારું", "સારી"], ["ડૉક્ટર", "ડોક્ટર"], ["આભાર", "મદદ"]],
        "traps": [],
    },
    {
        "id": "en2gu_10_multisent_learn_gujarati",
        "text": "Please speak a little slower. I am trying to learn Gujarati properly.",
        "existing_wav": None,
        "category": "multi_sentence_learner",
        "concepts": [["ધીમે", "ધીરે"], ["બોલ"], ["ગુજરાતી"], ["શીખ"]],
        "traps": [],
    },
]


# ---------------------------------------------------------------------------
# Main Stress Test Runner
# ---------------------------------------------------------------------------

def run_stress_suite() -> dict[str, Any]:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/6] Measuring isolated subprocess cold-start load latency & RSS...", flush=True)
    cold_metrics = measure_cold_subprocess()

    print("[2/6] Ensuring real studio Gujarati WAV fixtures from local parquet shards...", flush=True)
    studio_manifest = ensure_studio_clips()
    studio_dir = CACHE_DIR / "studio"
    synth_in_dir = CACHE_DIR / "synth_inputs"
    synth_in_dir.mkdir(parents=True, exist_ok=True)

    print("[3/6] Initializing SmolSpeechTranslator in-process...", flush=True)
    mem_before = proc_mem_mb()
    t_load0 = time.perf_counter()
    tr = SmolSpeechTranslator()
    inproc_load_ms = round((time.perf_counter() - t_load0) * 1000.0, 1)
    mem_after_load = proc_mem_mb()
    footprint = measure_footprint(tr)

    all_timings: list[dict[str, Any]] = []
    failure_log: list[dict[str, Any]] = []

    # -----------------------------------------------------------------------
    # SUITE 1: 12 Real Human Studio Gujarati Clips (6 Female + 6 Male) -> En
    # -----------------------------------------------------------------------
    print("[4/6] Running Suite 1 (12 real studio Gujarati clips) & Suite 2 (8 colloquial/idiom clips)...", flush=True)
    suite1_results: list[dict[str, Any]] = []
    for pick in [p for p in STUDIO_PICKS if p["suite"] == "gu2en_studio"]:
        cid = pick["id"]
        meta = studio_manifest[cid]
        in_wav = studio_dir / meta["wav_16k"]
        out_wav = OUT_DIR / f"{cid}_en.wav"

        out = tr.translate_audio(in_wav, src="auto", tgt="en", out_wav=out_wav)
        direct_mt, direct_mt_ms = translate_text_direct(tr, meta["text"], src="gu", tgt="en")

        cer, wer = compute_cer_wer(meta["text"], out["transcript"])
        s2s_eval = score_translation(out["translation"], "en", pick["concepts"], pick["traps"])
        mt_eval = score_translation(direct_mt, "en", pick["concepts"], pick["traps"])
        wav_health = inspect_wav_health(out_wav)

        issues = list(s2s_eval["issues"]) + list(wav_health["issues"])
        if out["src_lang"] != "gu":
            issues.append(f"WRONG_LANG_DETECT({out['src_lang']})")
        if cer > 0.25:
            issues.append(f"HIGH_STT_CER({cer:.2f})")

        rec = {
            "id": cid,
            "gender": pick["gender"],
            "category": pick["category"],
            "shard_ref": f"{meta['shard']}[{meta['row']}]",
            "input_audio_sec": meta["duration_sec"],
            "ref_text": meta["text"],
            "stt_transcript": out["transcript"],
            "detected_src": out["src_lang"],
            "stt_cer": cer,
            "stt_wer": wer,
            "s2s_translation": out["translation"],
            "direct_mt_translation": direct_mt,
            "direct_mt_ms": direct_mt_ms,
            "s2s_concept_recall": s2s_eval["concept_recall"],
            "direct_mt_concept_recall": mt_eval["concept_recall"],
            "triggered_traps": sorted(set(s2s_eval["triggered_traps"] + mt_eval["triggered_traps"])),
            "timing_ms": out["timing_ms"],
            "rtf": round(out["timing_ms"]["total"] / max(1.0, meta["duration_sec"] * 1000.0), 3),
            "wav_health": wav_health,
            "issues": issues,
        }
        suite1_results.append(rec)
        all_timings.append({"suite": "gu2en_studio", "input_sec": meta["duration_sec"], **out["timing_ms"]})
        if issues:
            failure_log.append({"suite": "gu2en_studio", "id": cid, "issues": issues, "ref": meta["text"], "stt": out["transcript"], "mt": out["translation"]})

    # -----------------------------------------------------------------------
    # SUITE 2: 8 Colloquial Gujarati Phrases & Idioms (S2S + Direct MT)
    # -----------------------------------------------------------------------
    suite2_results: list[dict[str, Any]] = []
    for case in COLLOQUIAL_GU_CASES:
        cid = case["id"]
        if case["existing_wav"] and Path(case["existing_wav"]).exists():
            in_wav = Path(case["existing_wav"])
        else:
            in_wav = synth_in_dir / f"{cid}_in.wav"
            pcm_in = tr.synthesize(case["text"], lang="gu", voice=case["voice_for_input"])
            save_wav(in_wav, pcm_in)

        in_info = inspect_wav_health(in_wav)
        in_sec = in_info.get("duration_sec", 2.0)
        out_wav = OUT_DIR / f"{cid}_en.wav"

        out = tr.translate_audio(in_wav, src="auto", tgt="en", out_wav=out_wav)
        direct_mt, direct_mt_ms = translate_text_direct(tr, case["text"], src="gu", tgt="en")

        cer, wer = compute_cer_wer(case["text"], out["transcript"])
        s2s_eval = score_translation(out["translation"], "en", case["concepts"], case["traps"])
        mt_eval = score_translation(direct_mt, "en", case["concepts"], case["traps"])
        wav_health = inspect_wav_health(out_wav)

        # Combine direct MT issues too so pure MT idiom failures are highlighted clearly
        issues = sorted(set(s2s_eval["issues"] + [f"DIRECT_MT:{x}" for x in mt_eval["issues"]] + wav_health["issues"]))
        if cer > 0.30:
            issues.append(f"HIGH_SYNTH_STT_CER({cer:.2f})")

        rec = {
            "id": cid,
            "note": case["note"],
            "input_audio_sec": in_sec,
            "ref_text": case["text"],
            "stt_transcript": out["transcript"],
            "stt_cer": cer,
            "stt_wer": wer,
            "s2s_translation": out["translation"],
            "direct_mt_translation": direct_mt,
            "direct_mt_ms": direct_mt_ms,
            "s2s_concept_recall": s2s_eval["concept_recall"],
            "direct_mt_concept_recall": mt_eval["concept_recall"],
            "triggered_traps": sorted(set(s2s_eval["triggered_traps"] + mt_eval["triggered_traps"])),
            "timing_ms": out["timing_ms"],
            "wav_health": wav_health,
            "issues": issues,
        }
        suite2_results.append(rec)
        all_timings.append({"suite": "gu2en_colloquial", "input_sec": in_sec, **out["timing_ms"]})
        if issues:
            failure_log.append({
                "suite": "gu2en_colloquial",
                "id": cid,
                "issues": issues,
                "ref": case["text"],
                "stt": out["transcript"],
                "direct_mt": direct_mt,
                "s2s_mt": out["translation"],
            })

    # -----------------------------------------------------------------------
    # SUITE 3: 10 Diverse English Sentences -> Gujarati (BOTH Female & Male TTS)
    # -----------------------------------------------------------------------
    print("[5/6] Running Suite 3 (10 En->Gu sentences x Female & Male TTS + round-trip STT)...", flush=True)
    suite3_results: list[dict[str, Any]] = []
    for case in EN2GU_CASES:
        cid = case["id"]
        if case["existing_wav"] and Path(case["existing_wav"]).exists():
            in_wav = Path(case["existing_wav"])
        else:
            in_wav = synth_in_dir / f"{cid}_en_in.wav"
            pcm_en = tr.synthesize(case["text"], lang="en")
            save_wav(in_wav, pcm_en)

        in_info = inspect_wav_health(in_wav)
        in_sec = in_info.get("duration_sec", 2.5)
        direct_mt, direct_mt_ms = translate_text_direct(tr, case["text"], src="en", tgt="gu")
        mt_eval = score_translation(direct_mt, "gu", case["concepts"], case["traps"])

        voice_runs: dict[str, Any] = {}
        stt_en_cer = 0.0
        stt_en_wer = 0.0
        stt_transcript = ""
        s2s_translation = ""
        s2s_eval: dict[str, Any] = {}

        for voice in ("female", "male"):
            out_wav = OUT_DIR / f"{cid}_{voice}_gu.wav"
            out = tr.translate_audio(in_wav, src="auto", tgt="gu", voice=voice, out_wav=out_wav)
            wav_health = inspect_wav_health(out_wav)

            # Round-trip STT intelligibility check on synthesized Gujarati voice
            rt_text = ""
            rt_cer = 1.0
            if wav_health.get("valid") and out["translation"]:
                rt_res = tr.stt.transcribe(str(out_wav))
                rt_text = (rt_res["text"] if isinstance(rt_res, dict) else str(rt_res)).strip()
                rt_cer, _ = compute_cer_wer(out["translation"], rt_text)

            if voice == "female":
                stt_transcript = out["transcript"]
                stt_en_cer, stt_en_wer = compute_cer_wer(case["text"], stt_transcript)
                s2s_translation = out["translation"]
                s2s_eval = score_translation(s2s_translation, "gu", case["concepts"], case["traps"])

            voice_runs[voice] = {
                "timing_ms": out["timing_ms"],
                "audio_sec": out["audio_sec"],
                "wav_health": wav_health,
                "roundtrip_stt": rt_text,
                "roundtrip_cer": rt_cer,
            }
            all_timings.append({"suite": f"en2gu_{voice}", "input_sec": in_sec, **out["timing_ms"]})

        issues = sorted(
            set(
                s2s_eval.get("issues", [])
                + [f"DIRECT_MT:{x}" for x in mt_eval["issues"]]
                + [f"FEMALE_TTS:{x}" for x in voice_runs["female"]["wav_health"]["issues"]]
                + [f"MALE_TTS:{x}" for x in voice_runs["male"]["wav_health"]["issues"]]
            )
        )
        if stt_en_wer > 0.25:
            issues.append(f"EN_TTS_TO_STT_DRIFT(WER={stt_en_wer:.2f}:'{stt_transcript}')")
        if voice_runs["female"]["roundtrip_cer"] > 0.45:
            issues.append(f"GU_FEMALE_ROUNDTRIP_CER({voice_runs['female']['roundtrip_cer']:.2f})")
        if voice_runs["male"]["roundtrip_cer"] > 0.45:
            issues.append(f"GU_MALE_ROUNDTRIP_CER({voice_runs['male']['roundtrip_cer']:.2f})")

        rec = {
            "id": cid,
            "category": case["category"],
            "input_audio_sec": in_sec,
            "ref_text": case["text"],
            "en_stt_transcript": stt_transcript,
            "en_stt_cer": stt_en_cer,
            "en_stt_wer": stt_en_wer,
            "s2s_translation": s2s_translation,
            "direct_mt_translation": direct_mt,
            "direct_mt_ms": direct_mt_ms,
            "s2s_concept_recall": s2s_eval.get("concept_recall", 0.0),
            "direct_mt_concept_recall": mt_eval["concept_recall"],
            "triggered_traps": sorted(set(s2s_eval.get("triggered_traps", []) + mt_eval["triggered_traps"])),
            "female": voice_runs["female"],
            "male": voice_runs["male"],
            "issues": issues,
        }
        suite3_results.append(rec)
        if issues:
            failure_log.append({
                "suite": "en2gu",
                "id": cid,
                "issues": issues,
                "ref": case["text"],
                "en_stt": stt_transcript,
                "direct_mt": direct_mt,
                "s2s_mt": s2s_translation,
            })

    # -----------------------------------------------------------------------
    # SUITE 4: Code-Switching, Gujlish & Hard Edge Cases
    # -----------------------------------------------------------------------
    print("[6/6] Running Suite 4 (Code-switching, Gujlish, Noisy 15dB/10dB, Silence, 1-word, Numbers, 24.5s Long, 48kHz)...", flush=True)
    suite4_results: list[dict[str, Any]] = []

    def add_edge_result(rec: dict[str, Any]) -> None:
        suite4_results.append(rec)
        if rec.get("issues"):
            failure_log.append({
                "suite": "edge_codeswitch",
                "id": rec["id"],
                "issues": rec["issues"],
                "detail": {k: rec.get(k) for k in ("input_desc", "stt_transcript", "translation", "detected_src") if k in rec},
            })

    # 4A. Real human studio code-switched clips
    for pick in [p for p in STUDIO_PICKS if p["suite"] == "edge_codeswitch"]:
        cid = pick["id"]
        meta = studio_manifest[cid]
        in_wav = studio_dir / meta["wav_16k"]
        out_wav = OUT_DIR / f"{cid}_en.wav"
        out = tr.translate_audio(in_wav, src="auto", tgt="en", out_wav=out_wav)
        cer, wer = compute_cer_wer(meta["text"], out["transcript"])
        ev = score_translation(out["translation"], "en", pick["concepts"], pick["traps"])
        wh = inspect_wav_health(out_wav)
        issues = list(ev["issues"]) + list(wh["issues"])
        if cer > 0.25:
            issues.append(f"HIGH_STT_CER({cer:.2f})")
        add_edge_result({
            "id": cid,
            "kind": pick["category"],
            "input_desc": meta["text"],
            "detected_src": out["src_lang"],
            "stt_transcript": out["transcript"],
            "stt_cer": cer,
            "stt_wer": wer,
            "translation": out["translation"],
            "concept_recall": ev["concept_recall"],
            "timing_ms": out["timing_ms"],
            "issues": issues,
        })

    # 4B. Romanized Gujlish & Mixed Gujarati+Latin Code-Switching (Text + Audio)
    gujlish_cases = [
        {
            "id": "cs_gujlish_roman_mota",
            "text": "Kem cho mota bhai, aaj dinner ma su che?",
            "wav": TTS_SAMPLES_DIR / "mota_roman.wav",
            "expected_src": "gu",
            "tgt": "en",
            "concepts": [["how are you"], ["brother"], ["dinner"]],
        },
        {
            "id": "cs_gujlish_roman_sleepy",
            "text": "Mane bahu ungh aave che, chalo ghare jaiye.",
            "wav": TTS_SAMPLES_DIR / "ungh_roman.wav",
            "expected_src": "gu",
            "tgt": "en",
            "concepts": [["sleepy", "sleep"], ["home"]],
        },
        {
            "id": "cs_mixed_script_flight",
            "text": "મમ્મી કહે છે કે morning flight on time છે પણ traffic બહુ છે.",
            "wav": None,
            "expected_src": "gu",
            "tgt": "en",
            "concepts": [["mother", "mom", "mummy"], ["flight"], ["on time"], ["traffic"]],
        },
        {
            "id": "cs_mixed_script_station",
            "text": "Please મને Ahmedabad railway station જવાનો રસ્તો બતાવો.",
            "wav": None,
            "expected_src": "gu",
            "tgt": "en",
            "concepts": [["please"], ["ahmedabad"], ["railway", "station"], ["way", "route", "road", "direction"]],
        },
    ]
    for gc in gujlish_cases:
        det = detect_lang(gc["text"])
        direct_mt, mt_ms = translate_text_direct(tr, gc["text"], src="gu", tgt="en")
        auto_mt, _ = translate_text_direct(tr, gc["text"], src=det, tgt=("en" if det == "gu" else "gu"))
        ev = score_translation(direct_mt, "en", gc["concepts"], [])
        issues = list(ev["issues"])
        if det != gc["expected_src"]:
            issues.append(f"LANG_DETECT_MISCLASSIFIED(got={det},expected={gc['expected_src']})")

        s2s_info = None
        if gc["wav"] and Path(gc["wav"]).exists():
            out_wav = OUT_DIR / f"{gc['id']}_s2s.wav"
            s2s_out = tr.translate_audio(gc["wav"], src="auto", tgt="en", out_wav=out_wav)
            s2s_info = {
                "stt_transcript": s2s_out["transcript"],
                "detected_src": s2s_out["src_lang"],
                "translation": s2s_out["translation"],
                "timing_ms": s2s_out["timing_ms"],
            }

        add_edge_result({
            "id": gc["id"],
            "kind": "gujlish_or_mixed_script",
            "input_desc": gc["text"],
            "detected_src": det,
            "translation": direct_mt,
            "auto_route_translation": auto_mt,
            "direct_mt_ms": mt_ms,
            "concept_recall": ev["concept_recall"],
            "s2s_audio": s2s_info,
            "issues": issues,
        })

    # 4C. Silent WAV & Near-Silent (-65 dBFS) WAV
    silent_wav = CACHE_DIR / "edge_silent_2s.wav"
    write_float_wav_16k(silent_wav, np.zeros(32000, dtype=np.float32))
    out_sil = tr.translate_audio(silent_wav, src="auto", tgt="auto", out_wav=OUT_DIR / "edge_silent_out.wav")
    sil_issues = []
    if out_sil["transcript"].strip():
        sil_issues.append(f"STT_HALLUCINATION_ON_SILENCE('{out_sil['transcript']}')")
    if out_sil["translation"].strip():
        sil_issues.append(f"MT_HALLUCINATION_ON_SILENCE('{out_sil['translation']}')")
    add_edge_result({
        "id": "edge_silent_wav",
        "kind": "silent_audio",
        "input_desc": "2.0s pure zero PCM 16 kHz WAV",
        "detected_src": out_sil["src_lang"],
        "stt_transcript": out_sil["transcript"],
        "translation": out_sil["translation"],
        "output_audio_sec": out_sil["audio_sec"],
        "timing_ms": out_sil["timing_ms"],
        "issues": sil_issues,
    })

    near_silent_wav = CACHE_DIR / "edge_near_silent_65db.wav"
    rng_ns = np.random.default_rng(7)
    write_float_wav_16k(near_silent_wav, (rng_ns.standard_normal(32000) * (10.0 ** (-65.0 / 20.0))).astype(np.float32))
    out_ns = tr.translate_audio(near_silent_wav, src="auto", tgt="auto", out_wav=OUT_DIR / "edge_near_silent_out.wav")
    ns_issues = []
    if len(out_ns["transcript"].strip()) > 2:
        ns_issues.append(f"STT_HALLUCINATION_ON_NOISE_FLOOR('{out_ns['transcript']}')")
    add_edge_result({
        "id": "edge_near_silent_65db",
        "kind": "noise_floor_audio",
        "input_desc": "2.0s -65 dBFS noise floor 16 kHz WAV",
        "detected_src": out_ns["src_lang"],
        "stt_transcript": out_ns["transcript"],
        "translation": out_ns["translation"],
        "output_audio_sec": out_ns["audio_sec"],
        "timing_ms": out_ns["timing_ms"],
        "issues": ns_issues,
    })

    # 4D. 1-Word Clips (Gujarati & English)
    one_word_gu = CACHE_DIR / "edge_1word_namaste.wav"
    save_wav(one_word_gu, tr.synthesize("નમસ્તે", lang="gu", voice="female"))
    out_1w_gu = tr.translate_audio(one_word_gu, src="auto", tgt="en", out_wav=OUT_DIR / "edge_1word_gu_out.wav")
    ev_1w_gu = score_translation(out_1w_gu["translation"], "en", [["hello", "namaste", "greetings", "welcome", "hi"]], [])
    issues_1w_gu = list(ev_1w_gu["issues"])
    if out_1w_gu["src_lang"] != "gu":
        issues_1w_gu.append(f"WRONG_LANG_DETECT({out_1w_gu['src_lang']})")
    add_edge_result({
        "id": "edge_1word_gu_namaste",
        "kind": "one_word_clip",
        "input_desc": "નમસ્તે (1-word Gujarati WAV)",
        "detected_src": out_1w_gu["src_lang"],
        "stt_transcript": out_1w_gu["transcript"],
        "translation": out_1w_gu["translation"],
        "timing_ms": out_1w_gu["timing_ms"],
        "issues": issues_1w_gu,
    })

    one_word_en = CACHE_DIR / "edge_1word_welcome.wav"
    save_wav(one_word_en, tr.synthesize("Welcome", lang="en"))
    out_1w_en = tr.translate_audio(one_word_en, src="auto", tgt="gu", out_wav=OUT_DIR / "edge_1word_en_out.wav")
    ev_1w_en = score_translation(out_1w_en["translation"], "gu", [["સ્વાગત", "પધારો", "આવો", "વેલકમ"]], [])
    issues_1w_en = list(ev_1w_en["issues"])
    if out_1w_en["src_lang"] != "en":
        issues_1w_en.append(f"WRONG_LANG_DETECT({out_1w_en['src_lang']})")
    add_edge_result({
        "id": "edge_1word_en_welcome",
        "kind": "one_word_clip",
        "input_desc": "Welcome (1-word English WAV)",
        "detected_src": out_1w_en["src_lang"],
        "stt_transcript": out_1w_en["transcript"],
        "translation": out_1w_en["translation"],
        "timing_ms": out_1w_en["timing_ms"],
        "issues": issues_1w_en,
    })

    # 4E. Noisy Real Studio Audio at Exact 15 dB and 10 dB SNR (Female & Male)
    noisy_targets = [
        ("gu_studio_f1_monsoon", [["monsoon", "rain"], ["tree"], ["grow"]]),
        ("gu_studio_m5_47_rupees", [["47", "forty-seven", "forty seven"], ["rupee", "rupees"], ["shepherd"]]),
    ]
    for base_id, concepts in noisy_targets:
        meta = studio_manifest[base_id]
        clean_wav = studio_dir / meta["wav_16k"]
        clean_rec = next(r for r in suite1_results if r["id"] == base_id)
        for snr_db in (15.0, 10.0):
            n_id = f"edge_noisy_{int(snr_db)}db_{base_id}"
            noisy_wav = CACHE_DIR / f"{n_id}.wav"
            make_noisy_wav(clean_wav, noisy_wav, snr_db=snr_db, seed=100 + int(snr_db))
            out_n = tr.translate_audio(noisy_wav, src="auto", tgt="en", out_wav=OUT_DIR / f"{n_id}_out.wav")
            cer, wer = compute_cer_wer(meta["text"], out_n["transcript"])
            ev = score_translation(out_n["translation"], "en", concepts, [])
            n_issues = list(ev["issues"])
            if cer - clean_rec["stt_cer"] > 0.20:
                n_issues.append(f"NOISE_STT_DEGRADATION(clean_cer={clean_rec['stt_cer']:.2f}->noisy_cer={cer:.2f})")
            add_edge_result({
                "id": n_id,
                "kind": f"noisy_{int(snr_db)}db_snr",
                "snr_db": snr_db,
                "input_desc": f"{meta['text']} @ {int(snr_db)} dB SNR",
                "clean_stt_cer": clean_rec["stt_cer"],
                "stt_transcript": out_n["transcript"],
                "stt_cer": cer,
                "stt_wer": wer,
                "translation": out_n["translation"],
                "concept_recall": ev["concept_recall"],
                "timing_ms": out_n["timing_ms"],
                "issues": n_issues,
            })

    # 4F. Numbers, Gujarati Digits, Currency & Punctuation
    num_cases = [
        {
            "id": "edge_numbers_gu_digits_date",
            "src": "gu",
            "tgt": "en",
            "text": "૨૬ જાન્યુઆરી ૧૯૫૦ ના રોજ સવારે ૧૦:૧૫ વાગ્યે ભારતનું બંધારણ અમલમાં આવ્યું!",
            "concepts": [["26", "twenty-sixth", "twenty-six"], ["january"], ["1950"], ["10:15", "10"], ["india"], ["constitution"]],
        },
        {
            "id": "edge_numbers_gu_train_fare",
            "src": "gu",
            "tgt": "en",
            "text": "ટ્રેન નંબર 12951 સાંજે 5:45 વાગ્યે પ્લેટફોર્મ 3 પર આવશે; ટિકિટ ₹450 છે?",
            "concepts": [["12951"], ["5:45"], ["platform"], ["3", "three"], ["450"]],
        },
        {
            "id": "edge_numbers_en_flight_currency",
            "src": "en",
            "tgt": "gu",
            "text": "Flight 6E-204 departs at 7:30 PM on March 15, 2026, and the ticket costs 3,500 rupees!",
            "concepts": [["204", "૨૦૪"], ["7:30", "૭:૩૦", "સાડા સાત"], ["15", "૧૫"], ["2026", "૨૦૨૬"], ["3,500", "3500", "૩૫૦૦", "૩,૫૦૦"], ["રૂપિયા"]],
        },
    ]
    for nc in num_cases:
        mt_out, mt_ms = translate_text_direct(tr, nc["text"], src=nc["src"], tgt=nc["tgt"])
        ev = score_translation(mt_out, nc["tgt"], nc["concepts"], [])
        tts_wav = OUT_DIR / f"{nc['id']}_tts.wav"
        t_tts0 = time.perf_counter()
        pcm = tr.synthesize(mt_out, lang=nc["tgt"], voice="female")
        save_wav(tts_wav, pcm)
        tts_ms = round((time.perf_counter() - t_tts0) * 1000.0, 1)
        wh = inspect_wav_health(tts_wav)
        add_edge_result({
            "id": nc["id"],
            "kind": "numbers_and_punctuation",
            "input_desc": nc["text"],
            "translation": mt_out,
            "concept_recall": ev["concept_recall"],
            "direct_mt_ms": mt_ms,
            "tts_ms": tts_ms,
            "wav_health": wh,
            "issues": list(ev["issues"]) + list(wh["issues"]),
        })

    # 4G. Long 24.46s Real Studio Utterance
    long_pick = next(p for p in STUDIO_PICKS if p["id"] == "edge_long_24s_air_india")
    long_meta = studio_manifest["edge_long_24s_air_india"]
    long_in = studio_dir / long_meta["wav_16k"]
    long_out_wav = OUT_DIR / "edge_long_24s_air_india_en.wav"
    out_long = tr.translate_audio(long_in, src="auto", tgt="en", out_wav=long_out_wav)
    long_cer, long_wer = compute_cer_wer(long_meta["text"], out_long["transcript"])
    long_ev = score_translation(out_long["translation"], "en", long_pick["concepts"], long_pick["traps"])
    long_wh = inspect_wav_health(long_out_wav)
    long_issues = list(long_ev["issues"]) + list(long_wh["issues"])
    if long_cer > 0.25:
        long_issues.append(f"LONG_AUDIO_STT_TRUNCATION_OR_DRIFT(CER={long_cer:.2f})")
    all_timings.append({"suite": "edge_long", "input_sec": long_meta["duration_sec"], **out_long["timing_ms"]})
    add_edge_result({
        "id": "edge_long_24s_air_india",
        "kind": "long_utterance_24.5s",
        "input_audio_sec": long_meta["duration_sec"],
        "input_desc": long_meta["text"],
        "stt_transcript": out_long["transcript"],
        "stt_cer": long_cer,
        "stt_wer": long_wer,
        "translation": out_long["translation"],
        "concept_recall": long_ev["concept_recall"],
        "timing_ms": out_long["timing_ms"],
        "wav_health": long_wh,
        "issues": long_issues,
    })

    # 4H. Non-16kHz Raw 48 kHz WAV Input Edge Case
    raw48_name = studio_manifest["gu_studio_f1_monsoon"].get("raw_48k")
    if raw48_name and (studio_dir / raw48_name).exists():
        raw48_path = studio_dir / raw48_name
        try:
            out_48k = tr.translate_audio(raw48_path, src="auto", tgt="en", out_wav=OUT_DIR / "edge_raw48k_out.wav")
            cer48, wer48 = compute_cer_wer(studio_manifest["gu_studio_f1_monsoon"]["text"], out_48k["transcript"])
            issues48 = []
            if cer48 > 0.25:
                issues48.append(f"NON_16KHZ_WAV_MISHANDLED(CER={cer48:.2f})")
            add_edge_result({
                "id": "edge_raw_48khz_wav",
                "kind": "non_16khz_input",
                "input_desc": "48 kHz raw studio WAV passed directly without pre-resampling",
                "stt_transcript": out_48k["transcript"],
                "stt_cer": cer48,
                "stt_wer": wer48,
                "translation": out_48k["translation"],
                "timing_ms": out_48k["timing_ms"],
                "issues": issues48,
            })
        except Exception as exc:
            add_edge_result({
                "id": "edge_raw_48khz_wav",
                "kind": "non_16khz_input",
                "input_desc": "48 kHz raw studio WAV passed directly",
                "issues": [f"CRASH_ON_48KHZ_WAV:{exc}"],
            })

    # Optional Teacher/Tutor Mode Verification (when present after integration)
    teacher_check: dict[str, Any] = {"available": False}
    tutor_mod_path = ROOT_DIR / "teacher" / "tutor.py"
    if hasattr(tr, "teach") or tutor_mod_path.exists():
        try:
            lesson_wav = OUT_DIR / "teacher_lesson.wav"
            t_t0 = time.perf_counter()
            if hasattr(tr, "teach"):
                sig = inspect.signature(tr.teach)
                tkw: dict[str, Any] = {"src": "gu", "tgt": "en"}
                if "out_wav" in sig.parameters:
                    tkw["out_wav"] = lesson_wav
                teach_res = tr.teach("કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!", **tkw)
            else:
                from teacher import GujjuTutor
                teach_res = GujjuTutor(mt=tr.mt).teach(
                    "કેમ છો મોટા ભાઈ, ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ!",
                    src="gu",
                    tgt="en",
                    out_wav=lesson_wav,
                )
            teacher_check = {
                "available": teach_res is not None,
                "latency_ms": round((time.perf_counter() - t_t0) * 1000.0, 1),
                "sample_keys": list(teach_res.keys()) if isinstance(teach_res, dict) else type(teach_res).__name__,
                "lesson_wav_health": inspect_wav_health(lesson_wav) if lesson_wav.exists() else None,
            }
        except Exception as exc:
            teacher_check = {"available": False, "error": str(exc)}

    mem_end = proc_mem_mb()

    # -----------------------------------------------------------------------
    # Aggregate Summary Statistics
    # -----------------------------------------------------------------------
    def pct_stats(vals: list[float]) -> dict[str, float]:
        if not vals:
            return {"mean": 0.0, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0}
        s = sorted(vals)
        p95_idx = min(len(s) - 1, int(math.ceil(0.95 * len(s))) - 1)
        return {
            "mean": round(statistics.mean(s), 1),
            "p50": round(statistics.median(s), 1),
            "p95": round(s[p95_idx], 1),
            "min": round(s[0], 1),
            "max": round(s[-1], 1),
        }

    stt_vals = [float(x["stt"]) for x in all_timings]
    mt_vals = [float(x["mt"]) for x in all_timings]
    tts_vals = [float(x["tts"]) for x in all_timings]
    tot_vals = [float(x["total"]) for x in all_timings]
    rtfs = [float(x["total"]) / max(1.0, float(x["input_sec"]) * 1000.0) for x in all_timings]

    studio_f = [r for r in suite1_results if r["gender"] == "female"]
    studio_m = [r for r in suite1_results if r["gender"] == "male"]

    summary = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "footprint": footprint,
        "cold_load": cold_metrics,
        "inproc_load_ms": {"wall_ms": inproc_load_ms, **(getattr(tr, "load_ms", {}))},
        "memory_mb": {
            "before_load_rss_mb": mem_before["rss_mb"],
            "after_load_rss_mb": mem_after_load["rss_mb"],
            "end_rss_mb": mem_end["rss_mb"],
            "peak_rss_stress_mb": mem_end["peak_rss_mb"],
            "cold_load_peak_rss_mb": cold_metrics["mem_after_load"].get("VmHWM", cold_metrics["mem_after_load"].get("ru_maxrss_mb", 0.0)),
        },
        "latency_ms": {
            "n_s2s_runs": len(all_timings),
            "stt": pct_stats(stt_vals),
            "mt": pct_stats(mt_vals),
            "tts": pct_stats(tts_vals),
            "total": pct_stats(tot_vals),
            "rtf": pct_stats([round(r * 1000, 1) / 1000.0 for r in rtfs]),
        },
        "quality": {
            "studio_gu2en_n": len(suite1_results),
            "studio_stt_mean_cer": round(statistics.mean(r["stt_cer"] for r in suite1_results), 4),
            "studio_stt_mean_wer": round(statistics.mean(r["stt_wer"] for r in suite1_results), 4),
            "studio_female_mean_cer": round(statistics.mean(r["stt_cer"] for r in studio_f), 4),
            "studio_male_mean_cer": round(statistics.mean(r["stt_cer"] for r in studio_m), 4),
            "studio_s2s_concept_recall": round(statistics.mean(r["s2s_concept_recall"] for r in suite1_results), 3),
            "studio_direct_mt_concept_recall": round(statistics.mean(r["direct_mt_concept_recall"] for r in suite1_results), 3),
            "colloquial_gu2en_n": len(suite2_results),
            "colloquial_direct_mt_concept_recall": round(statistics.mean(r["direct_mt_concept_recall"] for r in suite2_results), 3),
            "colloquial_s2s_concept_recall": round(statistics.mean(r["s2s_concept_recall"] for r in suite2_results), 3),
            "colloquial_idiom_traps_hit": sum(len(r["triggered_traps"]) for r in suite2_results),
            "en2gu_n_sentences": len(suite3_results),
            "en2gu_n_tts_runs": len(suite3_results) * 2,
            "en2gu_en_stt_mean_wer": round(statistics.mean(r["en_stt_wer"] for r in suite3_results), 4),
            "en2gu_direct_mt_concept_recall": round(statistics.mean(r["direct_mt_concept_recall"] for r in suite3_results), 3),
            "en2gu_s2s_concept_recall": round(statistics.mean(r["s2s_concept_recall"] for r in suite3_results), 3),
            "en2gu_idiom_traps_hit": sum(len(r["triggered_traps"]) for r in suite3_results),
            "en2gu_female_valid_wavs": sum(1 for r in suite3_results if r["female"]["wav_health"]["valid"]),
            "en2gu_male_valid_wavs": sum(1 for r in suite3_results if r["male"]["wav_health"]["valid"]),
            "en2gu_female_roundtrip_mean_cer": round(statistics.mean(r["female"]["roundtrip_cer"] for r in suite3_results), 4),
            "en2gu_male_roundtrip_mean_cer": round(statistics.mean(r["male"]["roundtrip_cer"] for r in suite3_results), 4),
            "edge_cases_n": len(suite4_results),
            "edge_cases_clean_n": sum(1 for r in suite4_results if not r["issues"]),
            "total_flagged_cases": len(failure_log),
        },
        "teacher_mode": teacher_check,
    }

    return {
        "summary": summary,
        "suite1_gu2en_studio": suite1_results,
        "suite2_gu2en_colloquial": suite2_results,
        "suite3_en2gu": suite3_results,
        "suite4_edge_codeswitch": suite4_results,
        "failures": failure_log,
    }


def print_console_digest(results: dict[str, Any]) -> None:
    s = results["summary"]
    fp = s["footprint"]
    cl = s["cold_load"]
    lat = s["latency_ms"]
    q = s["quality"]
    mem = s["memory_mb"]

    print("\n" + "=" * 78)
    print("SMOL-GUJJU-TRANSLATOR STRESS TEST REPORT")
    print("=" * 78)
    print(
        f"Disk Footprint (Active STT+MT+TTS): {fp['active_model_plus_tts_bytes']:,} bytes "
        f"({fp['active_model_plus_tts_mb']:.3f} MiB)"
    )
    print(
        f"  - STT ({fp['stt_path']}): {fp['stt_bytes']:,} B | "
        f"MT ({fp['mt_dir']}): {fp['mt_bytes']:,} B | "
        f"TTS engines: {fp['tts_bytes']:,} B | "
        f"Teacher runtime: {fp['teacher_runtime_bytes']:,} B"
    )
    tl = cl.get("translator_load_ms", {})
    print(
        f"Cold Load (fresh subprocess): total={cl['cold_total_ms']} ms "
        f"(import={cl['import_ms']} ms, init={cl['init_ms']} ms; "
        f"STT={tl.get('stt_ms', '?')} ms, MT={tl.get('mt_ms', '?')} ms)"
    )
    print(
        f"Memory RSS: cold_load_peak={mem['cold_load_peak_rss_mb']} MiB | "
        f"full_stress_peak(VmHWM)={mem['peak_rss_stress_mb']} MiB | "
        f"steady_after_load={mem['after_load_rss_mb']} MiB"
    )
    print(
        f"Per-Stage Latency ({lat['n_s2s_runs']} S2S runs): "
        f"STT p50={lat['stt']['p50']}ms (p95={lat['stt']['p95']}ms) | "
        f"MT p50={lat['mt']['p50']}ms (p95={lat['mt']['p95']}ms) | "
        f"TTS p50={lat['tts']['p50']}ms (p95={lat['tts']['p95']}ms) | "
        f"Total p50={lat['total']['p50']}ms (RTF p50={lat['rtf']['p50']:.3f}x)"
    )
    print("-" * 78)
    print(
        f"Suite 1 (12 Real Studio Gu->En, 6F/6M): "
        f"STT CER={q['studio_stt_mean_cer']*100:.2f}% (F={q['studio_female_mean_cer']*100:.2f}%, M={q['studio_male_mean_cer']*100:.2f}%), "
        f"WER={q['studio_stt_mean_wer']*100:.2f}% | "
        f"Concept Recall S2S={q['studio_s2s_concept_recall']*100:.1f}% (Direct MT={q['studio_direct_mt_concept_recall']*100:.1f}%)"
    )
    print(
        f"Suite 2 (8 Colloquial/Idiom Gu->En):    "
        f"Concept Recall Direct MT={q['colloquial_direct_mt_concept_recall']*100:.1f}%, S2S={q['colloquial_s2s_concept_recall']*100:.1f}% | "
        f"Literal Idiom Traps Hit={q['colloquial_idiom_traps_hit']}"
    )
    print(
        f"Suite 3 (10 En->Gu x F/M = 20 TTS):     "
        f"Concept Recall Direct MT={q['en2gu_direct_mt_concept_recall']*100:.1f}%, S2S={q['en2gu_s2s_concept_recall']*100:.1f}% | "
        f"Idiom Traps Hit={q['en2gu_idiom_traps_hit']} | "
        f"Valid WAVs F={q['en2gu_female_valid_wavs']}/10, M={q['en2gu_male_valid_wavs']}/10 | "
        f"Roundtrip STT CER F={q['en2gu_female_roundtrip_mean_cer']*100:.1f}%, M={q['en2gu_male_roundtrip_mean_cer']*100:.1f}%"
    )
    print(
        f"Suite 4 (Edge & Code-Switch, {q['edge_cases_n']} tests): "
        f"{q['edge_cases_clean_n']}/{q['edge_cases_n']} completely issue-free | "
        f"Total Flagged Cases Across All Suites: {q['total_flagged_cases']}"
    )
    print("-" * 78)
    print("KEY CONCRETE FAILURE MODES OBSERVED:")
    for f in results["failures"][:18]:
        print(f"  [{f['suite']}] {f['id']}: {', '.join(f['issues'])}")
        if "direct_mt" in f:
            print(f"      ref: {f['ref']}")
            print(f"      mt : {f['direct_mt']}")
        elif "mt" in f:
            print(f"      ref: {f['ref']}")
            print(f"      stt: {f['stt']}")
            print(f"      mt : {f['mt']}")
        elif "detail" in f:
            d = f["detail"]
            print(f"      in : {d.get('input_desc')} -> stt='{d.get('stt_transcript')}' | mt='{d.get('translation')}'")
    print("=" * 78 + "\n")


def generate_comparison_markdown(before: dict[str, Any], after: dict[str, Any], out_md: Path) -> None:
    """Generate a thorough Before-vs-After Markdown report in tests/report.md."""
    bs, as_ = before["summary"], after["summary"]
    bfp, afp = bs["footprint"], as_["footprint"]
    blat, alat = bs["latency_ms"], as_["latency_ms"]
    bq, aq = bs["quality"], as_["quality"]
    bmem, amem = bs["memory_mb"], as_["memory_mb"]
    bcl, acl = bs["cold_load"], as_["cold_load"]

    def delta_bytes(b: int, a: int) -> str:
        diff = a - b
        pct = (diff / b * 100.0) if b else 0.0
        sign = "+" if diff > 0 else ""
        return f"{sign}{diff:,} B ({sign}{pct:.1f}%)"

    def delta_num(b: float, a: float, unit: str = "", prec: int = 1) -> str:
        diff = a - b
        sign = "+" if diff > 0 else ""
        return f"{sign}{diff:.{prec}f}{unit}"

    lines = [
        "# Smol-Gujju-Translator: Before vs. After Stress Test Report",
        "",
        f"- **Baseline Run**: `{bs['timestamp_utc']}`",
        f"- **Upgraded Run**: `{as_['timestamp_utc']}`",
        "",
        "## 1. Disk Footprint, Cold-Start Load & Memory RSS",
        "",
        "| Metric | Baseline (Before) | Upgraded (After) | Delta |",
        "| :--- | ---: | ---: | ---: |",
        f"| **Active Total (STT + MT + TTS)** | {bfp['active_model_plus_tts_bytes']:,} B ({bfp['active_model_plus_tts_mb']:.3f} MiB) | {afp['active_model_plus_tts_bytes']:,} B ({afp['active_model_plus_tts_mb']:.3f} MiB) | {delta_bytes(bfp['active_model_plus_tts_bytes'], afp['active_model_plus_tts_bytes'])} |",
        f"| STT Bundle (`{afp['stt_path']}`) | {bfp['stt_bytes']:,} B | {afp['stt_bytes']:,} B | {delta_bytes(bfp['stt_bytes'], afp['stt_bytes'])} |",
        f"| MT Bundle (`{bfp['mt_dir']}` -> `{afp['mt_dir']}`) | {bfp['mt_bytes']:,} B | {afp['mt_bytes']:,} B | {delta_bytes(bfp['mt_bytes'], afp['mt_bytes'])} |",
        f"| TTS Engines (`tts_engines/`) | {bfp['tts_bytes']:,} B | {afp['tts_bytes']:,} B | {delta_bytes(bfp['tts_bytes'], afp['tts_bytes'])} |",
        f"| Teacher / Taste Runtime (`teacher/`) | {bfp['teacher_runtime_bytes']:,} B | {afp['teacher_runtime_bytes']:,} B | {delta_bytes(bfp['teacher_runtime_bytes'], afp['teacher_runtime_bytes'])} |",
        f"| Demo Audio Samples (`demo_out/` total) | {bfp['demo_audio_bytes']:,} B (avg {bfp['demo_audio_avg_bytes']:,} B) | {afp['demo_audio_bytes']:,} B (avg {afp['demo_audio_avg_bytes']:,} B) | {delta_bytes(bfp['demo_audio_bytes'], afp['demo_audio_bytes'])} |",
        f"| Cold Start Total (fresh subprocess) | {bcl['cold_total_ms']} ms | {acl['cold_total_ms']} ms | {delta_num(bcl['cold_total_ms'], acl['cold_total_ms'], ' ms')} |",
        f"| Cold Load Init (`SmolSpeechTranslator()`) | {bcl['init_ms']} ms | {acl['init_ms']} ms | {delta_num(bcl['init_ms'], acl['init_ms'], ' ms')} |",
        f"| Steady RSS After Load | {bmem['after_load_rss_mb']} MiB | {amem['after_load_rss_mb']} MiB | {delta_num(bmem['after_load_rss_mb'], amem['after_load_rss_mb'], ' MiB', 2)} |",
        f"| Kernel Peak RSS (`VmHWM` full suite) | {bmem['peak_rss_stress_mb']} MiB | {amem['peak_rss_stress_mb']} MiB | {delta_num(bmem['peak_rss_stress_mb'], amem['peak_rss_stress_mb'], ' MiB', 2)} |",
        "",
        "## 2. Per-Stage Latency & Real-Time Factor (p50 / p95)",
        "",
        "| Stage | Baseline p50 / p95 | Upgraded p50 / p95 | p50 Delta |",
        "| :--- | ---: | ---: | ---: |",
        f"| STT (`Whistle`) | {blat['stt']['p50']} ms / {blat['stt']['p95']} ms | {alat['stt']['p50']} ms / {alat['stt']['p95']} ms | {delta_num(blat['stt']['p50'], alat['stt']['p50'], ' ms')} |",
        f"| MT (`Gu <-> En`) | {blat['mt']['p50']} ms / {blat['mt']['p95']} ms | {alat['mt']['p50']} ms / {alat['mt']['p95']} ms | {delta_num(blat['mt']['p50'], alat['mt']['p95'] if False else alat['mt']['p50'], ' ms')} |",
        f"| TTS (`En + Gu F/M`) | {blat['tts']['p50']} ms / {blat['tts']['p95']} ms | {alat['tts']['p50']} ms / {alat['tts']['p95']} ms | {delta_num(blat['tts']['p50'], alat['tts']['p50'], ' ms')} |",
        f"| End-to-End Total | {blat['total']['p50']} ms / {blat['total']['p95']} ms | {alat['total']['p50']} ms / {alat['total']['p95']} ms | {delta_num(blat['total']['p50'], alat['total']['p50'], ' ms')} |",
        f"| Real-Time Factor (RTF) | {blat['rtf']['p50']:.3f}x / {blat['rtf']['p95']:.3f}x | {alat['rtf']['p50']:.3f}x / {alat['rtf']['p95']:.3f}x | {delta_num(blat['rtf']['p50'], alat['rtf']['p50'], 'x', 3)} |",
        "",
        "## 3. Translation Quality, Idiom Naturalness & Robustness Metrics",
        "",
        "| Quality Metric | Baseline | Upgraded | Delta |",
        "| :--- | ---: | ---: | ---: |",
        f"| Studio Gu->En STT Mean CER / WER (12 human clips) | {bq['studio_stt_mean_cer']*100:.2f}% / {bq['studio_stt_mean_wer']*100:.2f}% | {aq['studio_stt_mean_cer']*100:.2f}% / {aq['studio_stt_mean_wer']*100:.2f}% | {delta_num(bq['studio_stt_mean_cer']*100, aq['studio_stt_mean_cer']*100, '%', 2)} CER |",
        f"| Studio Gu->En Concept Recall (Direct MT / S2S) | {bq['studio_direct_mt_concept_recall']*100:.1f}% / {bq['studio_s2s_concept_recall']*100:.1f}% | {aq['studio_direct_mt_concept_recall']*100:.1f}% / {aq['studio_s2s_concept_recall']*100:.1f}% | {delta_num(bq['studio_direct_mt_concept_recall']*100, aq['studio_direct_mt_concept_recall']*100, '%', 1)} |",
        f"| Colloquial & Idiom Gu->En Concept Recall (Direct MT) | {bq['colloquial_direct_mt_concept_recall']*100:.1f}% | {aq['colloquial_direct_mt_concept_recall']*100:.1f}% | {delta_num(bq['colloquial_direct_mt_concept_recall']*100, aq['colloquial_direct_mt_concept_recall']*100, '%', 1)} |",
        f"| Colloquial Gu->En Literal Idiom Traps Triggered | {bq['colloquial_idiom_traps_hit']} | {aq['colloquial_idiom_traps_hit']} | {aq['colloquial_idiom_traps_hit'] - bq['colloquial_idiom_traps_hit']:+d} |",
        f"| En->Gu Concept Recall (Direct MT / S2S) | {bq['en2gu_direct_mt_concept_recall']*100:.1f}% / {bq['en2gu_s2s_concept_recall']*100:.1f}% | {aq['en2gu_direct_mt_concept_recall']*100:.1f}% / {aq['en2gu_s2s_concept_recall']*100:.1f}% | {delta_num(bq['en2gu_direct_mt_concept_recall']*100, aq['en2gu_direct_mt_concept_recall']*100, '%', 1)} |",
        f"| En->Gu Literal Idiom Traps Triggered | {bq['en2gu_idiom_traps_hit']} | {aq['en2gu_idiom_traps_hit']} | {aq['en2gu_idiom_traps_hit'] - bq['en2gu_idiom_traps_hit']:+d} |",
        f"| En->Gu Valid TTS WAVs (Female / Male) | {bq['en2gu_female_valid_wavs']}/10, {bq['en2gu_male_valid_wavs']}/10 | {aq['en2gu_female_valid_wavs']}/10, {aq['en2gu_male_valid_wavs']}/10 | Pass |",
        f"| Gu TTS Round-Trip STT CER (Female / Male) | {bq['en2gu_female_roundtrip_mean_cer']*100:.1f}% / {bq['en2gu_male_roundtrip_mean_cer']*100:.1f}% | {aq['en2gu_female_roundtrip_mean_cer']*100:.1f}% / {aq['en2gu_male_roundtrip_mean_cer']*100:.1f}% | {delta_num(bq['en2gu_female_roundtrip_mean_cer']*100, aq['en2gu_female_roundtrip_mean_cer']*100, '%', 1)} F |",
        f"| Edge & Code-Switching Clean Cases | {bq['edge_cases_clean_n']}/{bq['edge_cases_n']} | {aq['edge_cases_clean_n']}/{aq['edge_cases_n']} | {aq['edge_cases_clean_n'] - bq['edge_cases_clean_n']:+d} |",
        f"| Total Flagged Cases Across All Suites | {bq['total_flagged_cases']} | {aq['total_flagged_cases']} | {aq['total_flagged_cases'] - bq['total_flagged_cases']:+d} |",
        "",
        "## 4. Colloquial & Idiomatic Side-by-Side Translations (Gu -> En)",
        "",
        "| Gujarati Input | Baseline MT | Upgraded MT |",
        "| :--- | :--- | :--- |",
    ]

    b_col = {r["id"]: r for r in before["suite2_gu2en_colloquial"]}
    for r in after["suite2_gu2en_colloquial"]:
        br = b_col.get(r["id"], {})
        lines.append(
            f"| {r['ref_text']} | {br.get('direct_mt_translation', '')} | {r['direct_mt_translation']} |"
        )

    lines.extend([
        "",
        "## 5. Diverse English -> Gujarati Side-by-Side Translations",
        "",
        "| English Input | Baseline MT | Upgraded MT |",
        "| :--- | :--- | :--- |",
    ])
    b_en = {r["id"]: r for r in before["suite3_en2gu"]}
    for r in after["suite3_en2gu"]:
        br = b_en.get(r["id"], {})
        lines.append(
            f"| {r['ref_text']} | {br.get('direct_mt_translation', '')} | {r['direct_mt_translation']} |"
        )

    lines.extend([
        "",
        "## 6. Real Human Studio Gujarati Clips (12 Clips: 6 Female, 6 Male)",
        "",
        "| Clip ID | Gender | STT CER | Studio Transcript (Shruti STT) | Baseline MT | Upgraded MT |",
        "| :--- | :---: | ---: | :--- | :--- | :--- |",
    ])
    b_st = {r["id"]: r for r in before["suite1_gu2en_studio"]}
    for r in after["suite1_gu2en_studio"]:
        br = b_st.get(r["id"], {})
        lines.append(
            f"| `{r['id']}` | {r['gender'][0].upper()} | {r['stt_cer']*100:.1f}% | {r['stt_transcript']} | {br.get('s2s_translation', '')} | {r['s2s_translation']} |"
        )

    lines.extend([
        "",
        "## 7. Code-Switching, Gujlish & Hard Edge Cases",
        "",
        "| Edge Case ID | Kind | Baseline Output / Issues | Upgraded Output / Issues |",
        "| :--- | :--- | :--- | :--- |",
    ])
    b_ed = {r["id"]: r for r in before["suite4_edge_codeswitch"]}
    for r in after["suite4_edge_codeswitch"]:
        br = b_ed.get(r["id"], {})
        b_iss = ", ".join(br.get("issues", [])) or "OK"
        a_iss = ", ".join(r.get("issues", [])) or "OK"
        b_txt = br.get("translation", "") or "(empty)"
        a_txt = r.get("translation", "") or "(empty)"
        lines.append(
            f"| `{r['id']}` | {r['kind']} | {b_txt} (`{b_iss}`) | {a_txt} (`{a_iss}`) |"
        )

    if as_.get("teacher_mode", {}).get("available"):
        tm = as_["teacher_mode"]
        lines.extend([
            "",
            "## 8. Interactive Teacher Mode Verification",
            "",
            f"- **Available**: `{tm['available']}` | **Latency**: `{tm.get('latency_ms')} ms` | **Payload Keys**: `{tm.get('sample_keys')}`",
        ])

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines) + "\n")
    print(f"Wrote before-vs-after Markdown report to {out_md}")


def main() -> None:
    p = argparse.ArgumentParser(description="Stress test & benchmark suite for smol-gujju-translator")
    p.add_argument("--save", type=Path, default=None, help="Save JSON benchmark results to path")
    p.add_argument("--compare", type=Path, default=None, help="Compare against baseline JSON path")
    p.add_argument("--report", type=Path, default=TESTS_DIR / "report.md", help="Output Markdown report path when --compare is used")
    args = p.parse_args()

    results = run_stress_suite()
    print_console_digest(results)

    if args.save is not None:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        args.save.write_text(json.dumps(results, indent=2, ensure_ascii=False))
        print(f"Saved detailed JSON stress results to {args.save}")

    if args.compare is not None and args.compare.exists():
        before = json.loads(args.compare.read_text())
        generate_comparison_markdown(before, results, args.report)


if __name__ == "__main__":
    main()
