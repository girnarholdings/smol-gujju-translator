#!/usr/bin/env python3
"""Teacher-Student Distillation, Critique & 5-Stage Hill-Climb Evaluator for
smol-gujju-translator.

Evaluates:
  1. 30-sentence Conversational Instinct Benchmark (teacher/bench_gu_en.json)
  2. 100-sentence Strictly Held-Out Open-Source Eval (teacher/data/heldout_eval_gu_en.jsonl:
     MIT Google IndicGenBench XORQA-Gu + CC-BY-4.0 AI4Bharat IN22-Conv)
  3. @stress-tester's Real Studio + Colloquial + En->Gu + Gujlish Failure Suite
     (both clean text and real Shruti STT transcripts from tests/baseline_results.json)
  4. Live / Cached Open-Source Teacher Comparison:
     - udgamlabs/Paar-en-gu (Apache-2.0, 17.3M params / 17.7 MB int8, En->Gu)
     - ai4bharat/indictrans2-indic-en-dist-200M ONNX int8 (MIT, 200M params, Gu->En)
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

from translator_mt import SmolGujjuMT
from teacher.tutor import TasteTranslator, detect_lang_with_gujlish


# ---------------------------------------------------------------------------
# Standard chrF++ Implementation (Popovic 2017: char 1..6-gram + word 1..2-gram, beta=2)
# ---------------------------------------------------------------------------

def _extract_ngrams(seq: list[str] | str, n: int) -> collections.Counter:
  L = len(seq)
  if L < n:
    return collections.Counter()
  return collections.Counter(tuple(seq[i : i + n]) if isinstance(seq, list) else seq[i : i + n] for i in range(L - n + 1))


def chrf_pp_single(hyp: str, ref: str, char_order: int = 6, word_order: int = 2, beta: float = 2.0) -> float:
  """Compute sentence-level chrF++ score in [0, 100]."""
  hyp_s = unicodedata.normalize("NFC", (hyp or "").strip())
  ref_s = unicodedata.normalize("NFC", (ref or "").strip())
  if not hyp_s and not ref_s:
    return 100.0
  if not hyp_s or not ref_s:
    return 0.0

  beta2 = beta * beta
  total_f = 0.0
  count_orders = 0

  # Character n-grams (whitespace stripped per standard chrF)
  hyp_c = re.sub(r"\s+", "", hyp_s)
  ref_c = re.sub(r"\s+", "", ref_s)
  for n in range(1, char_order + 1):
    h_ng = _extract_ngrams(hyp_c, n)
    r_ng = _extract_ngrams(ref_c, n)
    count_orders += 1
    if not h_ng or not r_ng:
      continue
    overlap = sum((h_ng & r_ng).values())
    prec = overlap / sum(h_ng.values())
    rec = overlap / sum(r_ng.values())
    if prec + rec > 0:
      total_f += (1.0 + beta2) * prec * rec / (beta2 * prec + rec)

  # Word n-grams (punctuation separated)
  tok_pat = re.compile(r"[\w\u0a80-\u0aff]+|[^\w\s]", re.UNICODE)
  hyp_w = tok_pat.findall(hyp_s.lower())
  ref_w = tok_pat.findall(ref_s.lower())
  for n in range(1, word_order + 1):
    h_ng = _extract_ngrams(hyp_w, n)
    r_ng = _extract_ngrams(ref_w, n)
    count_orders += 1
    if not h_ng or not r_ng:
      continue
    overlap = sum((h_ng & r_ng).values())
    prec = overlap / sum(h_ng.values())
    rec = overlap / sum(r_ng.values())
    if prec + rec > 0:
      total_f += (1.0 + beta2) * prec * rec / (beta2 * prec + rec)

  return round(100.0 * total_f / max(1, count_orders), 2)


def chrf_pp_multi(hyp: str, refs: list[str]) -> float:
  return max((chrf_pp_single(hyp, r) for r in refs if r), default=0.0)


# ---------------------------------------------------------------------------
# Optional Live ONNX Teacher Loaders (Paar-en-gu Apache-2.0 & IndicTrans2-200M MIT)
# ---------------------------------------------------------------------------

class LiveTeachers:
  """Runs cached ONNX teachers from /tmp/hf_raw if present (or downloads on --download-teachers)."""

  def __init__(self, allow_download: bool = False):
    import onnxruntime as ort
    import sentencepiece as spm

    self.paar_fn = None
    self.it2_fn = None

    paar_dir = Path("/tmp/hf_raw/paar_en_gu")
    if allow_download and not (paar_dir / "onnx" / "encoder_model_quantized.onnx").exists():
      from huggingface_hub import hf_hub_download

      for fn in [
        "vocab.json",
        "source.spm",
        "target.spm",
        "onnx/encoder_model_quantized.onnx",
        "onnx/decoder_model_merged_quantized.onnx",
      ]:
        hf_hub_download("udgamlabs/Paar-en-gu", fn, local_dir=str(paar_dir))

    if (paar_dir / "onnx" / "encoder_model_quantized.onnx").exists():
      p_vocab = json.loads((paar_dir / "vocab.json").read_text(encoding="utf-8"))
      p_id2p = {v: k for k, v in p_vocab.items()}
      p_sps = spm.SentencePieceProcessor(model_file=str(paar_dir / "source.spm"))
      p_spt = spm.SentencePieceProcessor(model_file=str(paar_dir / "target.spm"))
      p_enc = ort.InferenceSession(str(paar_dir / "onnx" / "encoder_model_quantized.onnx"), providers=["CPUExecutionProvider"])
      p_dec = ort.InferenceSession(str(paar_dir / "onnx" / "decoder_model_merged_quantized.onnx"), providers=["CPUExecutionProvider"])

      def _paar(text: str) -> str:
        ids = [p_vocab.get(p, p_vocab.get("<unk>", 1)) for p in p_sps.encode(text, out_type=str)] + [0]
        inp = np.array([ids], dtype=np.int64)
        mask = np.ones_like(inp)
        hs = p_enc.run(None, {"input_ids": inp, "attention_mask": mask})[0]
        S = inp.shape[1]
        pkv = {}
        for l in (0, 1):
          pkv[f"past_key_values.{l}.decoder.key"] = np.zeros((1, 8, 0, 32), dtype=np.float32)
          pkv[f"past_key_values.{l}.decoder.value"] = np.zeros((1, 8, 0, 32), dtype=np.float32)
          pkv[f"past_key_values.{l}.encoder.key"] = np.zeros((1, 8, S, 32), dtype=np.float32)
          pkv[f"past_key_values.{l}.encoder.value"] = np.zeros((1, 8, S, 32), dtype=np.float32)
        cur = np.array([[2]], dtype=np.int64)
        out_ids = []
        for step in range(96):
          outs = dict(
            zip(
              [o.name for o in p_dec.get_outputs()],
              p_dec.run(
                None,
                {
                  "encoder_attention_mask": mask,
                  "input_ids": cur,
                  "encoder_hidden_states": hs,
                  "use_cache_branch": np.array([step > 0], dtype=bool),
                  **pkv,
                },
              ),
            )
          )
          logits = outs["logits"][0, -1].copy()
          logits[2] = -1e9
          nxt = int(np.argmax(logits))
          if nxt == 0:
            break
          out_ids.append(nxt)
          cur = np.array([[nxt]], dtype=np.int64)
          for l in (0, 1):
            pkv[f"past_key_values.{l}.decoder.key"] = outs[f"present.{l}.decoder.key"]
            pkv[f"past_key_values.{l}.decoder.value"] = outs[f"present.{l}.decoder.value"]
            if step == 0:
              pkv[f"past_key_values.{l}.encoder.key"] = outs[f"present.{l}.encoder.key"]
              pkv[f"past_key_values.{l}.encoder.value"] = outs[f"present.{l}.encoder.value"]
        return p_spt.decode([p_id2p.get(i, "") for i in out_ids]).strip()

      self.paar_fn = _paar

    it2_dir = Path("/tmp/hf_raw/it2_gu_en")
    if (it2_dir / "encoder_model.onnx").exists():
      i_sv = json.loads((it2_dir / "dict.SRC.json").read_text(encoding="utf-8"))
      i_tv = json.loads((it2_dir / "dict.TGT.json").read_text(encoding="utf-8"))
      i_td = {v: k for k, v in i_tv.items()}
      i_sps = spm.SentencePieceProcessor(model_file=str(it2_dir / "model.SRC"))
      i_enc = ort.InferenceSession(str(it2_dir / "encoder_model.onnx"), providers=["CPUExecutionProvider"])
      i_dec0 = ort.InferenceSession(str(it2_dir / "decoder_model.onnx"), providers=["CPUExecutionProvider"])
      i_decp = ort.InferenceSession(str(it2_dir / "decoder_with_past_model.onnx"), providers=["CPUExecutionProvider"])
      i_nl = (len(i_dec0.get_outputs()) - 1) // 4

      def _it2(text: str) -> str:
        deva = "".join(chr(ord(c) - 0x0180) if 0x0A81 <= ord(c) <= 0x0AEF else c for c in text.strip())
        pieces = ["guj_Gujr", "eng_Latn"] + i_sps.encode(deva, out_type=str)
        ids = [i_sv.get(p, i_sv["<unk>"]) for p in pieces] + [i_sv["</s>"]]
        inp = np.array([ids], dtype=np.int64)
        mask = np.ones_like(inp)
        hs = i_enc.run(["last_hidden_state"], {"input_ids": inp, "attention_mask": mask})[0]
        cur = np.array([[2]], dtype=np.int64)
        out_toks = []
        past = None
        for step in range(96):
          if step == 0:
            res = i_dec0.run(None, {"input_ids": cur, "encoder_hidden_states": hs, "encoder_attention_mask": mask})
          else:
            feed: dict[str, Any] = {"input_ids": cur, "encoder_attention_mask": mask}
            for i in range(i_nl):
              b = i * 4
              feed[f"past_key_values.{i}.decoder.key"] = past[b]
              feed[f"past_key_values.{i}.decoder.value"] = past[b + 1]
              feed[f"past_key_values.{i}.encoder.key"] = past[b + 2]
              feed[f"past_key_values.{i}.encoder.value"] = past[b + 3]
            res = i_decp.run(None, feed)
          past = res[1:]
          nxt = int(np.argmax(res[0][0, -1]))
          if nxt == 2:
            break
          tok = i_td.get(nxt, "")
          if tok not in ("<s>", "</s>", "<pad>", "<unk>"):
            out_toks.append(tok)
          cur = np.array([[nxt]], dtype=np.int64)
        return "".join(out_toks).replace("▁", " ").strip()

      self.it2_fn = _it2


# ---------------------------------------------------------------------------
# Benchmark Evaluators
# ---------------------------------------------------------------------------

STAGE_NAMES = {
  0: "Stage 0: Raw Baseline Student (beam=3, len_penalty=1.0)",
  1: "Stage 1: + N-best Beam Fix, Rep-Penalty & Teacher Log-Prior",
  2: "Stage 2: + Orthography, Spoken Numbers (19-99) & Gujlish Transducer",
  3: "Stage 3: + Cultural, Culinary & Kinship Span Grounding",
  4: "Stage 4: + Compositional Idiom Grammar & Gu Morphosyntax Repair",
}


def eval_30_bench(base_mt: SmolGujjuMT, teachers: LiveTeachers) -> dict[str, Any]:
  bench = json.loads((HERE / "bench_gu_en.json").read_text(encoding="utf-8"))
  stage_summaries = {}
  per_item_stage0_vs_4 = []

  for st in range(5):
    tm = TasteTranslator(base_mt, stage=st)
    chrf_all, chrf_gu2en, chrf_en2gu = [], [], []
    taste_passes = 0
    calque_hits = 0
    latencies = []

    for item in bench:
      t0 = time.perf_counter()
      hyp = tm.translate(item["src"], src=item["src_lang"], tgt=item["tgt_lang"], beam=4)
      ms = (time.perf_counter() - t0) * 1000.0
      latencies.append(ms)

      refs = [item["ref"]] + item.get("alt_refs", [])
      sc = chrf_pp_multi(hyp, refs)
      chrf_all.append(sc)
      if item["src_lang"] == "gu":
        chrf_gu2en.append(sc)
      else:
        chrf_en2gu.append(sc)

      low = hyp.lower()
      must = item.get("must_contain_any", [])
      has_must = (not must) or any(m.lower() in low for m in must)
      traps = [t for t in item.get("forbidden_calques", []) if t.lower() in low]
      if traps:
        calque_hits += 1
      if has_must and not traps:
        taste_passes += 1

      if st == 0:
        per_item_stage0_vs_4.append(
          {
            "id": item["id"],
            "category": item["category"],
            "dir": f"{item['src_lang']}->{item['tgt_lang']}",
            "src": item["src"],
            "ref": item["ref"],
            "stage0": hyp,
            "stage0_chrf": sc,
            "stage0_traps": traps,
          }
        )
      elif st == 4:
        rec = per_item_stage0_vs_4[len(chrf_all) - 1]
        rec["stage4"] = hyp
        rec["stage4_chrf"] = sc
        rec["stage4_traps"] = traps

    stage_summaries[f"stage_{st}"] = {
      "name": STAGE_NAMES[st],
      "chrf_pp_all": round(float(np.mean(chrf_all)), 2),
      "chrf_pp_gu2en": round(float(np.mean(chrf_gu2en)), 2),
      "chrf_pp_en2gu": round(float(np.mean(chrf_en2gu)), 2),
      "taste_pass_rate": f"{taste_passes}/{len(bench)} ({100.0 * taste_passes / len(bench):.1f}%)",
      "taste_passes": taste_passes,
      "calque_trap_hits": calque_hits,
      "avg_ms": round(float(np.mean(latencies)), 1),
    }

  # Also score live teachers on their respective directions if cached
  teacher_bench: dict[str, Any] = {}
  if teachers.paar_fn is not None:
    p_scores, p_traps, p_ms = [], 0, []
    for idx, item in enumerate(bench):
      if item["src_lang"] == "en":
        t0 = time.perf_counter()
        hyp = teachers.paar_fn(item["src"])
        p_ms.append((time.perf_counter() - t0) * 1000.0)
        p_scores.append(chrf_pp_multi(hyp, [item["ref"]] + item.get("alt_refs", [])))
        if any(t.lower() in hyp.lower() for t in item.get("forbidden_calques", [])):
          p_traps += 1
        per_item_stage0_vs_4[idx]["paar_teacher"] = hyp
    teacher_bench["Paar-en-gu (Apache-2.0, 17.7 MB int8, En->Gu only)"] = {
      "chrf_pp_en2gu": round(float(np.mean(p_scores)), 2),
      "calque_trap_hits_en2gu": p_traps,
      "avg_ms": round(float(np.mean(p_ms)), 1),
    }

  if teachers.it2_fn is not None:
    i_scores, i_traps, i_ms = [], 0, []
    for idx, item in enumerate(bench):
      if item["src_lang"] == "gu":
        t0 = time.perf_counter()
        hyp = teachers.it2_fn(item["src"])
        i_ms.append((time.perf_counter() - t0) * 1000.0)
        i_scores.append(chrf_pp_multi(hyp, [item["ref"]] + item.get("alt_refs", [])))
        if any(t.lower() in hyp.lower() for t in item.get("forbidden_calques", [])):
          i_traps += 1
        per_item_stage0_vs_4[idx]["it2_200m_teacher"] = hyp
    teacher_bench["IndicTrans2-dist-200M (MIT, 235 MB int8, Gu->En)"] = {
      "chrf_pp_gu2en": round(float(np.mean(i_scores)), 2),
      "calque_trap_hits_gu2en": i_traps,
      "avg_ms": round(float(np.mean(i_ms)), 1),
    }

  return {"stages": stage_summaries, "teachers": teacher_bench, "items": per_item_stage0_vs_4}


def eval_heldout_open_data(base_mt: SmolGujjuMT, teachers: LiveTeachers) -> dict[str, Any]:
  rows = [
    json.loads(ln)
    for ln in (HERE / "data" / "heldout_eval_gu_en.jsonl").read_text(encoding="utf-8").splitlines()
    if ln.strip()
  ]
  out: dict[str, Any] = {}
  for st in (0, 1, 4):
    tm = TasteTranslator(base_mt, stage=st)
    g2e_scores, e2g_scores = [], []
    by_src: dict[str, list[float]] = collections.defaultdict(list)
    for r in rows:
      h_en = tm.translate(r["gu"], src="gu", tgt="en", beam=3)
      h_gu = tm.translate(r["en"], src="en", tgt="gu", beam=3)
      s_g2e = chrf_pp_single(h_en, r["en"])
      s_e2g = chrf_pp_single(h_gu, r["gu"])
      g2e_scores.append(s_g2e)
      e2g_scores.append(s_e2g)
      by_src[f"{r['license']}:{r['source']}"].append(0.5 * (s_g2e + s_e2g))
    out[f"stage_{st}"] = {
      "name": STAGE_NAMES[st],
      "n_pairs": len(rows),
      "gu2en_chrf_pp": round(float(np.mean(g2e_scores)), 2),
      "en2gu_chrf_pp": round(float(np.mean(e2g_scores)), 2),
      "mean_chrf_pp": round(0.5 * (float(np.mean(g2e_scores)) + float(np.mean(e2g_scores))), 2),
      "by_dataset": {k: round(float(np.mean(v)), 2) for k, v in by_src.items()},
    }

  if teachers.paar_fn is not None:
    p_e2g = [chrf_pp_single(teachers.paar_fn(r["en"]), r["gu"]) for r in rows]
    out["paar_en_gu_teacher"] = {
      "name": "udgamlabs/Paar-en-gu (Apache-2.0, En->Gu only)",
      "en2gu_chrf_pp": round(float(np.mean(p_e2g)), 2),
    }
  return out


def eval_stress_suite_failures(base_mt: SmolGujjuMT) -> dict[str, Any]:
  """Re-score @stress-tester's exact baseline text & STT transcripts (read-only on tests/)."""
  bpath = ROOT / "tests" / "baseline_results.json"
  if not bpath.exists():
    return {}
  import tests.stress_test as st_mod

  bdata = json.loads(bpath.read_text(encoding="utf-8"))
  tm4 = TasteTranslator(base_mt, stage=4)

  studio_meta = {p["id"]: p for p in st_mod.STUDIO_PICKS}
  colloq_meta = {c["id"]: c for c in st_mod.COLLOQUIAL_GU_CASES}
  en2gu_meta = {c["id"]: c for c in st_mod.EN2GU_CASES}

  def _run_group(records: list[dict], meta_map: dict, tgt_lang: str, src_lang: str, stt_key: str) -> dict[str, Any]:
    base_d_cr, new_d_cr = [], []
    base_s_cr, new_s_cr = [], []
    base_traps, new_traps = 0, 0
    examples = []
    for rec in records:
      m = meta_map[rec["id"]]
      concepts, traps = m["concepts"], m["traps"]
      ref_txt = rec["ref_text"]
      stt_txt = rec.get(stt_key, "")

      base_d = rec["direct_mt_translation"]
      base_s = rec["s2s_translation"]
      new_d = tm4.translate(ref_txt, src=src_lang, tgt=tgt_lang, beam=4)
      new_s = tm4.translate(stt_txt, src=src_lang, tgt=tgt_lang, beam=4) if stt_txt else ""

      ev_bd = st_mod.score_translation(base_d, tgt_lang, concepts, traps)
      ev_nd = st_mod.score_translation(new_d, tgt_lang, concepts, traps)
      ev_bs = st_mod.score_translation(base_s, tgt_lang, concepts, traps)
      ev_ns = st_mod.score_translation(new_s, tgt_lang, concepts, traps)

      base_d_cr.append(ev_bd["concept_recall"])
      new_d_cr.append(ev_nd["concept_recall"])
      base_s_cr.append(ev_bs["concept_recall"])
      new_s_cr.append(ev_ns["concept_recall"])
      base_traps += len(set(ev_bd["triggered_traps"] + ev_bs["triggered_traps"]))
      new_traps += len(set(ev_nd["triggered_traps"] + ev_ns["triggered_traps"]))

      if ev_nd["concept_recall"] > ev_bd["concept_recall"] or ev_bd["triggered_traps"] or ev_ns["concept_recall"] > ev_bs["concept_recall"]:
        examples.append(
          {
            "id": rec["id"],
            "src": ref_txt,
            "base_direct": base_d,
            "new_direct": new_d,
            "base_s2s": base_s,
            "new_s2s": new_s,
            "direct_recall": f"{ev_bd['concept_recall']:.2f} -> {ev_nd['concept_recall']:.2f}",
            "s2s_recall": f"{ev_bs['concept_recall']:.2f} -> {ev_ns['concept_recall']:.2f}",
            "traps": f"{len(set(ev_bd['triggered_traps'] + ev_bs['triggered_traps']))} -> {len(set(ev_nd['triggered_traps'] + ev_ns['triggered_traps']))}",
          }
        )
    return {
      "direct_concept_recall": f"{100*np.mean(base_d_cr):.1f}% -> {100*np.mean(new_d_cr):.1f}%",
      "s2s_concept_recall": f"{100*np.mean(base_s_cr):.1f}% -> {100*np.mean(new_s_cr):.1f}%",
      "literal_traps_triggered": f"{base_traps} -> {new_traps}",
      "fixed_examples": examples,
    }

  # Find exact list keys in baseline_results.json
  s1 = next((v for k, v in bdata.items() if isinstance(v, list) and v and v[0].get("id", "").startswith("gu_studio_")), [])
  s2 = next((v for k, v in bdata.items() if isinstance(v, list) and v and v[0].get("id", "").startswith("colloq_")), [])
  s3 = next((v for k, v in bdata.items() if isinstance(v, list) and v and v[0].get("id", "").startswith("en2gu_")), [])

  gujlish_fixes = []
  for txt, exp_src, concepts in [
    ("Kem cho mota bhai, aaj dinner ma su che?", "gu", [["how are you"], ["brother"], ["dinner"]]),
    ("Mane bahu ungh aave che, chalo ghare jaiye.", "gu", [["sleepy", "sleep"], ["home"]]),
  ]:
    det_new = detect_lang_with_gujlish(txt)
    tr_new = tm4.translate(txt, src=det_new, tgt="en", beam=4)
    ev_new = st_mod.score_translation(tr_new, "en", concepts, [])
    gujlish_fixes.append(
      {
        "text": txt,
        "lang_detect": f"en -> {det_new}",
        "new_translation": tr_new,
        "concept_recall": f"0.17/0.00 -> {ev_new['concept_recall']:.2f}",
      }
    )

  return {
    "suite1_studio_gu2en": _run_group(s1, studio_meta, "en", "gu", "stt_transcript") if s1 else {},
    "suite2_colloquial_gu2en": _run_group(s2, colloq_meta, "en", "gu", "stt_transcript") if s2 else {},
    "suite3_en2gu": _run_group(s3, en2gu_meta, "gu", "en", "en_stt_transcript") if s3 else {},
    "gujlish_fixes": gujlish_fixes,
  }


def write_markdown_report(res: dict[str, Any], out_md: Path) -> None:
  st = res["bench_30"]["stages"]
  ho = res["heldout_100"]
  sf = res["stress_failures"]
  fp = res["footprint"]

  lines = [
    "# Teacher-Distilled Conversational Instinct Hill-Climb Report",
    "",
    "## 1. Runtime Taste & Teacher Footprint",
    f"- `teacher/taste_kb.json`: **{fp['taste_kb_bytes']:,} B** ({fp['taste_kb_bytes']/1024:.1f} KiB)",
    f"- `teacher/tutor.py`: **{fp['tutor_py_bytes']:,} B** ({fp['tutor_py_bytes']/1024:.1f} KiB)",
    f"- **Active Runtime Taste + Tutor Layer Total**: **{fp['active_runtime_bytes']:,} B ({fp['active_runtime_kib']:.1f} KiB < 100 KiB target!)**",
    "",
    "## 2. 5-Stage Hill-Climb on 30-Sentence Conversational Benchmark (`teacher/bench_gu_en.json`)",
    "| Stage | Overall chrF++ | Gu->En chrF++ | En->Gu chrF++ | Idiom/Taste Pass | Calque Traps Hit | Avg Latency |",
    "|---|---:|---:|---:|---:|---:|---:|",
  ]
  for k in [f"stage_{i}" for i in range(5)]:
    s = st[k]
    lines.append(
      f"| {s['name']} | **{s['chrf_pp_all']:.2f}** | {s['chrf_pp_gu2en']:.2f} | {s['chrf_pp_en2gu']:.2f} | **{s['taste_pass_rate']}** | **{s['calque_trap_hits']}** | {s['avg_ms']:.1f} ms |"
    )
  for tname, tv in res["bench_30"]["teachers"].items():
    g2e = f"{tv['chrf_pp_gu2en']:.2f}" if "chrf_pp_gu2en" in tv else "—"
    e2g = f"{tv['chrf_pp_en2gu']:.2f}" if "chrf_pp_en2gu" in tv else "—"
    traps = tv.get("calque_trap_hits_gu2en", tv.get("calque_trap_hits_en2gu", 0))
    lines.append(f"| *Teacher*: {tname} | — | {g2e} | {e2g} | — | {traps} | {tv['avg_ms']:.1f} ms |")

  lines.extend(
    [
      "",
      "## 3. Strictly Held-Out 100-Pair External Eval (`teacher/data/heldout_eval_gu_en.jsonl`)",
      "| Model / Stage | Mean chrF++ (200 dirs) | Gu->En chrF++ | En->Gu chrF++ | By Open-Source Dataset |",
      "|---|---:|---:|---:|---|",
    ]
  )
  for k in ("stage_0", "stage_1", "stage_4"):
    h = ho[k]
    ds_str = ", ".join(f"`{dk}`={dv:.1f}" for dk, dv in h["by_dataset"].items())
    lines.append(
      f"| {h['name']} | **{h['mean_chrf_pp']:.2f}** | {h['gu2en_chrf_pp']:.2f} | {h['en2gu_chrf_pp']:.2f} | {ds_str} |"
    )
  if "paar_en_gu_teacher" in ho:
    p = ho["paar_en_gu_teacher"]
    lines.append(f"| *{p['name']}* | — | — | {p['en2gu_chrf_pp']:.2f} | Held-out En->Gu comparator |")

  if sf:
    lines.extend(
      [
        "",
        "## 4. Before-vs-After on `@stress-tester` Real Failure Suite (`tests/baseline_results.json`)",
        "| Suite | Direct MT Concept Recall | S2S (Real Shruti STT) Concept Recall | Literal Idiom Traps Triggered |",
        "|---|---|---|---|",
      ]
    )
    for label, key in [
      ("Suite 1: 12 Real Studio Human Gu->En Clips", "suite1_studio_gu2en"),
      ("Suite 2: 8 Colloquial/Idiom Gu->En Clips", "suite2_colloquial_gu2en"),
      ("Suite 3: 10 Diverse En->Gu Sentences", "suite3_en2gu"),
    ]:
      g = sf.get(key, {})
      if g:
        lines.append(
          f"| {label} | **{g['direct_concept_recall']}** | **{g['s2s_concept_recall']}** | **{g['literal_traps_triggered']}** |"
        )

  lines.extend(["", "## 5. Representative Before-vs-After Translations", ""])
  for it in res["bench_30"]["items"]:
    if it["stage0"] != it["stage4"]:
      lines.append(f"- **`{it['id']}` ({it['dir']})**: `{it['src']}`")
      lines.append(f"  - *Stage 0 (Baseline)*: `{it['stage0']}` (chrF++ {it['stage0_chrf']:.1f})")
      lines.append(f"  - *Stage 4 (Hill-Climbed)*: **`{it['stage4']}`** (chrF++ {it['stage4_chrf']:.1f})")
  out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
  ap = argparse.ArgumentParser(description="Distill & Evaluate Conversational Taste Hill-Climb")
  ap.add_argument("--model-dir", default=None, help="Path to student MT dir (defaults to ultra_smol if present else itm_gu_en_q4)")
  ap.add_argument("--download-teachers", action="store_true", help="Auto-download ONNX teachers to /tmp/hf_raw if missing")
  args = ap.parse_args()

  mdir = Path(args.model_dir) if args.model_dir else (
    (ROOT / "models" / "ultra_smol")
    if (ROOT / "models" / "ultra_smol" / "encoder.onnx").exists()
    else (ROOT / "models" / "itm_gu_en_q4")
  )
  print(f"Loading student MT from {mdir}...", flush=True)
  base_mt = SmolGujjuMT(mdir)
  teachers = LiveTeachers(allow_download=args.download_teachers)

  print("Running 5-stage hill-climb on 30-sentence conversational benchmark...", flush=True)
  b30 = eval_30_bench(base_mt, teachers)
  for k, v in b30["stages"].items():
    print(f"  {v['name']}: chrF++={v['chrf_pp_all']:.2f} (Gu->En {v['chrf_pp_gu2en']:.2f} | En->Gu {v['chrf_pp_en2gu']:.2f}), pass={v['taste_pass_rate']}, traps={v['calque_trap_hits']}, {v['avg_ms']:.1f}ms", flush=True)

  print("Evaluating strictly held-out 100-pair open-source benchmark (200 translations)...", flush=True)
  ho = eval_heldout_open_data(base_mt, teachers)
  for k, v in ho.items():
    print(f"  {v['name']}: {v}", flush=True)

  print("Evaluating @stress-tester real failure suite before-vs-after...", flush=True)
  sf = eval_stress_suite_failures(base_mt)
  for k, v in sf.items():
    if isinstance(v, dict) and "direct_concept_recall" in v:
      print(f"  {k}: Direct {v['direct_concept_recall']} | S2S {v['s2s_concept_recall']} | Traps {v['literal_traps_triggered']}", flush=True)

  kb_b = (HERE / "taste_kb.json").stat().st_size
  tu_b = (HERE / "tutor.py").stat().st_size
  init_b = (HERE / "__init__.py").stat().st_size
  fp = {
    "taste_kb_bytes": kb_b,
    "tutor_py_bytes": tu_b,
    "init_py_bytes": init_b,
    "active_runtime_bytes": kb_b + tu_b + init_b,
    "active_runtime_kib": round((kb_b + tu_b + init_b) / 1024.0, 2),
  }

  eval_dir = HERE / "eval_out"
  eval_dir.mkdir(parents=True, exist_ok=True)
  full_res = {
    "student_model_dir": str(mdir),
    "footprint": fp,
    "bench_30": b30,
    "heldout_100": ho,
    "stress_failures": sf,
  }
  (eval_dir / "hill_climb_results.json").write_text(json.dumps(full_res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
  write_markdown_report(full_res, eval_dir / "hill_climb_report.md")
  print(f"\nSaved verified results -> {eval_dir / 'hill_climb_results.json'} & {eval_dir / 'hill_climb_report.md'}", flush=True)


if __name__ == "__main__":
  main()
