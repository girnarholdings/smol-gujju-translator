#!/usr/bin/env python3
"""Reproducibly download and shrink all models for smol-gujju-translator.

Keeping binary weights out of git keeps the repository < 2 MB while letting any
machine reproduce the exact ~52.44 MB (`ultra_smol`) offline speech-to-speech bundle:

  1. STT: `udgamlabs/shruti-gujarati` (Apache-2.0) -> `models/shruti/shruti-gujarati.cact` (29.74 MB)
  2. MT : `sulabhkatiyar/indic-translate-mini` (INT8 source) -> `compress/shrink_v2.py`
          (pruned 3,462-piece SentencePiece & tied 4-bit embeddings + outlier-preserving
          `[-8..+7]` Q4 MatMulNBits + FP16 scales/norms + shared decoder attention)
          -> `models/ultra_smol/` (22.65 MB raw / 19.84 MB `.tar.xz`)
          (with optional `--legacy-q4` fallback via `shrink_mt.py` -> `models/itm_gu_en_q4/`).

Usage:
  python setup_models.py
  python setup_models.py --clean-source   # remove intermediate 60 MB models/itm/ after shrinking
  python setup_models.py --verify-only    # verify existing local models without network
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS_DIR = ROOT / "models"

SHRUTI_REPO = "udgamlabs/shruti-gujarati"
SHRUTI_REV = "188811e8a4e79709217e90eab299fa92c74d0d78"
SHRUTI_FILES = [
    "config.json",
    "shruti-gujarati.cact",
]

ITM_REPO = "sulabhkatiyar/indic-translate-mini"
ITM_REV = "22fe3ec8c32ffdcde56668ec96b4a8fcfdcbbc26"
ITM_FILES = [
    "config.json",
    "manifest.json",
    "encoder.onnx",
    "decoder_side0.onnx",
    "decoder_side1.onnx",
    "outproj.onnx",
    "embed_q.npy",
    "embed_scale.npy",
    "slice_ids.npy",
    "tokenizer/spm.model",
    "tokenizer/spm.vocab",
    "tokenizer/masks.json",
    "tokenizer/fertility.json",
]


def _dir_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.iterdir() if f.is_file())


def download_shruti(models_dir: Path, force: bool = False) -> Path:
    from huggingface_hub import hf_hub_download

    shruti_dir = models_dir / "shruti"
    shruti_dir.mkdir(parents=True, exist_ok=True)
    cact_path = shruti_dir / "shruti-gujarati.cact"
    if not force and cact_path.exists() and cact_path.stat().st_size > 25_000_000:
        print(f"[STT] Using existing {cact_path.relative_to(ROOT)} ({cact_path.stat().st_size / 1e6:.2f} MB)")
        return shruti_dir

    print(f"[STT] Downloading {SHRUTI_REPO}@{SHRUTI_REV[:8]} -> {shruti_dir.relative_to(ROOT)} ...")
    for fname in SHRUTI_FILES:
        hf_hub_download(
            repo_id=SHRUTI_REPO,
            revision=SHRUTI_REV,
            filename=fname,
            local_dir=str(shruti_dir),
        )
    cache_dir = shruti_dir / ".cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)
    print(f"[STT] Ready: {cact_path.stat().st_size / 1e6:.2f} MB")
    return shruti_dir


def download_itm_source(models_dir: Path, force: bool = False) -> Path:
    from huggingface_hub import hf_hub_download

    itm_dir = models_dir / "itm"
    itm_dir.mkdir(parents=True, exist_ok=True)
    needed = [itm_dir / f for f in ITM_FILES]
    if not force and all(p.exists() for p in needed):
        print(f"[MT ] Using existing source {itm_dir.relative_to(ROOT)} ({_dir_bytes(itm_dir) / 1e6:.2f} MB)")
        return itm_dir

    print(f"[MT ] Downloading {ITM_REPO}@{ITM_REV[:8]} (INT8 source, skipping 238 MB FP32) ...")
    for fname in ITM_FILES:
        hf_hub_download(
            repo_id=ITM_REPO,
            revision=ITM_REV,
            filename=fname,
            local_dir=str(itm_dir),
        )
    cache_dir = itm_dir / ".cache"
    if cache_dir.exists():
        shutil.rmtree(cache_dir, ignore_errors=True)
    return itm_dir


def build_shrunk_mt(
    models_dir: Path,
    block_size: int = 32,
    legacy_q4: bool = False,
    force: bool = False,
) -> None:
    ultra_script = ROOT / "compress" / "shrink_v2.py"
    ultra_dir = models_dir / "ultra_smol"
    ultra_required = [
        "encoder.onnx",
        "decoder_side0.onnx",
        "decoder_side1.onnx",
        "dec_shared.bin",
        "vocab_gu_en.npz",
        "spm.model",
        "config.json",
    ]

    if ultra_script.exists():
        if force or not all((ultra_dir / f).exists() for f in ultra_required):
            download_itm_source(models_dir, force=force)
            print(f"[MT ] Building ultra_smol bundle via {ultra_script.relative_to(ROOT)} -> {ultra_dir.relative_to(ROOT)} ...")
            subprocess.run(
                [sys.executable, str(ultra_script), "--dst", str(ultra_dir)],
                check=True,
                cwd=str(ROOT),
            )
        else:
            print(f"[MT ] Using existing {ultra_dir.relative_to(ROOT)} ({_dir_bytes(ultra_dir) / 1e6:.2f} MB)")

    if legacy_q4 or not ultra_script.exists():
        q4_dir = models_dir / "itm_gu_en_q4"
        q4_required = ["encoder.onnx", "decoder_side0.onnx", "decoder_side1.onnx", "vocab_gu_en.npz", "spm.model", "config.json"]
        if force or not all((q4_dir / f).exists() for f in q4_required):
            download_itm_source(models_dir, force=force)
            print(f"[MT ] Shrinking baseline Q4 -> {q4_dir.relative_to(ROOT)} (block_size={block_size}) ...")
            subprocess.run([sys.executable, str(ROOT / "shrink_mt.py"), str(block_size)], check=True, cwd=str(ROOT))
        else:
            print(f"[MT ] Using existing {q4_dir.relative_to(ROOT)} ({_dir_bytes(q4_dir) / 1e6:.2f} MB)")


def verify_models(models_dir: Path) -> int:
    cact = models_dir / "shruti" / "shruti-gujarati.cact"
    if not cact.exists():
        print(f"ERROR: Missing STT weights at {cact}", file=sys.stderr)
        return 1

    ultra_dir = models_dir / "ultra_smol"
    q4_dir = models_dir / "itm_gu_en_q4"
    active_mt = ultra_dir if (ultra_dir / "encoder.onnx").exists() else q4_dir
    if not (active_mt / "encoder.onnx").exists():
        print(f"ERROR: Missing shrunk MT bundle in {ultra_dir} or {q4_dir}", file=sys.stderr)
        return 1

    stt_b = cact.stat().st_size
    mt_b = _dir_bytes(active_mt)
    tts_b = sum(f.stat().st_size for f in (ROOT / "tts_engines").glob("*.py"))
    tot_b = stt_b + mt_b + tts_b

    teacher_b = sum(
        (ROOT / "teacher" / fn).stat().st_size
        for fn in ("__init__.py", "tutor.py", "taste_kb.json")
        if (ROOT / "teacher" / fn).exists()
    )

    print("\n=== Verified Offline Runtime Footprint ===")
    print(f"  STT ({cact.relative_to(ROOT)}) : {stt_b:>10,d} B ({stt_b / 1e6:.2f} MB)")
    print(f"  MT  ({active_mt.relative_to(ROOT)})          : {mt_b:>10,d} B ({mt_b / 1e6:.2f} MB)")
    print(f"  TTS (tts_engines/*.py, 0-import UTF-8)  : {tts_b:>10,d} B ({tts_b / 1e3:.1f} KB)")
    print(f"  ACTIVE S2S TOTAL (STT + MT + TTS)       : {tot_b:>10,d} B ({tot_b / 1e6:.2f} MB / {tot_b / (1024**2):.2f} MiB)")
    if teacher_b:
        print(f"  + Teacher & Taste Layer (teacher/)      : {teacher_b:>10,d} B ({teacher_b / 1e3:.1f} KB)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Download and shrink offline models for smol-gujju-translator")
    parser.add_argument("--models-dir", type=Path, default=MODELS_DIR, help="Target models directory")
    parser.add_argument("--block-size", type=int, default=32, help="Q4 MatMulNBits block size for legacy shrink_mt.py")
    parser.add_argument("--legacy-q4", action="store_true", help="Also build legacy 28.39 MB models/itm_gu_en_q4 bundle")
    parser.add_argument("--force", action="store_true", help="Re-download and re-quantize even if files exist")
    parser.add_argument("--clean-source", action="store_true", help="Remove intermediate 60 MB models/itm/ after shrinking")
    parser.add_argument("--verify-only", action="store_true", help="Verify local model bundle without downloading")
    args = parser.parse_args()

    if args.verify_only:
        return verify_models(args.models_dir)

    download_shruti(args.models_dir, force=args.force)
    build_shrunk_mt(args.models_dir, block_size=args.block_size, legacy_q4=args.legacy_q4, force=args.force)

    if args.clean_source:
        itm_dir = args.models_dir / "itm"
        if itm_dir.exists():
            print(f"[CLEAN] Removing intermediate {itm_dir.relative_to(ROOT)} ...")
            shutil.rmtree(itm_dir)

    return verify_models(args.models_dir)


if __name__ == "__main__":
    raise SystemExit(main())
