"""Shrink indic-translate-mini (60.1 MB int8, 12 languages) down to a tiny ~25 MB
bidirectional Gujarati <-> English bundle by:
  1. Pruning the 16,000-token multilingual embedding/output vocabulary down to only
     English + Gujarati + special/ASCII tokens (~3,460 tokens, 78% reduction).
  2. Exploiting tied input/output embeddings (corr = 1.000000, scale = sqrt(512))
     to completely delete outproj.onnx (saving 8.26 MB) and pack the pruned shared
     embedding table to 4-bit block-quantized nibbles (~1.0 MB total!).
  3. Converting all 110 INT8 MatMulInteger linear layers across encoder.onnx,
     decoder_side0.onnx, and decoder_side1.onnx to 4-bit com.microsoft.MatMulNBits.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

ROOT = Path(__file__).resolve().parent
SRC_DIR = ROOT / "models" / "itm"
DST_DIR = ROOT / "models" / "itm_gu_en_q4"


def quantize_to_q4(W_kn: np.ndarray, block_size: int = 64):
    """Quantize float32 weight [K, N] along K into symmetric 4-bit blocks for MatMulNBits.
    Returns:
      packed: uint8 [N, n_blocks, block_size // 2]
      scales: float32 [N * n_blocks]
    """
    K, N = W_kn.shape
    pad = (block_size - (K % block_size)) % block_size
    Wt = W_kn.T  # [N, K]
    if pad:
        Wt = np.pad(Wt, ((0, 0), (0, pad)), mode="constant")
    n_blocks = Wt.shape[1] // block_size
    blocks = Wt.reshape(N, n_blocks, block_size)
    scales = np.maximum(np.max(np.abs(blocks), axis=-1) / 7.0, 1e-8).astype(np.float32)
    q = np.clip(np.rint(blocks / scales[..., None]), -8, 7).astype(np.int32) + 8  # [0..15]
    packed = (q[..., 0::2] | (q[..., 1::2] << 4)).astype(np.uint8)
    return packed, scales.reshape(-1)


def convert_onnx_int8_to_int4(src_path: Path, dst_path: Path, block_size: int = 64):
    """Replace every DynamicQuantizeLinear -> MatMulInteger -> Cast -> Mul -> Mul pattern
    with a single com.microsoft.MatMulNBits (4-bit) node and strip dead nodes/initializers.
    """
    model = onnx.load(str(src_path))
    g = model.graph
    inits = {t.name: numpy_helper.to_array(t) for t in g.initializer}

    # Build maps of producer node & consumers per tensor name
    producer = {}
    consumers = {}
    for node in g.node:
        for o in node.output:
            producer[o] = node
        for inp in node.input:
            consumers.setdefault(inp, []).append(node)

    replace_nodes = {}   # id(final_mul_node) -> new MatMulNBits node
    dead_node_ids = set()
    new_inits = []
    removed_init_names = set()
    converted = 0

    for node in g.node:
        if node.op_type != "MatMulInteger":
            continue
        x_q, w_q_name, x_zp = node.input[:3]
        if w_q_name not in inits:
            continue
        dql = producer.get(x_q)
        if dql is None or dql.op_type != "DynamicQuantizeLinear":
            continue
        x_fp32 = dql.input[0]
        x_scale = dql.output[1]

        # Trace MatMulInteger -> Cast -> Mul(cast_out, mul_scale)
        mm_out = node.output[0]
        cast_nodes = consumers.get(mm_out, [])
        if len(cast_nodes) != 1 or cast_nodes[0].op_type != "Cast":
            continue
        cast_node = cast_nodes[0]
        cast_out = cast_node.output[0]

        mul2_nodes = consumers.get(cast_out, [])
        if len(mul2_nodes) != 1 or mul2_nodes[0].op_type != "Mul":
            continue
        mul2 = mul2_nodes[0]
        other_in = mul2.input[1] if mul2.input[0] == cast_out else mul2.input[0]
        mul1 = producer.get(other_in)
        if mul1 is None or mul1.op_type != "Mul":
            continue

        # mul1 multiplies x_scale and w_scale
        w_scale_name = mul1.input[1] if mul1.input[0] == x_scale else mul1.input[0]
        if w_scale_name not in inits:
            continue

        w_q = inits[w_q_name]      # [K, N] int8
        w_scale = inits[w_scale_name]  # [N] or scalar float32
        W_fp32 = w_q.astype(np.float32) * w_scale.astype(np.float32)
        K, N = W_fp32.shape

        packed, scales4 = quantize_to_q4(W_fp32, block_size=block_size)
        b_name = f"{w_q_name}_q4"
        s_name = f"{w_q_name}_s4"
        new_inits.append(numpy_helper.from_array(packed, b_name))
        new_inits.append(numpy_helper.from_array(scales4, s_name))

        mm4 = helper.make_node(
            "MatMulNBits",
            inputs=[x_fp32, b_name, s_name],
            outputs=list(mul2.output),
            name=f"{node.name or w_q_name}_q4",
            domain="com.microsoft",
            K=int(K),
            N=int(N),
            bits=4,
            block_size=int(block_size),
        )
        replace_nodes[id(mul2)] = mm4
        dead_node_ids.update([id(node), id(cast_node), id(mul1)])
        removed_init_names.update([w_q_name, w_scale_name])
        converted += 1

    # Rebuild node list, dropping any DynamicQuantizeLinear whose outputs are no longer used
    interim_nodes = []
    for node in g.node:
        if id(node) in dead_node_ids:
            continue
        if id(node) in replace_nodes:
            interim_nodes.append(replace_nodes[id(node)])
        else:
            interim_nodes.append(node)

    # Iteratively prune dead DynamicQuantizeLinear nodes
    used_inputs = set()
    for node in interim_nodes:
        if node.op_type != "DynamicQuantizeLinear":
            used_inputs.update(node.input)
    for o in g.output:
        used_inputs.add(o.name)

    final_nodes = []
    for node in interim_nodes:
        if node.op_type == "DynamicQuantizeLinear" and not any(o in used_inputs for o in node.output):
            continue
        final_nodes.append(node)

    # Collect all initializer names still referenced
    all_used = set()
    for node in final_nodes:
        all_used.update(node.input)

    kept_inits = [t for t in g.initializer if t.name in all_used and t.name not in removed_init_names]
    kept_inits.extend(new_inits)

    new_graph = helper.make_graph(
        final_nodes,
        g.name,
        list(g.input),
        list(g.output),
        kept_inits,
    )
    opsets = [op for op in model.opset_import if op.domain != "com.microsoft"]
    opsets.append(helper.make_opsetid("com.microsoft", 1))
    new_model = helper.make_model(new_graph, opset_imports=opsets, ir_version=model.ir_version)
    onnx.save(new_model, str(dst_path))
    old_mb = src_path.stat().st_size / 1e6
    new_mb = dst_path.stat().st_size / 1e6
    print(f"  {src_path.name:20s}: {old_mb:5.2f} MB -> {new_mb:5.2f} MB ({converted} MatMulInteger -> MatMulNBits Q4, bs={block_size})")


def prune_and_pack_embeddings(block_size: int = 32):
    """Prune 16,000-token table to only English + Gujarati + special/ASCII tokens,
    pack to 4-bit block-quantized nibbles + fp16 scales, and save compact vocab_gu_en.npz.
    """
    masks = json.loads((SRC_DIR / "tokenizer" / "masks.json").read_text())

    def expand(d):
        s = set()
        for lo, hi in d["ranges"]:
            s.update(range(lo, hi + 1))
        return s

    en_ids = expand(masks["langs"]["en"])
    gu_ids = expand(masks["langs"]["gu"])

    # Also keep any pure ASCII/punctuation/digit tokens in spm.vocab so arbitrary English/Gujlish text never hits unk
    extra_ascii = set()
    vocab_lines = (SRC_DIR / "tokenizer" / "spm.vocab").read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(vocab_lines):
        piece = line.split("\t")[0]
        stripped = piece.replace("\u2581", "")
        if stripped and all(ord(c) < 128 or (0x0A80 <= ord(c) <= 0x0AFF) for c in stripped):
            extra_ascii.add(idx)

    keep_ids = np.array(sorted(en_ids | gu_ids | extra_ascii | set(range(16))), dtype=np.uint16)
    id_to_local = {int(gid): i for i, gid in enumerate(keep_ids)}
    en_local = np.array(sorted(id_to_local[i] for i in en_ids if i in id_to_local), dtype=np.uint16)
    gu_local = np.array(sorted(id_to_local[i] for i in gu_ids if i in id_to_local), dtype=np.uint16)

    eq = np.load(SRC_DIR / "embed_q.npy")       # [16000, 512] int8 (scaled by sqrt(512))
    es = np.load(SRC_DIR / "embed_scale.npy")   # [16000] float32
    emb_f = eq[keep_ids].astype(np.float32) * es[keep_ids, None]  # [V_pruned, 512]

    # Quantize pruned embeddings to 4-bit blocks of 32 along d_model=512
    V_p, D = emb_f.shape
    blocks = emb_f.reshape(V_p, D // block_size, block_size)
    scales = np.maximum(np.max(np.abs(blocks), axis=-1) / 7.0, 1e-8).astype(np.float16)
    q = np.clip(np.rint(blocks / scales.astype(np.float32)[..., None]), -8, 7).astype(np.int32) + 8
    packed = (q[..., 0::2] | (q[..., 1::2] << 4)).astype(np.uint8)  # [V_p, 16, 16]

    out_npz = DST_DIR / "vocab_gu_en.npz"
    np.savez(
        out_npz,
        keep_ids=keep_ids,
        en_local=en_local,
        gu_local=gu_local,
        embed_q4=packed,
        embed_s4=scales,
    )
    old_mb = (
        (SRC_DIR / "embed_q.npy").stat().st_size
        + (SRC_DIR / "embed_scale.npy").stat().st_size
        + (SRC_DIR / "outproj.onnx").stat().st_size
        + (SRC_DIR / "slice_ids.npy").stat().st_size
        + (SRC_DIR / "tokenizer" / "masks.json").stat().st_size
        + (SRC_DIR / "tokenizer" / "spm.vocab").stat().st_size
    ) / 1e6
    new_mb = out_npz.stat().st_size / 1e6
    print(f"  vocab+embed+outproj : {old_mb:5.2f} MB -> {new_mb:5.2f} MB ({V_p}/16000 tokens kept, tied + 4-bit packed!)")


def main():
    bs = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    DST_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Shrinking indic-translate-mini -> {DST_DIR} (Q4 block_size={bs})...")
    for fn in ["encoder.onnx", "decoder_side0.onnx", "decoder_side1.onnx"]:
        convert_onnx_int8_to_int4(SRC_DIR / fn, DST_DIR / fn, block_size=bs)
    prune_and_pack_embeddings(block_size=32)
    shutil.copy2(SRC_DIR / "tokenizer" / "spm.model", DST_DIR / "spm.model")
    # Save minimal config
    cfg = json.loads((SRC_DIR / "manifest.json").read_text())["config"]
    (DST_DIR / "config.json").write_text(json.dumps(cfg, indent=2))

    total_bytes = sum(f.stat().st_size for f in DST_DIR.iterdir() if f.is_file())
    print(f"TOTAL shrunk Gu<->En MT bundle: {total_bytes/1e6:.2f} MB (down from 60.1 MB int8 / 237.8 MB fp32!)")


if __name__ == "__main__":
    main()
