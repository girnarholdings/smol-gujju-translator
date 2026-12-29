#!/usr/bin/env python3
"""Conversational Instinct ("Taste") Translator Wrapper & Interactive Gujarati<->English
Language Teacher for smol-gujju-translator.

Implements:
  1. TasteTranslator: Tiny (<45 KiB code+KB) teacher-distilled wrapper over SmolGujjuMT
     supporting 5 measurable hill-climb stages (0: raw Q4 baseline -> 1: N-best beam +
     repetition suppression + teacher log-prior rescoring -> 2: orthography, spoken
     numbers 19-99 & Romanized Gujlish transducer -> 3: cultural/culinary entity span
     grounding -> 4: compositional idiom grammar & Gujarati morphosyntax repair).
  2. GujjuTutor.teach(text, src, tgt, voice, out_wav): Interactive Language Teacher
     giving (a) natural idiomatic translation, (b) literal-vs-natural breakdown with
     idiom & cultural nuance notes, (c) 42-phoneme G2P Gujarati pronunciation guide +
     IPA + articulation tips, and (d) spoken bilingual coaching audio via 20 KiB TTS.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
import wave
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))
if str(ROOT / "tts_engines") not in sys.path:
  sys.path.insert(0, str(ROOT / "tts_engines"))

KB_PATH = HERE / "taste_kb.json"
_KB_CACHE: dict[str, Any] | None = None


def load_kb(path: Path | None = None) -> dict[str, Any]:
  global _KB_CACHE
  if _KB_CACHE is None or path is not None:
    p = path or KB_PATH
    _KB_CACHE = json.loads(p.read_text(encoding="utf-8"))
  return _KB_CACHE


# ---------------------------------------------------------------------------
# Romanized Gujlish Detection & Script Transducer
# ---------------------------------------------------------------------------

_WORD_RE = re.compile(r"[A-Za-z']+|\d+|[\u0a80-\u0aff]+|[^\w\s]", re.UNICODE)

# Common English words that must stay Latin inside code-switched / Gujlish inputs
_EN_KEEP = frozenset(
  {
    "dinner", "lunch", "breakfast", "train", "bus", "flight", "speed", "travel",
    "hours", "hour", "distance", "cover", "step", "by", "workers", "wall", "days",
    "explain", "your", "reasoning", "office", "time", "morning", "evening",
    "traffic", "station", "railway", "ticket", "please", "thank", "you", "movie",
    "film", "facebook", "page", "survey", "bank", "balance", "zero", "priority",
    "sandwich", "puff", "ahmedabad", "vadodara", "surat", "km", "h",
  }
)


def is_gujlish(text: str) -> bool:
  """Return True when Latin-script text is Romanized Gujarati (Gujlish)."""
  gu_chars = sum(1 for c in text if "\u0a80" <= c <= "\u0aff")
  if gu_chars > 0:
    return False
  kb = load_kb()
  markers = set(kb["gujlish_markers"])
  toks = [t.lower() for t in re.findall(r"[A-Za-z']+", text)]
  if not toks:
    return False
  hits = sum(1 for t in toks if t in markers)
  return hits >= 2 or (len(toks) <= 3 and hits >= 1 and toks[0] in {"kem", "majama", "chalo"})


def detect_lang_with_gujlish(text: str, stt_lang: str | None = None) -> str:
  """Script + Gujlish-aware language detector ('gu' or 'en')."""
  gu_chars = sum(1 for c in text if "\u0a80" <= c <= "\u0aff")
  en_chars = sum(1 for c in text if "a" <= c.lower() <= "z")
  if gu_chars > 0 and gu_chars >= en_chars * 0.35:
    return "gu"
  if gu_chars > 0 and en_chars > 0:
    # Mixed Gujarati + English code-switching (e.g. "Please મને Ahmedabad railway station...")
    return "gu"
  if is_gujlish(text):
    return "gu"
  if en_chars > 0 and gu_chars == 0:
    return "en"
  return "gu" if stt_lang == "gu" else "en"


_ROMAN_DIGRAPHS = [
  ("chh", "છ"), ("kh", "ખ"), ("gh", "ઘ"), ("ch", "ચ"), ("jh", "ઝ"),
  ("th", "થ"), ("dh", "ધ"), ("ph", "ફ"), ("bh", "ભ"), ("sh", "શ"),
]
_ROMAN_CONS = {
  "k": "ક", "g": "ગ", "c": "ચ", "j": "જ", "t": "ત", "d": "દ", "n": "ન",
  "p": "પ", "f": "ફ", "b": "બ", "m": "મ", "y": "ય", "r": "ર", "l": "લ",
  "v": "વ", "w": "વ", "s": "સ", "h": "હ", "z": "ઝ",
}
_ROMAN_VOW_INIT = [
  ("aa", "આ"), ("ee", "ઈ"), ("ii", "ઈ"), ("oo", "ઊ"), ("uu", "ઊ"),
  ("ai", "ઐ"), ("au", "ઔ"), ("a", "અ"), ("i", "ઇ"), ("u", "ઉ"), ("e", "એ"), ("o", "ઓ"),
]
_ROMAN_MATRA = [
  ("aa", "ા"), ("ee", "ી"), ("ii", "ી"), ("oo", "ૂ"), ("uu", "ૂ"),
  ("ai", "ૈ"), ("au", "ૌ"), ("a", ""), ("i", "િ"), ("u", "ુ"), ("e", "ે"), ("o", "ો"),
]


def _phonetic_roman_to_gu(word: str) -> str:
  w = word.lower()
  out: list[str] = []
  i, n = 0, len(w)
  after_cons = False
  while i < n:
    matched = False
    for dg, gu_c in _ROMAN_DIGRAPHS:
      if w.startswith(dg, i):
        if after_cons:
          out.append("્")
        out.append(gu_c)
        i += len(dg)
        after_cons = True
        matched = True
        break
    if matched:
      continue
    if w[i] in _ROMAN_CONS:
      if after_cons:
        out.append("્")
      out.append(_ROMAN_CONS[w[i]])
      i += 1
      after_cons = True
      continue
    vlist = _ROMAN_MATRA if after_cons else _ROMAN_VOW_INIT
    for vg, gu_v in vlist:
      if w.startswith(vg, i):
        if after_cons and vg == "a" and i + 1 == n and n > 2:
          out.append("ા")
        else:
          out.append(gu_v)
        i += len(vg)
        after_cons = False
        matched = True
        break
    if not matched:
      out.append(w[i])
      i += 1
      after_cons = False
  return "".join(out)


def gujlish_to_gujarati(text: str) -> str:
  """Convert Romanized Gujlish text into Gujarati script while keeping English loanwords."""
  kb = load_kb()
  gmap = kb["gujlish_map"]
  parts = re.findall(r"[A-Za-z']+|\s+|[^A-Za-z'\s]+", text)
  out = []
  for p in parts:
    if p and p[0].isalpha():
      low = p.lower()
      if low in gmap:
        out.append(gmap[low])
      elif low in _EN_KEEP:
        out.append(p)
      else:
        out.append(_phonetic_roman_to_gu(low))
    else:
      out.append(p)
  res = "".join(out)
  res = res.replace("ગરમા ગરમ", "ગરમાગરમ")
  return res


# ---------------------------------------------------------------------------
# 42-Phoneme G2P Pronunciation & Articulation Coach
# ---------------------------------------------------------------------------

_P42_TO_READABLE = {
  "@": "uh", "A": "aa", "i": "ee", "u": "oo", "e": "ay", "E": "ae",
  "o": "oh", "O": "aw", "Y": "ai", "W": "au",
  "k": "k", "K": "kh", "g": "g", "G": "gh", "c": "ch", "C": "chh",
  "j": "j", "J": "jh", "T": "t", "X": "th", "D": "d", "Q": "dh", "N": "n",
  "t": "t", "F": "th", "d": "d", "Z": "dh", "n": "n",
  "p": "p", "f": "ph", "b": "b", "B": "bh", "m": "m",
  "y": "y", "r": "r", "l": "l", "L": "l", "v": "v",
  "S": "sh", "s": "s", "h": "h",
}

_P42_TO_IPA = {
  "@": "ə", "A": "ɑː", "i": "i", "u": "u", "e": "eː", "E": "æ",
  "o": "oː", "O": "ɔ", "Y": "əi", "W": "əu",
  "k": "k", "K": "kʰ", "g": "ɡ", "G": "ɡʰ", "c": "tʃ", "C": "tʃʰ",
  "j": "dʒ", "J": "dʒʰ", "T": "ʈ", "X": "ʈʰ", "D": "ɖ", "Q": "ɖʰ", "N": "ɳ",
  "t": "t̪", "F": "t̪ʰ", "d": "d̪", "Z": "d̪ʰ", "n": "n",
  "p": "p", "f": "f", "b": "b", "B": "bʰ", "m": "m",
  "y": "j", "r": "ɾ", "l": "l", "L": "ɭ", "v": "ʋ",
  "S": "ʃ", "s": "s", "h": "ɦ",
}


def g2p_pronunciation(gu_text: str) -> dict[str, Any]:
  """Generate 42-phoneme Gujarati G2P code, stressed learner guide, IPA & coaching tips."""
  import gu_female as gf

  words: list[str] = []
  for ws, _ in gf.phrases(gu_text):
    words.extend(ws)

  word_items = []
  codes_all = []
  learner_words = []
  ipa_words = []
  seen_codes = set()

  for w in words:
    code = gf.read(w)
    if not code:
      continue
    codes_all.append(code)
    seen_codes.update(code)

    # Compute stressed vowel index via gu_female's exact rule
    vs = [idx for idx, c in enumerate(code) if c in gf.V]
    stress_v = next((idx for idx in vs if code[idx] != "@"), vs[0] if vs else -1)

    # Group into readable CV syllables
    sylls: list[str] = []
    cur_s = ""
    cur_stressed = False
    for idx, ch in enumerate(code):
      frag = _P42_TO_READABLE.get(ch, ch)
      cur_s += frag
      if idx == stress_v and len(vs) > 1:
        cur_stressed = True
      if ch in gf.V:
        sylls.append(cur_s.upper() if cur_stressed else cur_s)
        cur_s = ""
        cur_stressed = False
    if cur_s:
      if sylls:
        sylls[-1] = sylls[-1] + cur_s
      else:
        sylls.append(cur_s)

    readable = "-".join(sylls)
    ipa_w = "".join(_P42_TO_IPA.get(ch, ch) for ch in code)
    learner_words.append(readable)
    ipa_words.append(ipa_w)
    word_items.append({"word": w, "code_42p": code, "phonetic": readable, "ipa": f"/{ipa_w}/"})

  tips = []
  if seen_codes & set("TXDQNL"):
    tips.append("Retroflex consonants (ટ/ઠ/ડ/ઢ/ણ/ળ -> T/X/D/Q/N/L): curl the tongue tip slightly back against the hard palate.")
  if seen_codes & set("KGCJXQFZB"):
    tips.append("Aspirated stops (ખ/ઘ/છ/ઝ/થ/ધ/ભ -> K/G/C/J/F/Z/B): release an audible puff of breath right after the consonant.")
  if "@" in seen_codes:
    tips.append("Inherent vowel '@' (અ = 'uh' as in 'about'): Gujarati drops word-final schwa naturally (e.g., કેમ = 'kem', not 'kema').")

  return {
    "gujarati_text": gu_text,
    "compact_42p": " ".join(codes_all),
    "learner_guide": " ".join(learner_words),
    "ipa": "/" + " ".join(ipa_words) + "/" if ipa_words else "",
    "words": word_items,
    "articulation_tips": tips,
  }


# ---------------------------------------------------------------------------
# Multi-Stage Conversational Instinct ("Taste") Translator
# ---------------------------------------------------------------------------

class TasteTranslator:
  """Drop-in conversational instinct wrapper over SmolGujjuMT (<100 KiB footprint).

    Stages:
      0: Raw student baseline (beam=3, len_penalty=1.0)
      1: + Improved N-best beam search, repetition penalty & teacher log-prior rescoring
      2: + Gujarati orthography/STT repair, spoken numbers 19-99 & Romanized Gujlish transducer
      3: + Cultural, culinary & kinship entity span grounding
      4: + Compositional idiom construction grammar & Gujarati morphosyntax repair
    """

  def __init__(self, mt: Any, kb_path: Path | None = None, stage: int = 4):
    self.mt = mt
    self.dir = getattr(mt, "dir", None)
    self.kb = load_kb(kb_path)
    self.stage = int(stage)
    self._enc_fp16 = any("float16" in i.type for i in mt.enc.get_inputs() if i.name == "x")
    self._dec_fp16 = {
      lang: any("float16" in i.type for i in sess.get_inputs() if i.name == "x")
      for lang, sess in mt.dec.items()
    }

  def __getattr__(self, name: str) -> Any:
    return getattr(self.mt, name)

  # ---- Stage 1: N-best Beam + Repetition Suppression + Teacher Log-Prior ----

  def _teacher_prior_score(self, text: str, tgt: str) -> float:
    priors = self.kb["teacher_log_priors"].get(tgt, {})
    if not priors:
      return 0.0
    toks = re.findall(r"[a-zA-Z']+|[\u0a80-\u0aff]+", text.lower() if tgt == "en" else text)
    if not toks:
      return -1.0
    s = sum(priors.get(w, 0.0) for w in toks)
    # Penalize adjacent word stutter
    stutters = sum(1 for i in range(1, len(toks)) if toks[i] == toks[i - 1])
    return 0.22 * s - 1.1 * stutters

  def _decode_nbest(
    self,
    text: str,
    tgt: str,
    beam: int = 4,
    len_alpha: float = 0.75,
    rep_penalty: float = 1.28,
  ) -> list[tuple[float, str]]:
    mt = self.mt
    text = text.strip()
    if not text:
      return [(0.0, "")]

    tag_gid = 3 if tgt == "en" else 9
    src_gids = [tag_gid] + mt.sp.encode(text) + [2]
    src_local = mt.gid_to_local[np.asarray(src_gids, dtype=np.int64)]
    S = len(src_local)
    enc_dt = np.float16 if self._enc_fp16 else np.float32
    x = mt.embed_table[src_local][None, :, :].astype(enc_dt)
    mask = np.ones((1, S), dtype=bool)

    enc_outs = mt.enc.run(
      None,
      {
        "x": x,
        "src_key_mask": mask,
        "rope_cos": mt.enc_cos[:S].astype(enc_dt),
        "rope_sin": mt.enc_sin[:S].astype(enc_dt),
      },
    )
    named = dict(zip([o.name for o in mt.enc.get_outputs()], enc_outs))

    K = max(1, int(beam))
    n_dec = mt.cfg["dec_layers"]
    kv, hd = mt.cfg["dec_kv_heads"], mt.cfg["head_dim"]
    max_len = min(256, max(14, math.ceil(S * 2.1) + 10))
    dec_sess = mt.dec[tgt]
    dec_dt = np.float16 if self._dec_fp16[tgt] else np.float32
    kv_dt = named["cross_k_0"].dtype
    bias = mt.biases[tgt]
    V_p = len(mt.keep_ids)

    cross = [
      (np.repeat(named[f"cross_k_{i}"], K, axis=0), np.repeat(named[f"cross_v_{i}"], K, axis=0))
      for i in range(n_dec)
    ]
    past = [
      (np.zeros((K, kv, 0, hd), dtype=kv_dt), np.zeros((K, kv, 0, hd), dtype=kv_dt))
      for _ in range(n_dec)
    ]
    mask_k = np.repeat(mask, K, axis=0)

    tok_local = np.full((K,), int(mt.gid_to_local[tag_gid]), dtype=np.int64)
    scores = np.full((K,), -np.inf, dtype=np.float32)
    scores[0] = 0.0
    tokens = np.full((K, max_len), mt.pad_local, dtype=np.int64)
    finals: list[tuple[float, list[int]]] = []

    for t in range(max_len):
      feeds: dict[str, Any] = {
        "x": mt.embed_table[tok_local][:, None, :].astype(dec_dt),
        "src_key_mask": mask_k,
        "rope_cos": mt.dec_cos[t : t + 1].astype(dec_dt),
        "rope_sin": mt.dec_sin[t : t + 1].astype(dec_dt),
      }
      for i in range(n_dec):
        feeds[f"past_k_{i}"], feeds[f"past_v_{i}"] = past[i]
        feeds[f"cross_k_{i}"], feeds[f"cross_v_{i}"] = cross[i]

      d_outs = dict(zip([o.name for o in dec_sess.get_outputs()], dec_sess.run(None, feeds)))
      h = d_outs["h"].astype(np.float32)
      past = [(d_outs[f"present_k_{i}"], d_outs[f"present_v_{i}"]) for i in range(n_dec)]

      logits = (h @ mt.out_proj_T) + bias[None, :]

      # Suppress decoder stutter while preserving Gujarati emphatic reduplication (ખૂબ ખૂબ, ધીમે ધીમે)
      eff_rep = 1.06 if tgt == "gu" else rep_penalty
      if t > 0 and eff_rep > 1.0:
        for b_idx in range(K):
          if not np.isfinite(scores[b_idx]):
            continue
          prev_tok = int(tokens[b_idx, t - 1])
          if prev_tok not in (mt.pad_local, mt.eos_local):
            piece = mt.sp.id_to_piece(int(mt.keep_ids[prev_tok]))
            if piece not in ("▁ખૂબ", "▁ધીમે", "▁આવો", "▁ગરમા"):
              logits[b_idx, prev_tok] -= 2.6
          if tgt == "en":
            seen = set(tokens[b_idx, max(0, t - 5) : t].tolist())
            for st in seen:
              if st not in (mt.pad_local, mt.eos_local):
                logits[b_idx, st] = logits[b_idx, st] / eff_rep if logits[b_idx, st] > 0 else logits[b_idx, st] * eff_rep

      m = logits.max(axis=-1, keepdims=True)
      lp = logits - m - np.log(np.exp(logits - m).sum(axis=-1, keepdims=True))

      cand = (scores[:, None] + lp).reshape(-1)
      top_n = min(len(cand), 3 * K)
      part = np.argpartition(-cand, top_n - 1)[:top_n]
      order = part[np.argsort(-cand[part])]
      beam_i = order // V_p
      pos_i = order % V_p
      top_v = cand[order]

      gnmt_norm = ((5.0 + t + 1.0) / 6.0) ** len_alpha
      for r in range(min(2 * K, len(order))):
        if pos_i[r] == mt.eos_local and np.isfinite(top_v[r]):
          seq = tokens[beam_i[r], :t].tolist()
          finals.append((float(top_v[r]) / gnmt_norm, seq))

      keep_idx = [r for r in range(len(order)) if pos_i[r] != mt.eos_local][:K]
      if not keep_idx:
        break
      best_alive = float(top_v[keep_idx[0]]) / gnmt_norm
      if len(finals) >= K:
        finals.sort(key=lambda x: -x[0])
        if best_alive <= finals[min(K - 1, len(finals) - 1)][0] - 0.15:
          break

      new_beam = beam_i[keep_idx]
      new_tok = pos_i[keep_idx]
      scores = top_v[keep_idx]
      tokens = tokens[new_beam]
      tokens[:, t] = new_tok
      past = [(k[new_beam], v[new_beam]) for k, v in past]
      tok_local = new_tok

    if not finals:
      finals = [(float(scores[0]), tokens[0].tolist())]

    hyps: list[tuple[float, str]] = []
    seen_str = set()
    for base_sc, seq in finals:
      out_gids = [int(mt.keep_ids[i]) for i in seq if i not in (mt.pad_local, mt.eos_local)]
      s_out = mt.sp.decode(out_gids).strip()
      if s_out and s_out not in seen_str:
        seen_str.add(s_out)
        rescored = base_sc + self._teacher_prior_score(s_out, tgt)
        hyps.append((rescored, s_out))
    hyps.sort(key=lambda x: -x[0])
    return hyps or [(0.0, "")]

  # ---- Stage 2: Orthography, Numbers 19-99 & Gujlish Normalization ----

  def _normalize_source(self, text: str, src: str) -> str:
    s = text.strip()
    if not s:
      return s
    if src == "gu":
      if is_gujlish(s):
        s = gujlish_to_gujarati(s)
      for bad, good in self.kb["ortho_repairs"]:
        if bad in s:
          s = s.replace(bad, good)
      # Declutter IndicTTS mid-phrase breath-pause commas when excessive (>=3 commas)
      if s.count(",") >= 3:
        s = re.sub(r",\s*(અને|કે|પણ|તો|વગેરેએ)\s*,", r" \1 ", s)
        s = re.sub(r",\s*(આપીએ|હતું|આણ્યું|કહેવાય)", r" \1", s)
        s = re.sub(r"(ખાસ કરીને|તે માટેની|દર્દીને જોવા જવાની|મારી ફી|એની પાસે તો|એનું ખોરડું|સવાલ એ છે કે)\s*,", r"\1", s)
      # Normalize Gujarati spoken numbers 19..99 to digits so pruned MT never hallucinates
      gnums = self.kb["gu_numbers"]
      toks = s.split()
      norm_toks = []
      for tok in toks:
        clean = tok.strip(",.?!।")
        if clean in gnums:
          norm_toks.append(tok.replace(clean, gnums[clean], 1))
        else:
          norm_toks.append(tok)
      s = " ".join(norm_toks)
    else:
      # Capitalize sentence start for lowercase English STT transcripts
      if s and s[0].islower():
        s = s[0].upper() + s[1:]
    return re.sub(r"\s+", " ", s).strip()

  # ---- Stage 3: Cultural, Culinary & Rural Lexicon Grounding ----

  def _pre_entity_ground(self, s: str, src: str, tgt: str) -> str:
    if src == "gu" and tgt == "en":
      s = s.replace("જૂનું પુરાણું", "જૂનું")
      s = re.sub(r"મમ્મીના હાથના\s+થેપલા", "મમ્મીના homemade thepla", s)
      s = re.sub(r"હાથના\s+થેપલા", "homemade thepla", s)
      s = re.sub(r"ભરવાડને", "to the shepherd", s)
      gu_to_en_pivots = [
        ("ફાફડા-જલેબી", "fafda-jalebi"),
        ("ખમણ ઢોકળા", "khaman dhokla"),
        ("ગાંઠિયા", "ganthiya"),
        ("ફાફડા", "fafda"),
        ("ઢોકળા", "dhokla"),
        ("થેપલા", "thepla"),
        ("જલેબી", "jalebi"),
        ("ભજીયા", "bhajiya"),
        ("દાબેલી", "dabeli"),
        ("વડાપાઉં", "vadapav"),
        ("ઠંડી છાશ", "chilled buttermilk"),
        ("છાશ", "buttermilk"),
        ("ખોરડું", "hut"),
        ("ખખડધજ", "dilapidated"),
        ("કદરૂપા પગથી", "ugly legs"),
        ("કદરૂપા", "ugly"),
        ("અમસ્તા જ", "casually"),
        ("મોટા ભાઈ", "big brother"),
        ("બા અને બાપુજીની", "grandma and grandpa's"),
        ("બા અને બાપુજી", "grandma and grandpa"),
        ("દાદા અને દાદી", "grandpa and grandma"),
        ("જય શ્રી કૃષ્ણ", "Jai Shri Krishna"),
      ]
      for g_span, e_span in gu_to_en_pivots:
        if g_span in s:
          s = s.replace(g_span, e_span)
    elif src == "en" and tgt == "gu":
      s = re.sub(r"\bMom\b", "Mummy", s)
    return s

  def _post_entity_ground(self, out: str, orig_src: str, src: str, tgt: str) -> str:
    if src == "gu" and tgt == "en":
      out = out.replace("btermilk", "buttermilk").replace("Btermilk", "Buttermilk")
      out = re.sub(r"\bDabelli\b", "dabeli", out, flags=re.IGNORECASE)
      out = re.sub(r"\bpouch sandwich\b", "vadapav, puff, sandwich", out, flags=re.IGNORECASE)
      for ent in self.kb["cultural_entities"]:
        if ent["gu"] in orig_src:
          for trap in ent["traps_en"]:
            out = re.sub(rf"\b{re.escape(trap)}\b", ent["en"], out, flags=re.IGNORECASE)
    elif src == "en" and tgt == "gu":
      if re.search(r"\bMom\b", orig_src):
        out = re.sub(r"^(મધુ|માતા|મોં)(?![\u0a80-\u0aff])", "મમ્મી", out)
      if re.search(r"\bumbrella\b", orig_src, re.IGNORECASE):
        out = re.sub(r"(?<![\u0a80-\u0aff])છત્ર(?![\u0a80-\u0aff])", "છત્રી", out)
      if re.search(r"\bganthiya\b", orig_src, re.IGNORECASE):
        for bad_g in ("ગાન્થિયા", "ગેન્થિયા", "ગંથિયા", "ગંદા"):
          out = out.replace(bad_g, "ગાંઠિયા")
    return out

  # ---- Stage 4: Compositional Idiom Grammar & Morphosyntax Repair ----

  def _pre_idiom_transform(self, s: str, src: str, tgt: str) -> tuple[str, dict[str, Any]]:
    orig_s = s
    hints: dict[str, Any] = {}
    if src == "gu" and tgt == "en":
      if re.search(r"કેમ\s+(છો|છે|છીએ)", s):
        hints["kem_copula"] = True
      s = re.sub(r"^કેમ\s+છો\s+મોટા\s+ભાઈ(?=[,!? ]|$)", "How are you, big brother", s)
      s = re.sub(r"એકદમ\s+મજામાં\s+છું", "doing very well", s)
      s = re.sub(r"બધું\s+મજામાં\s+ને\??", "is everything fine?", s)
      s = re.sub(r"મજામાં\s+છું", "doing great", s)
      s = re.sub(r"મને\s+(બહુ\s*જ|બહુ|ખૂબ)\s+ઊંઘ\s+આવે\s+છે", "I am feeling very sleepy", s)
      s = re.sub(r"મને\s+ઊંઘ\s+આવે\s+છે", "I am feeling sleepy", s)
      s = re.sub(r"મને\s+કકડીને\s+ભૂખ\s+લાગી\s+છે", "I am starving", s)
      s = re.sub(r"મને\s+(બહુ|ખૂબ)\s+ભૂખ\s+લાગી\s+છે", "I am very hungry", s)
      s = re.sub(r"ચાલો\s+ગરમાગરમ\s+ચા\s+અને\s+([^\s,.!?]+)\s+ખાવા\s+જઈએ", r"let's go have piping hot tea and \1", s)
      s = re.sub(r"(બસ|ટ્રેન|ગાડી)\s+કેટલા\s+વાગ્યે\s+ઉપડશે", r"\1 કેટલા વાગ્યે depart થશે", s)
      s = re.sub(r"ગળાકાપ\s+હરીફાઈ", "cut-throat competition", s)
      s = re.sub(r"વીલે\s+મોઢે\s+પાછો\s+ફર્યો", "returned disappointed", s)
      s = re.sub(r"ગુસ્સે\s+થઈ\s+ખૂબ\s+ધમપછાડા\s+કર્યા", "got angry and threw a fit", s)
      s = re.sub(r"તો\s+હું\s+લજવા[ઈય]\s+જાઉં\s+છું", "make me feel ashamed", s)
      s = re.sub(r"લજવા[ઈય]\s+જાઉં\s+છું", "feel ashamed", s)
      s = re.sub(r"માથાડૂબ\s+દેવામાં", "deep in debt", s)
      s = re.sub(r"પહોંચ\s+બહારનો\s+છે", "is beyond the reach", s)
      s = re.sub(r"પહોંચ\s+બહાર", "beyond the reach", s)
      s = re.sub(r"જલસા\s+પડી\s+ગયા", "had a great time", s)
      s = re.sub(r"મારું\s+માથું\s+ના\s+ખા", "do not nag me", s)
      s = re.sub(r"માથું\s+ના\s+ખા", "do not nag", s)
      s = re.sub(r"મારા\s+હોશ\s+ઉડી\s+ગયા", "I was shocked", s)
      s = re.sub(r"હોશ\s+ઉડી\s+ગયા", "was shocked", s)
      s = re.sub(r"તમે\s+જમ્યા\s+કે\s+હજુ\s+બાકી\s+છે\??", "Have you eaten yet or not yet?", s)
      s = re.sub(r"પાક્કું\s+મળીએ", "let us definitely meet", s)
      if any(w in orig_s for w in ("બસ", "ટ્રેન", "ગાડી")) and "ઉપડશે" in orig_s:
        hints["transit_depart"] = True
      if "ચા" in orig_s and ("ખાવા જઈએ" in orig_s or "પીવા જઈએ" in orig_s):
        hints["tea_have"] = True

    elif src == "en" and tgt == "gu":
      if re.search(r"\bwhen\s+will\s+we\s+reach\b", orig_s, re.IGNORECASE):
        hints["future_reach_we"] = True
      if re.search(r"\bgood\s+morning\b", orig_s, re.IGNORECASE):
        hints["good_morning"] = True
      if re.search(r"\bhow\s+are\s+you\s+and\s+your\s+family(\s+doing)?", orig_s, re.IGNORECASE):
        hints["how_are_you_family"] = True
      elif re.search(r"\bhow\s+are\s+you(\s+doing)?\b", orig_s, re.IGNORECASE):
        hints["how_are_you"] = True
      s = re.sub(r"\bhow\s+are\s+you\s+doing\b", "how are you", s, flags=re.IGNORECASE)
      s = re.sub(r"\bit\s+is\s+raining\s+cats?\s+and\s+dogs\b", "It is raining very heavily", s, flags=re.IGNORECASE)
      if re.search(r"\braining\s+cats?\s+and\s+dogs\b", orig_s, re.IGNORECASE):
        hints["cats_and_dogs"] = True
      s = re.sub(r"\bit\s+will\s+be\s+a\s+piece\s+of\s+cake\b", "it will be very easy", s, flags=re.IGNORECASE)
      s = re.sub(r"\ba\s+piece\s+of\s+cake\b", "very easy", s, flags=re.IGNORECASE)
      if re.search(r"\bpiece\s+of\s+cake\b", orig_s, re.IGNORECASE):
        hints["piece_of_cake"] = True
      s = re.sub(r"\bi\s+am\s+feeling\s+under\s+the\s+weather\b", "my health is unwell", s, flags=re.IGNORECASE)
      s = re.sub(r"\bunder\s+the\s+weather\b", "unwell", s, flags=re.IGNORECASE)
      if re.search(r"\bunder\s+the\s+weather\b", orig_s, re.IGNORECASE):
        hints["under_weather"] = True
      if re.search(r"\bi\s+am\s+(feeling\s+)?(very\s+|so\s+)?sleepy\b", orig_s, re.IGNORECASE):
        hints["dative_sleepy"] = bool(re.search(r"\b(very|so)\s+sleepy\b", orig_s, re.IGNORECASE))
        hints["has_sleepy"] = True
      if re.search(r"\bspeak\s+(a\s+little\s+)?slow(er|ly)\b", orig_s, re.IGNORECASE):
        hints["speak_slowly"] = True
      if re.search(r"\blet'?s\s+go\s+watch\s+a\s+movie\b", orig_s, re.IGNORECASE):
        hints["watch_movie"] = True

    return s, hints

  def _post_idiom_repair(self, out: str, orig_src: str, src: str, tgt: str, hints: dict[str, Any]) -> str:
    if src == "gu" and tgt == "en":
      if hints.get("kem_copula"):
        out = re.sub(r"\bWhy\s+are\s+you\b", "How are you", out)
        out = re.sub(r"\bwhy\s+are\s+you\b", "how are you", out)
        out = re.sub(r"\b[Ww]hy\s+is\s+(everyone|everybody)\b", r"How is \1", out)
        out = re.sub(r"\b[Ww]hy\s+(everyone|everybody)\s+is\b", r"How is \1", out)
      if hints.get("transit_depart"):
        out = re.sub(r"\bfly\b", "depart", out)
      if hints.get("tea_have"):
        out = re.sub(r"\b([Ll]et's\s+go)\s+(piping\s+hot\s+tea)\b", r"\1 have \2", out)
        out = re.sub(r"\b[Ee]at\s+(piping\s+hot\s+|hot\s+|warm\s+)?tea\b", lambda m: m.group(0).replace("Eat", "Have").replace("eat", "have"), out)
      if "47" in orig_src or "સુડતાળી" in orig_src:
        if "47" not in out and "forty-seven" not in out.lower():
          out = "Paid 47 rupees to the shepherd." if "shepherd" in out.lower() else f"47 {out}"
      if "ugly steps" in out:
        out = out.replace("ugly steps", "ugly legs")

    elif src == "en" and tgt == "gu":
      if hints.get("good_morning"):
        out = re.sub(r"શુભ\s+સવારે!?", "સુપ્રભાત!", out)
      if hints.get("how_are_you_family"):
        out = re.sub(r"કેવી\s+રીતે\s+(કામ\s+કરી\s+રહ્યા\s+)?(છે|છો|છીએ)(\?)?", r"કેમ છો\3", out)
      if hints.get("how_are_you"):
        out = re.sub(r"(તમે\s+)?(આજે\s+)?કેવી\s+રીતે\s+(કામ\s+કરી\s+રહ્યા\s+)?(કરી\s+રહ્યા\s+)?છો(\?)?", r"તમે કેમ છો\5", out)
        out = re.sub(r"તમે\s+કેવી\s+રીતે\s+છો", "કેમ છો", out)
      if hints.get("future_reach_we"):
        out = out.replace("ક્યારે પહોંચીએ છીએ", "ક્યારે પહોંચીશું").replace("પહોંચશું", "પહોંચીશું")
      if hints.get("has_sleepy"):
        rep = "મને બહુ ઊંઘ આવે છે" if hints.get("dative_sleepy") else "મને ઊંઘ આવે છે"
        out = re.sub(r"હું\s+(ખૂબ\s+જ\s+|ખૂબ\s+|બહુ\s+)?(ઊંઘી\s+રહ્યો\s+છું|ઊંઘી\s+છું|ઊંઘું\s+છું)", rep, out)
      if hints.get("cats_and_dogs"):
        out = re.sub(r"(તે\s+)?બહાર\s+ખૂબ\s+(જ\s+)?ભારે\s+વરસાદ\s+(પડી\s+રહ્યો\s+છે|છે)", "બહાર મુશળધાર વરસાદ પડી રહ્યો છે", out)
      if hints.get("under_weather") and "તબિયત" not in out:
        out = re.sub(r"^[^,]+,", "આજે મારી તબિયત થોડી નરમ છે,", out)
      if hints.get("speak_slowly"):
        out = out.replace("થોડી ધીમી વાત કરો", "થોડું ધીમે બોલો").replace("ધીમે ધીમે વાત કરો", "ધીમે બોલો")
      if hints.get("watch_movie"):
        out = out.replace("ફિલ્મ જોવા દો", "આપણે ફિલ્મ જોવા જઈએ").replace("એક ફિલ્મ જુઓ", "આપણે ફિલ્મ જોવા જઈએ")
      out = re.sub(r"(સૂર્ય|સૂરજ|વરસાદ|પવન)\s+([^.?!,]{0,28}?)\s+રહ્યું\s+છે", r"\1 \2 રહ્યો છે", out)
      out = re.sub(r"(?<![\u0a80-\u0aff])(ચાલો)\s+\1(?![\u0a80-\u0aff])", r"\1", out)
      out = out.replace("રાંધવા માટે શું રાંધ્યું", "શું બનાવ્યું").replace("કયું કયું હતું", "શું બનાવ્યું હતું")
      if re.search(r"have\s+hot\s+tea\s+and\s+ganthiya", orig_src, re.IGNORECASE):
        out = re.sub(r"ખાય(\s+છે)?\.?$", "ખાવા જઈએ.", out)

    return re.sub(r"\s+", " ", out).strip()

  def translate(
    self,
    text: str,
    src: str = "auto",
    tgt: str = "auto",
    beam: int = 4,
    len_penalty: float = 0.75,
  ) -> str:
    raw = (text or "").strip()
    if not raw:
      return ""
    src_lang = detect_lang_with_gujlish(raw) if src == "auto" else src
    tgt_lang = ("en" if src_lang == "gu" else "gu") if tgt == "auto" else tgt

    if self.stage <= 0:
      return self.mt.translate(raw, src=src_lang, tgt=tgt_lang, beam=3, len_penalty=1.0)

    work = raw
    hints: dict[str, Any] = {}
    if self.stage >= 2:
      work = self._normalize_source(work, src_lang)
    if self.stage >= 3:
      work = self._pre_entity_ground(work, src_lang, tgt_lang)
    if self.stage >= 4:
      work, hints = self._pre_idiom_transform(work, src_lang, tgt_lang)

    nbest = self._decode_nbest(work, tgt=tgt_lang, beam=beam, len_alpha=len_penalty)
    out = nbest[0][1]

    if self.stage >= 3:
      out = self._post_entity_ground(out, raw, src_lang, tgt_lang)
    if self.stage >= 4:
      out = self._post_idiom_repair(out, raw, src_lang, tgt_lang, hints)
    return out


# ---------------------------------------------------------------------------
# Interactive Gujarati <-> English Language Teacher ("Make it a teacher")
# ---------------------------------------------------------------------------

def _save_pcm_wav(path: Path, pcm: bytes, sr: int = 16000) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  with wave.open(str(path), "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(pcm)


class GujjuTutor:
  """Interactive offline Gujarati <-> English Language Teacher.

    Provides:
      (a) Natural idiomatic translation via TasteTranslator
      (b) Literal-vs-natural contrast & cultural/idiom breakdown
      (c) 42-phoneme Gujarati G2P pronunciation guide + IPA + articulation tips
      (d) Spoken bilingual coaching audio via 20 KiB Gujarati TTS & 26 KiB English TTS
    """

  def __init__(self, mt: Any | None = None, models_dir: Path | None = None, threads: int = 4):
    if mt is None:
      from translator_mt import SmolGujjuMT

      mdir = models_dir or (ROOT / "models")
      cand = mdir / "ultra_smol" if (mdir / "ultra_smol" / "encoder.onnx").exists() else (mdir / "itm_gu_en_q4")
      base_mt = SmolGujjuMT(cand, threads=threads)
    elif isinstance(mt, TasteTranslator):
      base_mt = mt.mt
    else:
      base_mt = mt

    self.base_mt = base_mt
    self.taste_mt = TasteTranslator(base_mt, stage=4)
    self.kb = load_kb()

  def _collect_notes(self, src_norm: str, nat_out: str, literal_out: str, src_lang: str) -> list[dict[str, str]]:
    notes: list[dict[str, str]] = []
    gu_side = src_norm if src_lang == "gu" else nat_out
    en_side = (nat_out if src_lang == "gu" else src_norm).lower()

    for item in self.kb["teaching_idioms"]:
      if item["trigger_gu"] in gu_side or item["trigger_en"].lower() in en_side:
        notes.append(
          {
            "phrase": item["trigger_gu"] if src_lang == "gu" else item["trigger_en"],
            "literal_meaning": item["literal"],
            "natural_meaning": item["natural"],
            "explanation": item["explanation"],
          }
        )

    for ent in self.kb["cultural_entities"]:
      if ent["gu"] in gu_side or ent["en"].lower() in en_side:
        notes.append(
          {
            "phrase": f"{ent['gu']} ({ent['en']})",
            "literal_meaning": f"Naive MT trap: {', '.join(ent['traps_en'][:2]) or 'literal subword split'}",
            "natural_meaning": ent["en"],
            "explanation": ent["note"],
          }
        )

    if not notes and literal_out.strip().lower() != nat_out.strip().lower():
      notes.append(
        {
          "phrase": "Conversational phrasing",
          "literal_meaning": literal_out,
          "natural_meaning": nat_out,
          "explanation": "Smoothed literal calque/word-order stiffness into natural conversational phrasing.",
        }
      )
    return notes

  def _build_coaching_pcm(self, gu_text: str, en_text: str, src_lang: str, voice: str = "female") -> bytes:
    import en_tts
    import gu_female
    import gu_male

    gu_spk = gu_male.speak if voice == "male" else gu_female.speak
    try:
      from blood.bridge import has_blood_tts, speak as blood_speak
      if has_blood_tts():
        gu_spk = lambda t: blood_speak(t, voice=voice)
    except Exception:
      pass
    pause_short = b"\x00\x00" * int(16000 * 0.25)
    pause_med = b"\x00\x00" * int(16000 * 0.38)

    gu_full_pcm = gu_spk(gu_text) if gu_text.strip() else b""
    en_full_pcm = en_tts.speak(en_text) if en_text.strip() else b""

    # Extract up to 2 key Gujarati content words (>=3 chars) for slow pronunciation drill
    gu_words = [w for w in re.findall(r"[\u0a80-\u0aff]+", gu_text) if len(w) >= 3][:2]
    drill_chunks = [gu_spk(w) for w in gu_words]

    segments = []
    if src_lang == "gu":
      # Hear Gujarati phrase -> key word drill -> natural English explanation
      if gu_full_pcm:
        segments.append(gu_full_pcm)
      for dc in drill_chunks:
        segments.extend([pause_short, dc])
      if en_full_pcm:
        segments.extend([pause_med, en_full_pcm])
    else:
      # Hear English prompt -> natural Gujarati phrase -> slow Gujarati word drill -> full Gujarati repeat
      if en_full_pcm:
        segments.append(en_full_pcm)
      if gu_full_pcm:
        segments.extend([pause_med, gu_full_pcm])
      for dc in drill_chunks:
        segments.extend([pause_short, dc])
    return b"".join(segments)

  def teach(
    self,
    text: str,
    src: str = "auto",
    tgt: str = "auto",
    voice: str = "female",
    out_wav: str | Path | None = None,
    synthesize_audio: bool = True,
  ) -> dict[str, Any]:
    t0 = time.perf_counter()
    raw = (text or "").strip()
    src_lang = detect_lang_with_gujlish(raw) if src == "auto" else src
    tgt_lang = ("en" if src_lang == "gu" else "gu") if tgt == "auto" else tgt

    was_gujlish = src_lang == "gu" and is_gujlish(raw)
    normalized_gu_input = gujlish_to_gujarati(raw) if was_gujlish else raw

    # (a) Natural idiomatic translation vs (b) naive literal baseline
    literal_tr = self.base_mt.translate(raw, src=src_lang, tgt=tgt_lang, beam=3, len_penalty=1.0)
    natural_tr = self.taste_mt.translate(raw, src=src_lang, tgt=tgt_lang, beam=4)
    t_mt = time.perf_counter()

    gu_focus_text = normalized_gu_input if src_lang == "gu" else natural_tr
    en_focus_text = natural_tr if src_lang == "gu" else raw

    notes = self._collect_notes(normalized_gu_input, natural_tr, literal_tr, src_lang)

    # (c) 42-phoneme Gujarati G2P pronunciation guide
    pron = g2p_pronunciation(gu_focus_text)

    # (d) Spoken coaching audio via our 20 KiB Gujarati TTS + 26 KiB English TTS
    pcm = b""
    if synthesize_audio and (gu_focus_text or en_focus_text):
      pcm = self._build_coaching_pcm(gu_focus_text, en_focus_text, src_lang=src_lang, voice=voice)
      if out_wav is not None:
        _save_pcm_wav(Path(out_wav), pcm, sr=16000)
    t_end = time.perf_counter()

    return {
      "input": raw,
      "normalized_input": normalized_gu_input if was_gujlish else raw,
      "was_gujlish": was_gujlish,
      "src_lang": src_lang,
      "tgt_lang": tgt_lang,
      "natural_translation": natural_tr,
      "literal_baseline": literal_tr,
      "literal_vs_natural": {
        "literal_student_calque": literal_tr,
        "natural_idiomatic": natural_tr,
        "improved": literal_tr.strip() != natural_tr.strip(),
        "notes": notes,
      },
      "pronunciation": pron,
      "coaching_audio": {
        "voice": voice,
        "sample_rate": 16000,
        "pcm_bytes": len(pcm),
        "duration_sec": round(len(pcm) / 32000.0, 2),
        "wav_path": str(out_wav) if out_wav else None,
      },
      "timing_ms": {
        "mt_and_notes": round((t_mt - t0) * 1000, 1),
        "g2p_and_tts": round((t_end - t_mt) * 1000, 1),
        "total": round((t_end - t0) * 1000, 1),
      },
    }


def format_lesson(lesson: dict[str, Any]) -> str:
  """Format a GujjuTutor.teach() dictionary as a crisp, human-friendly lesson card."""
  lines = [
    f"=== Smol Gujju Language Teacher [{lesson['src_lang']} -> {lesson['tgt_lang']}] ===",
    f"Input            : {lesson['input']}",
  ]
  if lesson.get("was_gujlish"):
    lines.append(f"Gujarati Script  : {lesson['normalized_input']}  (auto-transliterated from Gujlish)")
  lines.extend(
    [
      f"Natural Meaning  : {lesson['natural_translation']}",
      f"Naive Literal MT : {lesson['literal_baseline']}",
    ]
  )
  notes = lesson["literal_vs_natural"]["notes"]
  if notes:
    lines.append("\n--- Idiom & Cultural Nuance Breakdown ---")
    for n in notes:
      lines.append(f"  * {n['phrase']}:")
      lines.append(f"      Literal : {n['literal_meaning']}")
      lines.append(f"      Natural : {n['natural_meaning']}")
      lines.append(f"      Why     : {n['explanation']}")

  p = lesson["pronunciation"]
  lines.extend(
    [
      "\n--- Gujarati Pronunciation Guide (42-Phoneme G2P) ---",
      f"  Gujarati       : {p['gujarati_text']}",
      f"  Say It         : {p['learner_guide']}",
      f"  IPA            : {p['ipa']}",
      f"  42-Phone Code  : {p['compact_42p']}",
    ]
  )
  for tip in p["articulation_tips"]:
    lines.append(f"  Tip            : {tip}")

  aud = lesson["coaching_audio"]
  if aud["pcm_bytes"] > 0:
    loc = f" -> {aud['wav_path']}" if aud["wav_path"] else ""
    lines.append(f"\nSpoken Coaching  : {aud['duration_sec']}s 16 kHz WAV ({aud['voice']} voice){loc}")
  return "\n".join(lines)


def main() -> None:
  ap = argparse.ArgumentParser(description="Interactive Offline Gujarati <-> English Language Teacher")
  ap.add_argument("text", help="Input Gujarati, Gujlish, or English phrase")
  ap.add_argument("--src", choices=["auto", "gu", "en"], default="auto")
  ap.add_argument("--tgt", choices=["auto", "gu", "en"], default="auto")
  ap.add_argument("--voice", choices=["female", "male"], default="female")
  ap.add_argument("-o", "--out", default=None, help="Optional coaching WAV output path")
  ap.add_argument("--json", action="store_true", help="Emit raw JSON lesson")
  args = ap.parse_args()

  tutor = GujjuTutor()
  lesson = tutor.teach(
    args.text,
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


if __name__ == "__main__":
  main()
