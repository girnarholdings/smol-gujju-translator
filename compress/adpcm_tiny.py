"""Tiny standalone pure-Python (stdlib-only: lzma, struct) 4-bit IMA-ADPCM + LZMA
audio codec (8 kHz -> 16 kHz linear upsample) for <12 KB speech clips without C libs.
"""
import lzma, struct

_IDX = (-1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8)
_STP = (
    7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,
    130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,
    1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,
    5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,
    27086,29794,32767,
)

def encode_adpcm_xz(pcm16_16k: bytes) -> bytes:
    s16 = struct.unpack(f"<{len(pcm16_16k)//2}h", pcm16_16k)
    # Anti-aliased 2x decimation 16 kHz -> 8 kHz
    n = len(s16)
    s8 = [(s16[max(0, i-1)] + 2*s16[i] + s16[min(n-1, i+1)]) // 4 for i in range(0, n, 2)]
    pred, idx = 0, 0
    nibbles = []
    for x in s8:
        step = _STP[idx]
        d = x - pred
        c = 8 if d < 0 else 0
        if c: d = -d
        vp = step >> 3
        if d >= step: c |= 4; d -= step; vp += step
        if d >= (step >> 1): c |= 2; d -= step >> 1; vp += step >> 1
        if d >= (step >> 2): c |= 1; vp += step >> 2
        pred = max(-32768, min(32767, pred - vp if (c & 8) else pred + vp))
        idx = max(0, min(88, idx + _IDX[c]))
        nibbles.append(c)
    if len(nibbles) & 1:
        nibbles.append(0)
    raw = struct.pack("<I", len(s16)) + bytes(nibbles[i] | (nibbles[i+1] << 4) for i in range(0, len(nibbles), 2))
    return lzma.compress(raw, preset=9 | lzma.PRESET_EXTREME)

def decode_adpcm_xz(blob: bytes) -> bytes:
    raw = lzma.decompress(blob)
    orig_len = struct.unpack("<I", raw[:4])[0]
    pred, idx = 0, 0
    s8 = []
    for b in raw[4:]:
        for c in (b & 15, b >> 4):
            step = _STP[idx]
            vp = (step >> 3) + (step if c & 4 else 0) + ((step >> 1) if c & 2 else 0) + ((step >> 2) if c & 1 else 0)
            pred = max(-32768, min(32767, pred - vp if (c & 8) else pred + vp))
            idx = max(0, min(88, idx + _IDX[c]))
            s8.append(pred)
    # Linear 2x interpolation back to 16 kHz
    s16 = []
    m = len(s8)
    for i in range(m):
        a = s8[i]
        b = s8[i+1] if i+1 < m else a
        s16.append(a)
        s16.append((a + b) // 2)
    s16 = s16[:orig_len]
    if len(s16) < orig_len:
        s16.extend([0] * (orig_len - len(s16)))
    return struct.pack(f"<{len(s16)}h", *s16)
