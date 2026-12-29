#!/usr/bin/env python3
"""Audit open-source MIT / Apache-2.0 / CC0 / CC-BY Gujarati<->English datasets &
teacher models on Hugging Face, and download clean disjoint conversational training
and held-out evaluation slices into teacher/data/ using only Python stdlib + huggingface_hub.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path

from huggingface_hub import hf_hub_download

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE

LICENSE_AUDIT = {
    "audit_date": "2026-12-29",
    "policy": "Prefer MIT, Apache-2.0, and CC0-1.0; allow CC-BY-4.0 only when clearly attributed; reject Non-Commercial (NC), ShareAlike (SA), or datasets whose underlying task instances have Unknown/unverified upstream licenses.",
    "models": [
        {
            "id": "udgamlabs/Paar-en-gu",
            "direction": "en->gu",
            "params": "17.3M",
            "size_int8_mb": 17.7,
            "size_with_vocab_mb": 19.7,
            "size_onnx_quant_mb": 27.9,
            "license": "Apache-2.0",
            "upstream_provenance": "Distilled from ai4bharat/indictrans2-en-indic-dist-200M (MIT) on ai4bharat/IndicCorpV2 (CC0-1.0). Verified explicit LICENSE (Apache-2.0, 11,357 B) + NOTICE (727 B).",
            "status": "APPROVED_TEACHER",
            "notes": "Unidirectional En->Gu only (no Paar-gu-en exists). Used as live En->Gu conversational teacher & benchmark comparator.",
        },
        {
            "id": "hari31416/indictrans2-indic-en-dist-200M-ONNX-int8",
            "direction": "gu->en (22 Indic->En)",
            "params": "200M",
            "size_int8_mb": 235.0,
            "license": "MIT",
            "upstream_provenance": "INT8 ONNX export of ai4bharat/indictrans2-indic-en-dist-200M (MIT License).",
            "status": "APPROVED_TEACHER",
            "notes": "Used offline in teacher/distill_eval.py to score, critique, and distill idiomatic Gu->En translations into our tiny <100 KiB taste layer.",
        },
        {
            "id": "udgamlabs/shruti-gujarati",
            "direction": "gu/en audio -> text (STT)",
            "params": "shruti-4bit-QAT",
            "size_int4_mb": 29.74,
            "license": "Apache-2.0",
            "upstream_provenance": "Udgam Labs Shruti Gujarati STT model card & Apache-2.0 license.",
            "status": "APPROVED_RUNTIME_STT",
        },
        {
            "id": "sulabhkatiyar/indic-translate-mini",
            "direction": "gu<->en (bidirectional, 22 directions)",
            "params": "48.8M (shrunk to 22.65 MB ultra_smol Q4 pruned Gu<->En)",
            "license": "Apache-2.0 (inference code) / upstream-data-licences (weights)",
            "upstream_provenance": "Trained from scratch on BPCC (CC0 packaging, BPCC-H-Daily/Seed CC-BY-4.0), Pralekha (CC-BY-4.0), Shiksha (CC-BY-4.0), Tatoeba (CC-BY-2.0-FR), OPUS.",
            "status": "BASELINE_STUDENT_RUNTIME",
        },
        {
            "id": "facebook/nllb-200-distilled-600M",
            "direction": "gu<->en",
            "license": "CC-BY-NC-4.0",
            "status": "REJECTED",
            "reason": "Non-Commercial (CC-BY-NC-4.0) restriction.",
        },
    ],
    "datasets": [
        {
            "id": "google/IndicGenBench_xorqa_in",
            "subset": "xorqa_gu_train.json (train) / xorqa_gu_dev.json (held-out eval)",
            "license": "MIT",
            "gated": False,
            "upstream_provenance": "First-party Google Research IndicGenBench cross-lingual Gujarati<->English QA benchmark (MIT License).",
            "status": "APPROVED",
            "usage": "Strictly disjoint train (40 pairs from xorqa_gu_train.json) & held-out eval (50 pairs from xorqa_gu_dev.json) parallel Gujarati<->English natural question pairs.",
        },
        {
            "id": "jay2219/Gujlish-Reasoning-Eval",
            "subset": "data/raw/benchmark_v1.json",
            "license": "MIT",
            "gated": False,
            "upstream_provenance": "First-party repo with explicit MIT LICENSE file (1,070 bytes, Copyright 2026 Jay Prajapati). Parallel English <-> Romanized Gujlish prompts.",
            "status": "APPROVED",
            "usage": "Conversational code-switched / Romanized Gujlish grounding (10 pairs).",
        },
        {
            "id": "mteb/IN22-Conv",
            "subset": "test (guj_Gujr <-> eng_Latn)",
            "license": "CC-BY-4.0",
            "gated": False,
            "upstream_provenance": "Official MTEB mirror of AI4Bharat IN22-Conv expert-authored everyday Indian conversation benchmark (CC-BY-4.0, attribution: AI4Bharat / Gala et al. 2023 IndicTrans2).",
            "status": "APPROVED_WITH_ATTRIBUTION",
            "usage": "Disjoint conversational distillation slice (70 turns from offsets 0..160) & strictly disjoint held-out conversational eval slice (50 turns from offsets 600..760).",
        },
        {
            "id": "ai4bharat/IndicCMix",
            "subset": "gu.parquet",
            "license": "MIT",
            "gated": True,
            "upstream_provenance": "First-party AI4Bharat code-mixed conversational dataset (MIT).",
            "status": "AUDITED_GATED_NOT_BUNDLED",
            "reason": "MIT-licensed, but HF repo is gated (HTTP 401 without user HF_TOKEN); excluded from unauthenticated build so reproduction requires zero credentials.",
        },
        {
            "id": "Lots-of-LoRAs/task439_eng_guj_parallel_corpus_gu_en_translation",
            "license": "Apache-2.0 (task wrapper only); Instance License = Unknown",
            "status": "REJECTED",
            "reason": "allenai/natural-instructions licenses task metadata/templates under Apache-2.0, but task439's underlying 'Instance License' is 'Unknown' (upstream shahparth123/eng_guj_parallel_corpus has no LICENSE file). Excluded.",
        },
        {
            "id": "ai4bharat/samanantar",
            "license": "CC-BY-NC-4.0",
            "status": "REJECTED",
            "reason": "Non-Commercial (CC-BY-NC-4.0) restriction.",
        },
        {
            "id": "openlanguagedata/flores_plus",
            "license": "CC-BY-SA-4.0",
            "status": "REJECTED",
            "reason": "ShareAlike (CC-BY-SA-4.0) copyleft restriction avoided for distillation artifacts.",
        },
        {
            "id": "aloobun/indic-parallel-sentences-talks",
            "license": "Tagged Apache-2.0, upstream TED Talks CC-BY-NC-ND",
            "status": "REJECTED",
            "reason": "Row inspection ('Thank you so much, Chris... Air Force Two for eight years') revealed TED Talks transcripts subject to TED CC-BY-NC-ND upstream terms.",
        },
        {
            "id": "Hemanth-thunder/english-to-gujarati-mt",
            "license": "Tagged MIT (unverified)",
            "status": "REJECTED",
            "reason": "3,067,790 rows with empty README matches Samanantar en-gu size (~3.05M, CC-BY-NC-4.0); rejected due to unverified upstream provenance.",
        },
        {
            "id": "GenVRadmin/Samvaad_Eng_Guj_Translation",
            "license": "Tagged MIT (unverified)",
            "status": "REJECTED",
            "reason": "21-byte README with no upstream source documentation; rejected due to unverified upstream provenance.",
        },
    ],
}


def fetch_hf_rows(dataset: str, split: str, offset: int, length: int, config: str = "default") -> list[dict]:
    qs = urllib.parse.urlencode(
        {"dataset": dataset, "config": config, "split": split, "offset": offset, "length": length}
    )
    url = f"https://datasets-server.huggingface.co/rows?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": "smol-gujju-teacher/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return [item["row"] for item in payload["rows"]]


def extract_xorqa_pairs(fp: str, prefix: str, exclude_gu: set[str], limit: int) -> list[dict]:
    examples = json.loads(Path(fp).read_text(encoding="utf-8"))["examples"]
    pairs = []
    seen = set(exclude_gu)
    for idx, ex in enumerate(examples):
        gu_q = (ex.get("question") or "").strip()
        en_q = (ex.get("oracle_question") or "").strip()
        if gu_q and en_q and gu_q not in seen and 4 <= len(en_q.split()) <= 24:
            seen.add(gu_q)
            pairs.append(
                {
                    "id": f"{prefix}_{idx}",
                    "gu": gu_q,
                    "en": en_q,
                    "domain": "qa_question",
                    "source": "google/IndicGenBench_xorqa_in",
                    "license": "MIT",
                }
            )
            if len(pairs) >= limit:
                break
    return pairs


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    cache_dir = Path("/tmp/hf_teacher_data_cache")
    cache_dir.mkdir(parents=True, exist_ok=True)

    # 1. Write full license audit
    audit_path = DATA_DIR / "LICENSE_AUDIT.json"
    audit_path.write_text(json.dumps(LICENSE_AUDIT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # 2. Fetch MIT Google IndicGenBench XORQA-Gu (disjoint train vs dev files!)
    xorqa_tr_fp = hf_hub_download(
        "google/IndicGenBench_xorqa_in", "xorqa_gu_train.json", repo_type="dataset", local_dir=str(cache_dir / "xorqa")
    )
    xorqa_dev_fp = hf_hub_download(
        "google/IndicGenBench_xorqa_in", "xorqa_gu_dev.json", repo_type="dataset", local_dir=str(cache_dir / "xorqa")
    )
    xorqa_train = extract_xorqa_pairs(xorqa_tr_fp, "xorqa_gu_tr", set(), limit=40)
    xorqa_eval = extract_xorqa_pairs(xorqa_dev_fp, "xorqa_gu_dev", {x["gu"] for x in xorqa_train}, limit=50)

    # 3. Fetch MIT Gujlish-Reasoning-Eval
    gujlish_fp = hf_hub_download(
        "jay2219/Gujlish-Reasoning-Eval",
        "data/raw/benchmark_v1.json",
        repo_type="dataset",
        local_dir=str(cache_dir / "gujlish"),
    )
    gujlish_raw = json.loads(Path(gujlish_fp).read_text(encoding="utf-8"))
    gujlish_pairs = [
        {
            "id": f"gujlish_{ex['test_id']}",
            "gu": ex["gujlish_prompt"].strip(),
            "en": ex["english_prompt"].strip(),
            "domain": "gujlish_codemixed",
            "source": "jay2219/Gujlish-Reasoning-Eval",
            "license": "MIT",
        }
        for ex in gujlish_raw
    ]

    # 4. Fetch CC-BY-4.0 IN22-Conv (strictly disjoint offsets: 0..160 for train vs 600..760 for held-out eval)
    in22_train_raw = fetch_hf_rows("mteb/IN22-Conv", "test", offset=0, length=100) + fetch_hf_rows(
        "mteb/IN22-Conv", "test", offset=100, length=60
    )
    in22_eval_raw = fetch_hf_rows("mteb/IN22-Conv", "test", offset=600, length=100) + fetch_hf_rows(
        "mteb/IN22-Conv", "test", offset=700, length=60
    )

    in22_train = []
    for idx, r in enumerate(in22_train_raw):
        gu = (r.get("guj_Gujr") or "").strip()
        en = (r.get("eng_Latn") or "").strip()
        if gu and en and 3 <= len(en.split()) <= 24 and len(in22_train) < 70:
            in22_train.append(
                {
                    "id": f"in22_conv_tr_{idx}",
                    "gu": gu,
                    "en": en,
                    "domain": "daily_conversation",
                    "source": "mteb/IN22-Conv (AI4Bharat CC-BY-4.0)",
                    "license": "CC-BY-4.0",
                }
            )

    train_gu_set = {x["gu"] for x in in22_train} | {x["gu"] for x in xorqa_train}
    in22_eval = []
    for idx, r in enumerate(in22_eval_raw, start=600):
        gu = (r.get("guj_Gujr") or "").strip()
        en = (r.get("eng_Latn") or "").strip()
        if gu and en and gu not in train_gu_set and 3 <= len(en.split()) <= 24 and len(in22_eval) < 50:
            in22_eval.append(
                {
                    "id": f"in22_conv_ev_{idx}",
                    "gu": gu,
                    "en": en,
                    "domain": "daily_conversation",
                    "source": "mteb/IN22-Conv (AI4Bharat CC-BY-4.0)",
                    "license": "CC-BY-4.0",
                }
            )

    conv_train = xorqa_train[:40] + gujlish_pairs[:10] + in22_train[:70]
    heldout_eval = xorqa_eval[:50] + in22_eval[:50]

    # Verify strict zero-overlap between train and heldout eval
    overlap = ({x["gu"] for x in conv_train} & {x["gu"] for x in heldout_eval}) | (
        {x["en"] for x in conv_train} & {x["en"] for x in heldout_eval}
    )
    assert not overlap, f"Train/eval overlap detected: {overlap}"

    train_path = DATA_DIR / "conv_train_gu_en.jsonl"
    eval_path = DATA_DIR / "heldout_eval_gu_en.jsonl"

    train_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in conv_train) + "\n", encoding="utf-8"
    )
    eval_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in heldout_eval) + "\n", encoding="utf-8"
    )

    print(f"Wrote {audit_path.name} ({audit_path.stat().st_size} B)")
    print(f"Wrote {train_path.name}: {len(conv_train)} rows ({train_path.stat().st_size} B)")
    print(f"Wrote {eval_path.name}: {len(heldout_eval)} rows ({eval_path.stat().st_size} B)")


if __name__ == "__main__":
    main()
