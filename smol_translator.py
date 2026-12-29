"""smol-gujju-translator: Ultra-compact (~52.4 MB / 50.0 MiB) 100% offline bidirectional
Gujarati <-> English Speech-to-Text, Speech-to-Speech Translator & Language Teacher.

Pipeline:
  Audio (.wav / .opus, any sample rate -> auto-resampled to 16 kHz mono PCM)
    -> [STT] udgamlabs/shruti-gujarati (29.74 MB, 4-bit QAT, auto Gu/En detection)
    -> [MT]  ultra_smol pruned + tied + outlier-preserving Q4 indic-translate-mini (22.65 MB)
             + teacher-distilled conversational instinct ("taste") layer (56.2 KB)
    -> [TTS] native Blood binary (~11 ms/clip, 310x RT, bit-exact) or zero-import pure-Python
             tts_engines/ (16.4 KB Gu F, 16.3 KB Gu M, 21.4 KB En = 54.1 KB total)
    -> Natural Idiomatic Text + Synthesized 16 kHz Speech (.wav) [+ --teach Lesson Mode]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import wave
from pathlib import Path
from typing import Any

os.environ.setdefault("CACTUS_TELEMETRY", "0")

import numpy as np
from cactus import Whistle
from translator_mt import SmolGujjuMT

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tts_engines") not in sys.path:
    sys.path.insert(0, str(ROOT / "tts_engines"))

import en_tts
import gu_female
import gu_male

try:
    from teacher import (
        GujjuTutor,
        TasteTranslator,
        detect_lang_with_gujlish,
        format_lesson,
        is_gujlish,
    )
except ImportError:
    from teacher.tutor import (  # type: ignore[no-redef]
        GujjuTutor,
        TasteTranslator,
        detect_lang_with_gujlish,
        format_lesson,
        is_gujlish,
    )

try:
    from blood.bridge import has_blood_tts, speak as blood_speak
except Exception:

    def has_blood_tts() -> bool:
        return False

    def blood_speak(text: str, voice: str = "female") -> bytes:
        raise FileNotFoundError("Blood TTS bridge unavailable")


_AUDIO_EXTS = {".wav", ".opus", ".ogg", ".flac", ".mp3"}


def detect_lang(text: str, stt_lang: str | None = None) -> str:
    """Detect whether text/transcript is Gujarati (incl. Romanized Gujlish) or English."""
    return detect_lang_with_gujlish(text, stt_lang)


def save_wav(path: Path, pcm: bytes, sr: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm)


def _decode_pcm_wav_mono(path: Path) -> tuple[np.ndarray, int] | None:
    """Decode standard 8/16/24/32-bit integer PCM WAV into mono float32 [-1, 1]."""
    try:
        with wave.open(str(path), "rb") as wf:
            nch = wf.getnchannels()
            sw = wf.getsampwidth()
            sr = wf.getframerate()
            nframes = wf.getnframes()
            raw = wf.readframes(nframes)
    except Exception:
        return None

    if nframes == 0 or not raw:
        return np.zeros(0, dtype=np.float32), sr

    if sw == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    elif sw == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    elif sw == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float32) / 2147483648.0
    elif sw == 3:
        b = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        signed = (
            b[:, 0].astype(np.int32)
            | (b[:, 1].astype(np.int32) << 8)
            | (b[:, 2].astype(np.int8).astype(np.int32) << 16)
        )
        data = signed.astype(np.float32) / 8388608.0
    else:
        return None

    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    return data, sr


def _ensure_16k_mono_wav(audio_path: str | Path) -> tuple[str, Path | None]:
    """Return a 16 kHz mono 16-bit PCM WAV path for Whistle STT.

    Fast-paths native 16 kHz mono s16le WAVs with zero copy; transparently decodes and
    anti-alias sinc-resamples non-16 kHz WAVs (e.g. 48 kHz studio audio), multi-channel
    WAVs, or compressed `.opus`/`.ogg`/`.flac` clips completely offline in NumPy.
    """
    p = Path(audio_path)
    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p), "rb") as wf:
                if wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == 16000:
                    return str(p), None
        except Exception:
            pass

    decoded = _decode_pcm_wav_mono(p) if p.suffix.lower() == ".wav" else None
    if decoded is None:
        import soundfile as sf

        arr, sr = sf.read(str(p), dtype="float32", always_2d=True)
        mono = arr.mean(axis=1) if arr.shape[1] > 1 else arr[:, 0]
    else:
        mono, sr = decoded

    if sr != 16000 and len(mono) > 0:
        n = len(mono)
        new_n = max(1, int(round(n * 16000.0 / float(sr))))
        spec = np.fft.rfft(mono.astype(np.float64))
        tgt_bins = new_n // 2 + 1
        if tgt_bins <= len(spec):
            spec_16k = spec[:tgt_bins]
        else:
            spec_16k = np.zeros(tgt_bins, dtype=np.complex128)
            spec_16k[: len(spec)] = spec
        mono = (np.fft.irfft(spec_16k, n=new_n) * (new_n / float(n))).astype(np.float32)

    pcm16 = np.clip(np.rint(mono * 32767.0), -32768, 32767).astype("<i2").tobytes()
    fd, tmp_name = tempfile.mkstemp(prefix="smol_16k_", suffix=".wav")
    os.close(fd)
    tmp_path = Path(tmp_name)
    save_wav(tmp_path, pcm16, sr=16000)
    return str(tmp_path), tmp_path


def _resolve_mt_dir(mdir: Path) -> Path:
    ultra = mdir / "ultra_smol"
    if (ultra / "encoder.onnx").exists():
        return ultra
    return mdir / "itm_gu_en_q4"


class SmolSpeechTranslator:
    def __init__(
        self,
        models_dir: Path | None = None,
        threads: int = 4,
        use_taste: bool = True,
        use_blood: bool = True,
    ):
        mdir = models_dir or (ROOT / "models")
        mt_dir = _resolve_mt_dir(mdir)

        t0 = time.perf_counter()
        self.stt = Whistle(str(mdir / "shruti" / "shruti-gujarati.cact"))
        t1 = time.perf_counter()
        self.base_mt = SmolGujjuMT(mt_dir, threads=threads)
        self.mt = TasteTranslator(self.base_mt) if use_taste else self.base_mt
        self.tutor = GujjuTutor(mt=self.mt)
        t2 = time.perf_counter()

        self.use_blood = bool(use_blood and has_blood_tts())
        self.load_ms = {
            "stt_ms": round((t1 - t0) * 1000),
            "mt_ms": round((t2 - t1) * 1000),
            "total_ms": round((t2 - t0) * 1000),
        }

    def translate_text(
        self,
        text: str,
        src: str = "auto",
        tgt: str = "auto",
        beam: int = 4,
    ) -> str:
        eff_beam = max(int(beam), 4) if isinstance(self.mt, TasteTranslator) else int(beam)
        return self.mt.translate(text, src=src, tgt=tgt, beam=eff_beam)

    def synthesize(self, text: str, lang: str, voice: str = "female") -> bytes:
        if lang == "en":
            return en_tts.speak(text)
        if self.use_blood and has_blood_tts():
            try:
                return blood_speak(text, voice=voice)
            except Exception:
                pass
        return gu_male.speak(text) if voice == "male" else gu_female.speak(text)

    def teach(
        self,
        text: str,
        src: str = "auto",
        tgt: str = "auto",
        voice: str = "female",
        out_wav: str | Path | None = None,
        synthesize_audio: bool = True,
    ) -> dict[str, Any]:
        return self.tutor.teach(
            text,
            src=src,
            tgt=tgt,
            voice=voice,
            out_wav=out_wav,
            synthesize_audio=synthesize_audio,
        )

    def translate_audio(
        self,
        wav_path: str | Path,
        src: str = "auto",
        tgt: str = "auto",
        voice: str = "female",
        out_wav: str | Path | None = None,
        beam: int = 4,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        stt_wav, tmp_wav = _ensure_16k_mono_wav(wav_path)
        try:
            res = self.stt.transcribe(stt_wav)
        finally:
            if tmp_wav is not None:
                tmp_wav.unlink(missing_ok=True)
        t1 = time.perf_counter()

        transcript = (res["text"] if isinstance(res, dict) else str(res)).strip()
        stt_lang = res.get("language") if isinstance(res, dict) else None

        src_lang = detect_lang(transcript, stt_lang) if src == "auto" else src
        tgt_lang = ("en" if src_lang == "gu" else "gu") if tgt == "auto" else tgt

        # Capitalize first letter of lowercase English STT output for cleaner MT
        if src_lang == "en" and transcript and not is_gujlish(transcript):
            mt_in = transcript[0].upper() + transcript[1:]
        else:
            mt_in = transcript

        translation = self.translate_text(mt_in, src=src_lang, tgt=tgt_lang, beam=beam) if mt_in else ""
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
            "tts_backend": "blood-native" if (tgt_lang == "gu" and self.use_blood) else "python-zero-import",
            "timing_ms": {
                "stt": round((t1 - t0) * 1000),
                "mt": round((t2 - t1) * 1000),
                "tts": round((t3 - t2) * 1000),
                "total": round((t3 - t0) * 1000),
            },
        }


def footprint_report(models_dir: Path | None = None) -> dict[str, Any]:
    mdir = models_dir or (ROOT / "models")
    mt_dir = _resolve_mt_dir(mdir)
    stt_b = (mdir / "shruti" / "shruti-gujarati.cact").stat().st_size
    mt_b = sum(f.stat().st_size for f in mt_dir.iterdir() if f.is_file())
    tts_b = sum(f.stat().st_size for f in (ROOT / "tts_engines").glob("*.py"))
    teacher_b = sum(
        (ROOT / "teacher" / fn).stat().st_size
        for fn in ("__init__.py", "tutor.py", "taste_kb.json")
        if (ROOT / "teacher" / fn).exists()
    )
    return {
        "stt_bytes": stt_b,
        "mt_dir": str(mt_dir.relative_to(ROOT)) if mt_dir.is_relative_to(ROOT) else str(mt_dir),
        "mt_bytes": mt_b,
        "tts_bytes": tts_b,
        "total_bytes": stt_b + mt_b + tts_b,
        "teacher_runtime_bytes": teacher_b,
        "blood_tts_available": has_blood_tts(),
    }


def _is_audio_file(arg: str) -> bool:
    p = Path(arg)
    return p.is_file() and p.suffix.lower() in _AUDIO_EXTS


def main() -> None:
    p = argparse.ArgumentParser(
        description="Offline ~52.4 MB Gujarati <-> English Speech Translator & Language Teacher"
    )
    p.add_argument(
        "input",
        nargs="?",
        help="Input WAV/Opus audio file (or Gujarati/Gujlish/English text when used with --teach or --text)",
    )
    p.add_argument("--src", choices=["auto", "gu", "en"], default="auto")
    p.add_argument("--tgt", choices=["auto", "gu", "en"], default="auto")
    p.add_argument("--voice", choices=["female", "male"], default="female", help="Gujarati output voice")
    p.add_argument("-o", "--out", default=None, help="Output WAV path (default: translated.wav for audio mode)")
    p.add_argument("--beam", type=int, default=4)
    p.add_argument(
        "--teach",
        nargs="?",
        const=True,
        default=False,
        metavar="TEXT",
        help="Interactive Language Teacher mode: natural vs literal breakdown, 42-phoneme G2P + IPA, and coaching WAV",
    )
    p.add_argument("--text", action="store_true", help="Treat positional input as text rather than an audio file")
    p.add_argument("--no-taste", action="store_true", help="Disable teacher-distilled conversational taste layer")
    p.add_argument("--no-blood", action="store_true", help="Disable native Blood TTS accelerator and force Python TTS")
    p.add_argument("--footprint", action="store_true", help="Print exact byte-level runtime footprint and exit")
    p.add_argument("--json", action="store_true", help="Emit JSON output")
    args = p.parse_args()

    if args.footprint:
        print(json.dumps(footprint_report(), indent=2))
        return

    teach_phrase = args.teach if isinstance(args.teach, str) else None
    teach_mode = bool(args.teach)
    target = teach_phrase if teach_phrase is not None else args.input
    if not target:
        p.error("Please provide an input audio file or `--teach \"phrase\"` (or `--footprint`).")

    if teach_mode:
        if not args.text and teach_phrase is None and _is_audio_file(target):
            tr = SmolSpeechTranslator(use_taste=not args.no_taste, use_blood=not args.no_blood)
            stt_wav, tmp_wav = _ensure_16k_mono_wav(target)
            try:
                res = tr.stt.transcribe(stt_wav)
            finally:
                if tmp_wav is not None:
                    tmp_wav.unlink(missing_ok=True)
            phrase = (res["text"] if isinstance(res, dict) else str(res)).strip()
            lesson = tr.teach(
                phrase,
                src=args.src,
                tgt=args.tgt,
                voice=args.voice,
                out_wav=args.out,
                synthesize_audio=bool(args.out) or not args.json,
            )
        else:
            tutor = GujjuTutor()
            lesson = tutor.teach(
                target,
                src=args.src,
                tgt=args.tgt,
                voice=args.voice,
                out_wav=args.out,
                synthesize_audio=bool(args.out) or not args.json,
            )
        if args.json:
            print(json.dumps(lesson, ensure_ascii=False, indent=2))
        else:
            print(format_lesson(lesson))
        return

    if args.text or not _is_audio_file(target):
        if not args.text and Path(target).suffix.lower() in _AUDIO_EXTS:
            p.error(f"Audio file not found: {target}")
        mt_dir = _resolve_mt_dir(ROOT / "models")
        base_mt = SmolGujjuMT(mt_dir)
        mt = base_mt if args.no_taste else TasteTranslator(base_mt)
        src_lang = detect_lang(target) if args.src == "auto" else args.src
        tgt_lang = ("en" if src_lang == "gu" else "gu") if args.tgt == "auto" else args.tgt
        t0 = time.perf_counter()
        eff_beam = max(args.beam, 4) if isinstance(mt, TasteTranslator) else args.beam
        tr_out = mt.translate(target, src=src_lang, tgt=tgt_lang, beam=eff_beam)
        mt_ms = round((time.perf_counter() - t0) * 1000)
        pcm = b""
        tts_ms = 0
        if args.out and tr_out:
            t1 = time.perf_counter()
            if tgt_lang == "en":
                pcm = en_tts.speak(tr_out)
            elif not args.no_blood and has_blood_tts():
                pcm = blood_speak(tr_out, voice=args.voice)
            else:
                pcm = gu_male.speak(tr_out) if args.voice == "male" else gu_female.speak(tr_out)
            save_wav(Path(args.out), pcm)
            tts_ms = round((time.perf_counter() - t1) * 1000)
        payload = {
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "input": target,
            "translation": tr_out,
            "output_wav": args.out,
            "audio_sec": round(len(pcm) / 32000.0, 2),
            "timing_ms": {"mt": mt_ms, "tts": tts_ms, "total": mt_ms + tts_ms},
        }
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"[{src_lang} -> {tgt_lang}] (MT {mt_ms}ms" + (f" | TTS {tts_ms}ms)" if args.out else ")"))
            print(f"  IN : {target}")
            print(f"  OUT: {tr_out}")
            if args.out:
                print(f"  WAV: {args.out} ({payload['audio_sec']}s)")
        return

    out_wav = args.out if args.out is not None else "translated.wav"
    tr = SmolSpeechTranslator(use_taste=not args.no_taste, use_blood=not args.no_blood)
    out = tr.translate_audio(
        target,
        src=args.src,
        tgt=args.tgt,
        voice=args.voice,
        out_wav=out_wav,
        beam=args.beam,
    )
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(
            f"[{out['src_lang']} -> {out['tgt_lang']}] "
            f"({out['timing_ms']['total']} ms: STT {out['timing_ms']['stt']}ms | "
            f"MT {out['timing_ms']['mt']}ms | TTS {out['timing_ms']['tts']}ms [{out['tts_backend']}])"
        )
        print(f"  STT: {out['transcript']}")
        print(f"  MT : {out['translation']}")
        print(f"  WAV: {out['output_wav']} ({out['audio_sec']}s)")


if __name__ == "__main__":
    main()
