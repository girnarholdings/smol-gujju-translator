#!/usr/bin/env python3
"""Independent verification & benchmark suite for the Blood Gujarati TTS port."""

from __future__ import annotations

import hashlib
import math
import struct
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

BLOOD_DIR = Path(__file__).resolve().parent
ROOT_DIR = BLOOD_DIR.parent
sys.path.insert(0, str(ROOT_DIR / "tts_engines"))
sys.path.insert(0, str(ROOT_DIR))

import gu_female  # noqa: E402
import gu_male  # noqa: E402
from blood import bridge  # noqa: E402

PHRASES = [
    "કેમ છો મોટા ભાઈ?",
    "ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ.",
    "મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?",
    "kem chho mota bhai, majama?",
    "આજે ૨૦૨૬ માં ગુજરાતી ભાષા સાંભળો!",
]


def main() -> None:
    py_fem_b = (ROOT_DIR / "tts_engines" / "gu_female.py").stat().st_size
    py_mal_b = (ROOT_DIR / "tts_engines" / "gu_male.py").stat().st_size
    bl_compact_b = (BLOOD_DIR / "compact" / "main.blood").stat().st_size
    bl_mod_b = sum(
        p.stat().st_size
        for p in [
            BLOOD_DIR / "g2p.blood",
            BLOOD_DIR / "tts.blood",
            BLOOD_DIR / "weights.blood",
            BLOOD_DIR / "adpcm.blood",
            BLOOD_DIR / "main.blood",
        ]
    )
    bin_optz = (BLOOD_DIR / "bin" / "smol_gujju_tts").stat().st_size
    bin_opt3 = (BLOOD_DIR / "bin" / "smol_gujju_tts_fast").stat().st_size
    bin_comp = (BLOOD_DIR / "bin" / "gu_female_compact").stat().st_size
    wasm_p = BLOOD_DIR / "bin" / "gu_female.wasm"
    wasmgz_p = BLOOD_DIR / "bin" / "gu_female.wasm.gz"

    baseline_py_fem_b = 20_780
    print("=== 1. Source & Binary Sizes (Exact Bytes) ===")
    print(f"  Baseline gu_female.py (Base-92)  : {baseline_py_fem_b:>8,} B")
    print(f"  Current tts_engines/gu_female.py : {py_fem_b:>8,} B")
    print(f"  Blood compact/main.blood (1-file): {bl_compact_b:>8,} B  (delta: {bl_compact_b - baseline_py_fem_b:+,} B vs 20,780 B baseline)")
    print(f"  Current gu_female + gu_male (.py): {py_fem_b + py_mal_b:>8,} B")
    print(f"  Blood modular package (F+M+ADPCM): {bl_mod_b:>8,} B")
    print(f"  Native ELF gu_female_compact -Oz : {bin_comp:>8,} B")
    print(f"  Native ELF smol_gujju_tts (F+M)  : {bin_optz:>8,} B")
    print(f"  Native ELF smol_gujju_tts_fast   : {bin_opt3:>8,} B")
    if wasm_p.is_file():
        print(f"  WebAssembly WASI gu_female.wasm  : {wasm_p.stat().st_size:>8,} B")
    if wasmgz_p.is_file():
        print(f"  WebAssembly WASI gu_female.wasm.gz: {wasmgz_p.stat().st_size:>7,} B")

    assert bl_compact_b < baseline_py_fem_b, "Expected compact/main.blood < 20,780 B baseline gu_female.py"

    print("\n=== 2. Bit-Exact SHA-256 PCM Verification (Python vs Blood) ===")
    total_samples_checked = 0
    for voice, py_mod in [("female", gu_female), ("male", gu_male)]:
        for idx, text in enumerate(PHRASES):
            py_pcm = py_mod.speak(text)
            bl_pcm = bridge.speak(text, voice=voice)
            assert py_pcm == bl_pcm, f"PCM mismatch on {voice} phrase {idx}!"
            if voice == "female":
                wav_c = subprocess.check_output(
                    [str(BLOOD_DIR / "bin" / "gu_female_compact")],
                    input=text.encode("utf-8"),
                )
                assert wav_c[:4] == b"RIFF" and wav_c[44:] == py_pcm, "Compact WAV mismatch!"
            total_samples_checked += len(py_pcm) // 2
            h = hashlib.sha256(bl_pcm).hexdigest()[:16]
            print(f"  [{voice:6s} #{idx}] {len(bl_pcm):>7,} B PCM | max_diff=0 | exact=100.00% | sha256={h}")
    print(f"  PASS: {total_samples_checked:,} 16-bit samples verified 100.000% byte-identical (max_diff=0)!")

    print("\n=== 3. Speed Benchmark (Realtime Factor & Subprocess Wall-Clock) ===")
    _ = gu_female.speak(PHRASES[0])
    t0 = time.perf_counter()
    py_bytes = sum(len(gu_female.speak(p)) for p in PHRASES)
    py_dt = time.perf_counter() - t0
    audio_sec = py_bytes / 32000.0

    _ = bridge.speak(PHRASES[0], voice="female")
    t1 = time.perf_counter()
    bl_bytes = sum(len(bridge.speak(p, voice="female")) for p in PHRASES)
    bl_sub_dt = time.perf_counter() - t1
    assert py_bytes == bl_bytes

    bench_f = subprocess.check_output(
        [str(BLOOD_DIR / "bin" / "smol_gujju_tts_fast"), "--voice", "female", "--bench", "50", PHRASES[1]],
        text=True,
    ).strip()
    bench_m = subprocess.check_output(
        [str(BLOOD_DIR / "bin" / "smol_gujju_tts_fast"), "--voice", "male", "--bench", "50", PHRASES[1]],
        text=True,
    ).strip()

    print(f"  Python gu_female.py (5 clips, {audio_sec:.2f}s audio): {py_dt*1000:7.1f} ms ({audio_sec/py_dt:6.2f}x realtime)")
    print(f"  Blood bridge.speak subprocess (5 clips)      : {bl_sub_dt*1000:7.1f} ms ({audio_sec/bl_sub_dt:6.2f}x realtime, {py_dt/bl_sub_dt:.1f}x faster)")
    print(f"  Blood in-process female (--bench 50)         : {bench_f}")
    print(f"  Blood in-process male   (--bench 50)         : {bench_m}")

    print("\n=== 4. 4-Bit IMA-ADPCM WAV Sample Compression Verification ===")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for idx, text in enumerate(PHRASES[:3]):
            pcm_wav = td_p / f"s{idx}.wav"
            ima_wav = td_p / f"s{idx}.ima.wav"
            dec_wav = td_p / f"s{idx}.dec.wav"
            subprocess.check_call([str(BLOOD_DIR / "bin" / "smol_gujju_tts_fast"), "-o", str(pcm_wav), text], stdout=subprocess.DEVNULL)
            subprocess.check_call([str(BLOOD_DIR / "bin" / "smol_gujju_tts_fast"), "--ima", "-o", str(ima_wav), text], stdout=subprocess.DEVNULL)
            subprocess.check_call([str(BLOOD_DIR / "bin" / "smol_gujju_tts_fast"), "--decode-ima", str(ima_wav), "-o", str(dec_wav)], stdout=subprocess.DEVNULL)
            with wave.open(str(pcm_wav), "rb") as w1, wave.open(str(dec_wav), "rb") as w2:
                n = w1.getnframes()
                assert n == w2.getnframes()
                a = struct.unpack(f"<{n}h", w1.readframes(n))
                b = struct.unpack(f"<{n}h", w2.readframes(n))
            sig = sum(x * x for x in a)
            err = sum((x - y) ** 2 for x, y in zip(a, b))
            snr = 10.0 * math.log10(sig / max(1, err))
            ratio = pcm_wav.stat().st_size / ima_wav.stat().st_size
            print(f"  [clip #{idx}] PCM WAV {pcm_wav.stat().st_size:>7,} B -> IMA-ADPCM WAV {ima_wav.stat().st_size:>6,} B ({ratio:.2f}x smaller, SNR={snr:.2f} dB)")


if __name__ == "__main__":
    main()
