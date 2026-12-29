"""smol-gujju-translator: Ultra-compact (~58 MB) 100% offline bidirectional
Gujarati <-> English Speech-to-Text & Speech-to-Speech Translator.

Pipeline:
  Audio (.wav, 16 kHz)
    -> [STT] udgamlabs/shruti-gujarati (29.7 MB, 4-bit QAT, auto Gu/En detection)
    -> [MT]  pruned + tied + 4-bit MatMulNBits indic-translate-mini (28.4 MB, Gu <-> En)
    -> [TTS] zero-import small-tts (26 KiB En) / smol-gujju-tts (20 KiB Gu F/M)
    -> Translated Text + Translated Speech (.wav)
"""

import argparse
import os
import sys
import time
import wave
from pathlib import Path

os.environ.setdefault("CACTUS_TELEMETRY", "0")

from cactus import Whistle
from translator_mt import SmolGujjuMT

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tts_engines"))
import en_tts
import gu_female
import gu_male


def detect_lang(text: str, stt_lang: str | None = None) -> str:
    """Detect whether transcript is Gujarati or English using script + STT hint."""
    gu_chars = sum(1 for c in text if "\u0a80" <= c <= "\u0aff")
    en_chars = sum(1 for c in text if "a" <= c.lower() <= "z")
    if gu_chars > 0 and gu_chars >= en_chars * 0.4:
        return "gu"
    if en_chars > 0 and gu_chars == 0:
        return "en"
    return "gu" if stt_lang == "gu" else "en"


def save_wav(path: Path, pcm: bytes, sr: int = 16000):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm)


class SmolSpeechTranslator:
    def __init__(self, models_dir: Path | None = None, threads: int = 4):
        mdir = models_dir or (ROOT / "models")
        t0 = time.perf_counter()
        self.stt = Whistle(str(mdir / "shruti" / "shruti-gujarati.cact"))
        t1 = time.perf_counter()
        self.mt = SmolGujjuMT(mdir / "itm_gu_en_q4", threads=threads)
        t2 = time.perf_counter()
        self.load_ms = {
            "stt_ms": round((t1 - t0) * 1000),
            "mt_ms": round((t2 - t1) * 1000),
            "total_ms": round((t2 - t0) * 1000),
        }

    def synthesize(self, text: str, lang: str, voice: str = "female") -> bytes:
        if lang == "en":
            return en_tts.speak(text)
        return gu_male.speak(text) if voice == "male" else gu_female.speak(text)

    def translate_audio(
        self,
        wav_path: str | Path,
        src: str = "auto",
        tgt: str = "auto",
        voice: str = "female",
        out_wav: str | Path | None = None,
        beam: int = 3,
    ) -> dict:
        t0 = time.perf_counter()
        res = self.stt.transcribe(str(wav_path))
        t1 = time.perf_counter()

        transcript = (res["text"] if isinstance(res, dict) else str(res)).strip()
        stt_lang = res.get("language") if isinstance(res, dict) else None

        src_lang = detect_lang(transcript, stt_lang) if src == "auto" else src
        tgt_lang = ("en" if src_lang == "gu" else "gu") if tgt == "auto" else tgt

        # Capitalize first letter of lowercase English STT output for cleaner MT
        mt_in = transcript[0].upper() + transcript[1:] if (src_lang == "en" and transcript) else transcript
        translation = self.mt.translate(mt_in, src=src_lang, tgt=tgt_lang, beam=beam)
        t2 = time.perf_counter()

        pcm = b""
        if translation:
            pcm = self.synthesize(translation, lang=tgt_lang, voice=voice)
            if out_wav is not None:
                save_wav(Path(out_wav), pcm)
        t3 = time.perf_counter()

        return {
            "input_wav": str(wav_path),
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "transcript": transcript,
            "translation": translation,
            "output_wav": str(out_wav) if out_wav else None,
            "audio_sec": round(len(pcm) / 32000.0, 2),
            "timing_ms": {
                "stt": round((t1 - t0) * 1000),
                "mt": round((t2 - t1) * 1000),
                "tts": round((t3 - t2) * 1000),
                "total": round((t3 - t0) * 1000),
            },
        }


def footprint_report(models_dir: Path | None = None) -> dict:
    mdir = models_dir or (ROOT / "models")
    stt_b = (mdir / "shruti" / "shruti-gujarati.cact").stat().st_size
    mt_b = sum(f.stat().st_size for f in (mdir / "itm_gu_en_q4").iterdir() if f.is_file())
    tts_b = sum(f.stat().st_size for f in (ROOT / "tts_engines").glob("*.py"))
    return {
        "stt_bytes": stt_b,
        "mt_bytes": mt_b,
        "tts_bytes": tts_b,
        "total_bytes": stt_b + mt_b + tts_b,
    }


def main():
    p = argparse.ArgumentParser(description="Offline ~58 MB Gujarati <-> English Speech Translator")
    p.add_argument("audio", help="Input 16 kHz WAV file")
    p.add_argument("--src", choices=["auto", "gu", "en"], default="auto")
    p.add_argument("--tgt", choices=["auto", "gu", "en"], default="auto")
    p.add_argument("--voice", choices=["female", "male"], default="female", help="Gujarati output voice")
    p.add_argument("-o", "--out", default="translated.wav", help="Output WAV path")
    p.add_argument("--beam", type=int, default=3)
    args = p.parse_args()

    tr = SmolSpeechTranslator()
    out = tr.translate_audio(args.audio, src=args.src, tgt=args.tgt, voice=args.voice, out_wav=args.out, beam=args.beam)
    print(f"[{out['src_lang']} -> {out['tgt_lang']}] ({out['timing_ms']['total']} ms: STT {out['timing_ms']['stt']}ms | MT {out['timing_ms']['mt']}ms | TTS {out['timing_ms']['tts']}ms)")
    print(f"  STT: {out['transcript']}")
    print(f"  MT : {out['translation']}")
    print(f"  WAV: {out['output_wav']} ({out['audio_sec']}s)")


if __name__ == "__main__":
    main()
