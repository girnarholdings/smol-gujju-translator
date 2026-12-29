"""Compact offline Gujarati <-> English neural translator runtime for the
pruned + tied + 4-bit MatMulNBits bundle (~25.7 MB total on disk).
Dependencies: numpy, onnxruntime, sentencepiece.
"""

import json
import math
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
import sentencepiece as spm


def _rope_tables(max_len: int, head_dim: int, theta: float):
    half = head_dim // 2
    inv_freq = theta ** (-np.arange(0, half, dtype=np.float64) / half)
    ang = np.outer(np.arange(max_len, dtype=np.float64), inv_freq)
    ang = np.concatenate([ang, ang], axis=-1)
    return np.cos(ang).astype(np.float32), np.sin(ang).astype(np.float32)


class SmolGujjuMT:
    def __init__(self, model_dir: str | Path, threads: int = 4):
        self.dir = Path(model_dir)
        self.cfg = json.loads((self.dir / "config.json").read_text())
        self.sp = spm.SentencePieceProcessor(model_file=str(self.dir / "spm.model"))

        # Load pruned, tied, 4-bit packed shared embedding table [V_pruned, 512]
        v = np.load(self.dir / "vocab_gu_en.npz")
        self.keep_ids = v["keep_ids"].astype(np.int64)      # local_idx -> global spm id
        self.en_local = v["en_local"].astype(np.int64)
        self.gu_local = v["gu_local"].astype(np.int64)
        self.gid_to_local = np.full(self.cfg["vocab_size"], 1, dtype=np.int64)  # default -> unk=1
        self.gid_to_local[self.keep_ids] = np.arange(len(self.keep_ids), dtype=np.int64)

        # Unpack 4-bit shared embeddings into float32 [V_p, 512] in RAM (~7 MB!)
        packed = v["embed_q4"]                               # [V_p, n_blocks, 16] uint8
        scales = v["embed_s4"].astype(np.float32)            # [V_p, n_blocks]
        lo = (packed & 0x0F).astype(np.int32) - 8
        hi = ((packed >> 4) & 0x0F).astype(np.int32) - 8
        V_p, n_b, half_b = packed.shape
        q = np.empty((V_p, n_b, half_b * 2), dtype=np.float32)
        q[..., 0::2] = lo
        q[..., 1::2] = hi
        self.embed_table = (q * scales[..., None]).reshape(V_p, self.cfg["d_model"])
        # Tied output projection weights: W_out = W_emb / sqrt(d_model)
        self.out_proj_T = (self.embed_table / math.sqrt(self.cfg["d_model"])).T.copy()  # [512, V_p]

        self.eos_local = int(self.gid_to_local[2])
        self.pad_local = int(self.gid_to_local[0])

        # Build output mask biases for en & gu
        self.biases = {}
        for lang, allowed_local in (("en", self.en_local), ("gu", self.gu_local)):
            b = np.full(V_p, -np.inf, dtype=np.float32)
            b[allowed_local] = 0.0
            b[self.eos_local] = 0.0
            b[self.pad_local] = -np.inf
            self.biases[lang] = b

        self.enc_cos, self.enc_sin = _rope_tables(512, self.cfg["head_dim"], self.cfg["rope_theta"])
        self.dec_cos, self.dec_sin = _rope_tables(512, self.cfg["head_dim"], self.cfg["rope_theta"])

        so = ort.SessionOptions()
        so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        so.intra_op_num_threads = threads
        so.inter_op_num_threads = 1
        so.log_severity_level = 3

        self.enc = ort.InferenceSession(str(self.dir / "encoder.onnx"), so, providers=["CPUExecutionProvider"])
        self.dec = {
            "en": ort.InferenceSession(str(self.dir / "decoder_side0.onnx"), so, providers=["CPUExecutionProvider"]),
            "gu": ort.InferenceSession(str(self.dir / "decoder_side1.onnx"), so, providers=["CPUExecutionProvider"]),
        }

    def translate(self, text: str, src: str, tgt: str, beam: int = 3, len_penalty: float = 1.0) -> str:
        text = text.strip()
        if not text:
            return ""
        tag_gid = 3 if tgt == "en" else 9
        src_gids = [tag_gid] + self.sp.encode(text) + [2]
        src_local = self.gid_to_local[np.asarray(src_gids, dtype=np.int64)]
        S = len(src_local)
        x = self.embed_table[src_local][None, :, :]  # [1, S, 512]
        mask = np.ones((1, S), dtype=bool)

        enc_outs = self.enc.run(
            None,
            {"x": x, "src_key_mask": mask, "rope_cos": self.enc_cos[:S], "rope_sin": self.enc_sin[:S]},
        )
        names = [o.name for o in self.enc.get_outputs()]
        named = dict(zip(names, enc_outs))

        K = int(beam)
        n_dec = self.cfg["dec_layers"]
        kv, hd = self.cfg["dec_kv_heads"], self.cfg["head_dim"]
        max_len = min(256, max(12, math.ceil(S * 2.0) + 10))
        dec_sess = self.dec[tgt]
        bias = self.biases[tgt]
        V_p = len(self.keep_ids)

        cross = [(np.repeat(named[f"cross_k_{i}"], K, axis=0), np.repeat(named[f"cross_v_{i}"], K, axis=0)) for i in range(n_dec)]
        past = [(np.zeros((K, kv, 0, hd), dtype=np.float32), np.zeros((K, kv, 0, hd), dtype=np.float32)) for _ in range(n_dec)]
        mask_k = np.repeat(mask, K, axis=0)

        tok_local = np.full((K,), int(self.gid_to_local[tag_gid]), dtype=np.int64)
        scores = np.full((K,), -np.inf, dtype=np.float32)
        scores[0] = 0.0
        tokens = np.full((K, max_len), self.pad_local, dtype=np.int64)
        finals = []

        for t in range(max_len):
            feeds = {
                "x": self.embed_table[tok_local][:, None, :],
                "src_key_mask": mask_k,
                "rope_cos": self.dec_cos[t : t + 1],
                "rope_sin": self.dec_sin[t : t + 1],
            }
            for i in range(n_dec):
                feeds[f"past_k_{i}"], feeds[f"past_v_{i}"] = past[i]
                feeds[f"cross_k_{i}"], feeds[f"cross_v_{i}"] = cross[i]

            d_outs = dict(zip([o.name for o in dec_sess.get_outputs()], dec_sess.run(None, feeds)))
            h = d_outs["h"]  # [K, 512]
            past = [(d_outs[f"present_k_{i}"], d_outs[f"present_v_{i}"]) for i in range(n_dec)]

            logits = (h @ self.out_proj_T) + bias[None, :]  # [K, V_p]
            m = logits.max(axis=-1, keepdims=True)
            lp = logits - m - np.log(np.exp(logits - m).sum(axis=-1, keepdims=True))

            cand = (scores[:, None] + lp).reshape(-1)  # [K * V_p]
            part = np.argpartition(-cand, 2 * K - 1)[: 2 * K]
            order = part[np.argsort(-cand[part])]
            beam_i = order // V_p
            pos_i = order % V_p
            top_v = cand[order]

            for r in range(K):
                if pos_i[r] == self.eos_local and np.isfinite(top_v[r]):
                    seq = tokens[beam_i[r], :t].tolist()
                    finals.append((float(top_v[r]) / ((t + 1) ** len_penalty), seq))
            if len(finals) >= K:
                break

            keep_idx = [r for r in range(len(order)) if pos_i[r] != self.eos_local][:K]
            new_beam = beam_i[keep_idx]
            new_tok = pos_i[keep_idx]
            scores = top_v[keep_idx]
            tokens = tokens[new_beam]
            tokens[:, t] = new_tok
            past = [(k[new_beam], v[new_beam]) for k, v in past]
            tok_local = new_tok

        if not finals:
            best_seq = tokens[0].tolist()
        else:
            best_seq = max(finals, key=lambda x: x[0])[1]

        out_gids = [int(self.keep_ids[i]) for i in best_seq if i not in (self.pad_local, self.eos_local)]
        return self.sp.decode(out_gids).strip()


if __name__ == "__main__":
    mt = SmolGujjuMT(Path(__file__).resolve().parent / "models" / "itm_gu_en_q4")
    tests = [
        ("gu", "en", "કેમ છો મોટા ભાઈ"),
        ("gu", "en", "મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?"),
        ("gu", "en", "ચોમાસુ અવશ્ય આવશે અને એકાદ વૃક્ષ ઉછરી જશે"),
        ("gu", "en", "ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ"),
        ("en", "gu", "The rain has stopped, and the sun is coming out again."),
        ("en", "gu", "How are you doing today? When will we reach home?"),
        ("en", "gu", "I am very sleepy, let us go drink hot tea."),
    ]
    print("=== SHRUNK Q4 + PRUNED GU<->EN (25.7 MB) ===")
    for s, t, txt in tests:
        t0 = time.perf_counter()
        res = mt.translate(txt, s, t, beam=3)
        ms = (time.perf_counter() - t0) * 1000
        print(f"  {s}->{t} ({ms:4.0f}ms): {txt}  ==>  {res}")
