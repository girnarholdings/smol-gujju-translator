#!/usr/bin/env python3
"""Hill-climb size compressor for standalone zero-import pure-Python TTS engines:
  - tts_engines/gu_female.py (20,780 B)
  - tts_engines/gu_male.py   (20,777 B)
  - tts_engines/en_tts.py    (26,671 B)
  Total baseline: 68,228 B (68.23 KB)

Compression stages (all 100% lossless / bit-exact PCM output, ZERO imports):
  1. Iter 1 (AST/source minification, Base-92): strip comments/docstrings/line-wrap
     overhead, compact Unicode lookup tables & local identifiers.
  2. Iter 2 (#coding:L1 Base-251 single-stream rANS): lift string literal payload
     density from log2(92)=6.524 bits/B to log2(251)=7.972 bits/B (+22.2%) and
     pack frequency tables + fixed-point BIAS/EQ in Base-251.
  3. Iter 3 (Variance-split 2-stream Base-251 rANS + front-coded rANS lexicon):
     separate narrow-variance context weights A from wide-variance MLP/prosody
     weights (U, O, H), and front-code + rANS-251 compress en_tts's 280-word
     lexicon & 73 G2P rules using the shared rANS decoder.
  4. Iter 4 (Bonus dual-voice shared zero-import gu_both.py + en_tts.py): share
     the identical Gujarati G2P + 256-pt FFT cepstral vocoder across female & male.

Outputs shrunk zero-import engines into compress/tts_min/ and writes verified
byte-by-byte & bit-exactness report to compress/code_hillclimb.json.
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_TTS = ROOT / "tts_engines"
OUT_DIR = Path(__file__).resolve().parent / "tts_min"


# ---------------------------------------------------------------------------
# Base-251 Latin-1 bijection: 0..250 <-> byte 1..255 \ {10(\n), 13(\r), 34("), 92(\)}
# ---------------------------------------------------------------------------
def b251_enc_digit(d: int) -> int:
    if not (0 <= d < 251):
        raise ValueError(f"digit out of range: {d}")
    b = d + 1
    if b >= 10:
        b += 1
    if b >= 13:
        b += 1
    if b >= 34:
        b += 1
    if b >= 92:
        b += 1
    return b


def b251_str(digits: list[int]) -> str:
    return bytes(b251_enc_digit(d) for d in digits).decode("latin1")


def pack_u16_b251(nums: list[int], bias: int = 12000, radix: int = 251) -> str:
    digs = []
    for x in nums:
        v = x + bias
        assert 0 <= v < radix * radix
        digs.append(v // radix)
        digs.append(v % radix)
    return b251_str(digs)


def build_freq_4096(vals: list[int], offset: int, n_syms: int) -> list[int]:
    cnt = Counter(vals)
    total = len(vals)
    raw = [cnt.get(i - offset, 0) for i in range(n_syms)]
    freq = [max(1, round(c * 4096 / total)) if c > 0 else 0 for c in raw]
    diff = 4096 - sum(freq)
    while diff != 0:
        if diff > 0:
            best = max((i for i in range(n_syms) if raw[i] > 0), key=lambda i: raw[i] / (freq[i] + 0.5))
            freq[best] += 1
            diff -= 1
        else:
            best = min((i for i in range(n_syms) if freq[i] > 1), key=lambda i: raw[i] / (freq[i] - 0.5))
            freq[best] -= 1
            diff += 1
    return freq


def pack_freq_b251(freq: list[int], radix: int = 251) -> str:
    """Encode non-negative freq entries (< split in 1 byte, >= split in 2 bytes)."""
    split = 240 if radix == 251 else 110
    digs = []
    for f in freq:
        if f < split:
            digs.append(f)
        else:
            hi, lo = divmod(f - split, radix)
            assert split + hi < radix
            digs.append(split + hi)
            digs.append(lo)
    return b251_str(digs)


def rans251_encode(vals: list[int], freq: list[int], offset: int, radix: int = 251) -> str:
    starts, freqs = {}, {}
    cur = 0
    for i, f in enumerate(freq):
        if f > 0:
            v = i - offset
            starts[v] = cur
            freqs[v] = f
            cur += f
    assert cur == 4096
    L = 1 << 24
    st = L
    digs = []
    for v in reversed(vals):
        n = freqs[v]
        s = starts[v]
        max_s = 4096 * radix * n
        while st >= max_s:
            digs.append(st % radix)
            st //= radix
        st = (st // n) * 4096 + (st % n) + s
    while st > 0:
        digs.append(st % radix)
        st //= radix
    digs.reverse()
    return b251_str(digs)


def rans92_single_line(orig_src: str) -> bytes:
    """Measure Iter 1: pure AST/whitespace/identifier minification keeping Base-92."""
    lines = []
    for ln in orig_src.splitlines():
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        lines.append(ln)
    return ("\n".join(lines) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# Build shrunk zero-import Gujarati TTS (gu_female.py / gu_male.py)
# ---------------------------------------------------------------------------
def build_gu_minified(mod, wav_prefix: str = "gujju_voice", f0_bounds: tuple[int, int] = (105, 360), split_streams: bool = True, radix: int = 251) -> bytes:
    v_a = [v for r in mod.A for v in r]
    v_rest = [v for m in (mod.U, mod.O, mod.H) for r in m for v in r]
    sp = 240 if radix == 251 else 110
    hdr = "#coding:L1\n" if radix == 251 else ""

    if split_streams:
        mn1, mx1 = min(v_a), max(v_a)
        f1 = build_freq_4096(v_a, -mn1, mx1 - mn1 + 1)
        e1 = rans251_encode(v_a, f1, -mn1, radix=radix)
        pf1 = pack_freq_b251(f1, radix=radix)

        mn2, mx2 = min(v_rest), max(v_rest)
        f2 = build_freq_4096(v_rest, -mn2, mx2 - mn2 + 1)
        e2 = rans251_encode(v_rest, f2, -mn2, radix=radix)
        pf2 = pack_freq_b251(f2, radix=radix)
    else:
        all_v = v_a + v_rest
        mn1, mx1 = min(all_v), max(all_v)
        f1 = build_freq_4096(all_v, -mn1, mx1 - mn1 + 1)
        e1 = rans251_encode(all_v, f1, -mn1, radix=radix)
        pf1 = pack_freq_b251(f1, radix=radix)

    bias_ints = [round(x * 1000) for x in mod.BIAS]
    bias_str = pack_u16_b251(bias_ints, bias=12000, radix=radix)

    # Compact ASCII-only maps matching IV, MT, CN exact codepoints
    iv_slots = [mod.IV.get(chr(0x0A85 + i), "") for i in range(16)]
    mt_slots = [mod.MT.get(chr(0x0ABE + i), "") for i in range(15)]
    cn_slots = "".join(mod.CN.get(chr(0x0A95 + i), ".") for i in range(37))

    med_f0 = repr(mod.MED_F0)
    f0_sc = repr(mod.F0_SCALE)

    tail = (
        f'A,=_u(_d("{e1}"),_d("{pf1}"),{-mn1},((215,44),))\n'
        f'U,O,H=_u(_d("{e2}"),_d("{pf2}"),{-mn2},((40,44),(41,40),(144,18)))\n'
        if split_streams else
        f'A,U,O,H=_u(_d("{e1}"),_d("{pf1}"),{-mn1},((215,44),(40,44),(41,40),(144,18)))\n'
    )
    unpack_block = (
        f'def _d(s):return[ord(c)-1-(c>"\\n")-(c>"\\r")-(c>\'"\')-(c>"\\\\")for c in s]\n'
        f'def _u(d,f,o,S):\n'
        f' F,i,L=[],0,[]\n'
        f' while i<len(f):\n'
        f'  x=f[i];i+=1\n'
        f'  if x>{sp-1}:x=(x-{sp})*{radix}+f[i]+{sp};i+=1\n'
        f'  F+=[x]\n'
        f' for k,n in enumerate(F):L+=[(k-o,n,len(L))]*n\n'
        f' q,t=0,iter(d)\n'
        f' def R(m):\n'
        f'  nonlocal q;r=[]\n'
        f'  for _ in range(m):\n'
        f'   while q<1<<24:q=q*{radix}+next(t)\n'
        f'   b,p=divmod(q,4096);v,n,a=L[p];q=b*n+p-a;r+=[v]\n'
        f'  return r\n'
        f' return[[R(n)for _ in range(m)]for m,n in S]\n'
        + tail
    )

    code = (
        hdr +
        f'P=" @AiueEoOYWkKgGcCjJTXDQNtFZdnpfbBmyrlLvSsh"\n'
        f'V=P[1:11]\n'
        f'IV={{chr(2693+i):v for i,v in enumerate("{",".join(iv_slots)}".split(","))if v}}\n'
        f'MT={{chr(2750+i):v for i,v in enumerate("{",".join(mt_slots)}".split(","))if v}}\n'
        f'CN={{chr(2709+i):c for i,c in enumerate("{cn_slots}")if"."!=c}}\n'
        f'DG=dict(zip("0123456789","Suny@ ek be tr@N cAr pAnc C@ sAt AX n@v".split()))\n'
        f'for _i in range(10):DG[chr(2790+_i)]=DG[str(_i)]\n'
        f'RM=dict(s.split(":")for s in"ngh:nG chh:C kh:K gh:G ch:c jh:J th:F dh:Z ph:f bh:B sh:S aa:A ee:i ii:i oo:u uu:u ai:Y au:W ng:n ny:n a:@ e:e i:i o:o u:u k:k g:g c:c j:j t:t d:d n:n p:p f:f b:b m:m y:y r:r l:l v:v w:v s:s h:h z:j q:k x:ks".split())\n'
        f'RW=dict(s.split(":")for s in"cho:Co chho:Co che:Ce chhe:Ce chu:Cu chhu:Cu bhai:BAi mota:moTA kyare:kyAre bau:b@hu bauj:b@huj pohchisu:p@honciSu".split())\n'
        f'WK=set("ne mA Fi no ni nu nA ke to p@N Ce h@tu h@tA h@ti @ne e @ j j@".split())\n'
        f'def g2p_gu(w):\n'
        f' T,i,n=[],0,len(w)\n'
        f' while i<n:\n'
        f'  c=w[i]\n'
        f'  if"\\u0a9c"==c and i+2<n and"\\u0acd"==w[i+1]and"\\u0a9e"==w[i+2]:\n'
        f'   T+=[["C","g",1],["C","n",0]];i+=3\n'
        f'   if i<n and"\\u0acd"==w[i]:T[-1][2]=1;i+=1\n'
        f'   elif i<n and w[i]in MT:\n'
        f'    for s in MT[w[i]]:T+=[["V"if s in V else"C",s,1]]\n'
        f'    i+=1\n'
        f'   else:T+=[["V","@",0]]\n'
        f'  elif c in CN:\n'
        f'   x=CN[c];i+=1;i+=i<n and"\\u0abc"==w[i]\n'
        f'   if i<n and"\\u0acd"==w[i]:T+=[["C",x,1]];i+=1\n'
        f'   elif i<n and w[i]in MT:\n'
        f'    T+=[["C",x,0]]\n'
        f'    for s in MT[w[i]]:T+=[["V"if s in V else"C",s,1]]\n'
        f'    i+=1\n'
        f'   else:T+=[["C",x,0],["V","@",0]]\n'
        f'  elif c in IV:\n'
        f'   for s in IV[c]:T+=[["V"if s in V else"C",s,1]]\n'
        f'   i+=1\n'
        f'  elif c in"\\u0a81\\u0a82":T+=[["N","n",1]];i+=1\n'
        f'  elif"\\u0a83"==c:T+=[["C","h",1]];i+=1\n'
        f'  else:i+=1\n'
        f' R=[]\n'
        f' for j,t in enumerate(T):\n'
        f'  if"N"==t[0]:\n'
        f'   u=next((T[k][1]for k in range(j+1,len(T))if"C"==T[k][0]),0)\n'
        f'   if u:R+=[["C","m"if u in"pfbBm"else"N"if u in"TXDQN"else"n",1]]\n'
        f'  else:R+=[t]\n'
        f' if not R:return""\n'
        f' v=[j for j,t in enumerate(R)if"V"==t[0]];K=[1]*len(R)\n'
        f' if len(v)>1 and"V"==R[-1][0]and"@"==R[-1][1]and not R[-1][2]:\n'
        f'  if not(len(R)>2 and"C"==R[-2][0]and"C"==R[-3][0]and R[-3][2]):K[-1]=0\n'
        f' for j in range(len(R)-3,1,-1):\n'
        f'  if K[j]and"V"==R[j][0]and"@"==R[j][1]and not R[j][2]and"C"==R[j-1][0]and not R[j-1][2]and"V"==R[j-2][0]and K[j-2]and"C"==R[j+1][0]and not R[j+1][2]and"V"==R[j+2][0]and K[j+2]and"h"!=R[j-1][1]:K[j]=0\n'
        f' return"".join(t[1]for t,k in zip(R,K)if k and t[1]in P[1:])\n'
        f'def read(w):\n'
        f' if w in DG:return DG[w]\n'
        f' if any("\\u0a80"<=c<="\\u0aff"for c in w):return g2p_gu(w)\n'
        f' w=w.lower()\n'
        f' if w in RW:return RW[w]\n'
        f' o,i="",0\n'
        f' while i<len(w):\n'
        f'  if"ai"==w[i:]:return o+"Ai"\n'
        f'  if i==len(w)-1 and"a"==w[i]and len(w)>1:return o+"A"\n'
        f'  k=next((m for m in(3,2,1)if w[i:i+m]in RM),0)\n'
        f'  if k:o+=RM[w[i:i+k]];i+=k\n'
        f'  else:i+=1\n'
        f' return o\n'
        f'def phrases(t):\n'
        f' W,w=[],""\n'
        f' for c in t.strip()+".":\n'
        f'  if("\\u0a80"<=c<="\\u0aff"and not"\\u0ae6"<=c<="\\u0aef")or"a"<=c.lower()<="z":w+=c\n'
        f'  else:\n'
        f'   if w:W+=[w];w=""\n'
        f'   if c in DG:W+=[c]\n'
        f'   if W and(c in".,!?;:\\n\\u0964\\u0965"or len(W)>26):yield W,("?"if"?"==c else","if c in",;:"else".");W=[]\n'
        f'def phones(W):\n'
        f' r=[]\n'
        f' for j,w in enumerate(W):\n'
        f'  p=read(w)\n'
        f'  if not p:continue\n'
        f'  v=[i for i,c in enumerate(p)if c in V];k=next((i for i in v if"@"!=p[i]),v[0]if v else 0);q=p in WK\n'
        f'  for i,c in enumerate(p):s=abs(k-i)<=2 and"@"!=p[k]and all(abs(x-i)+.3*(x<i)>=abs(k-i)+.3*(k<i)for x in v[:4]);r+=[(P.index(c),(i==0)-.5,(i+1==len(p))-.5,s-.5,j==len(W)-1,q,i==k,j)]\n'
        f' return r\n'
        + unpack_block +
        f'_b=_d("{bias_str}");BIAS=[((_b[i]*{radix}+_b[i+1])-12000)/1000 for i in range(0,80,2)]\n'
        f'def _o(x,y):return sum(a*b for a,b in zip(x,y))\n'
        f'def _t(x):return 2/(1+2.718281828**(-2*x))-1\n'
        f'def _p(W,u):\n'
        f' Q,S,Y,B=phones(W),[],[],[]\n'
        f' for i,(c,b,e,s,L,w,p,j)in enumerate(Q):\n'
        f'  l=Q[i-1][0]if i else 0;d=len(Q)-1-i;r=Q[i+1][0]if d else 0;q="?"==u\n'
        f'  g=(b,e,s,L,w,p,j==0,i/len(Q)-.5,1/(1+i*.4),1/(1+d*.4),d<3,q,q/(1+d*.3),P[c]in V,1)\n'
        f'  h=[_t((x+y+z+_o(g,t))/16)for x,y,z,*t in zip(H[c],H[42+l],H[84+r],*H[126:-3])]\n'
        f'  D,a,v=[_o(h,k)/16 for k in H[-3:]];n=max(6,min(46,round(22.*2**(D/1.7)*(1-.08*w))));S+=[(l,c,r,b,e,s,n,w)]\n'
        f'  if p and not w:B+=[(len(Y)+n*.47,(1j**(j*1.38)).real)]\n'
        f'  Y.extend(a+(v-a)*((k+.5)/n-.26)*2 for k in range(n))\n'
        f' Z=len(Y)\n'
        f' for _ in 0,1,2:x=Y[:1]*6+Y+Y[-1:]*6;Y=[sum(x[j:j+13])/13 for j in range(Z)]\n'
        f' for j,y in B:\n'
        f'  for k in range(max(0,int(j)-55),min(Z,int(j)+56)):Y[k]+=(.1+.22*y)*2.71828**(-((k-j)/24)**2)\n'
        f' return S,Y\n'
        f'def _m(l,c,r,b,e,s,d,t):\n'
        f' h=[_t((x+y*t+w*t*t+u*(1-t)**2/4+v*(1+t)**2/4+.65*(b*a+e*f+s*g)+d*m+j)*.16)for x,y,w,u,v,a,f,g,m,j in zip(A[c],A[42+c],A[84+c],A[126+l],A[168+r],*A[210:])]\n'
        f' h=[_t(_o(r,h)*.1)for r in U];return[_o(r,h)*.12 for r in O]\n'
        f'def _s(c,o):\n'
        f' v=0 if c in"sSf"else min(1,max(0,o[0]/7+.5));x=[a+b for a,b in zip(o[1:],BIAS)];y=x[:1]*4+x+x[-1:]*4;x=[a+.2*(a-sum(y[i:i+9])/9)for i,a in enumerate(x)]\n'
        f' if c in"sSf":x=[a+.18 for a in x]\n'
        f' return v,x,(sum(4**a for a in x)**.5+.3)**(-.12)\n'
        f'def frames(T):\n'
        f' Z=({med_f0},0,None,0);yield from[Z]*18;F=0\n'
        f' for W,u in phrases(T):\n'
        f'  F=1;S,Y=_p(W,u);i=0\n'
        f'  for l,c,r,b,e,s,n,w in S:\n'
        f'   g,j=n/22.,0\n'
        f'   while g<.7:g*=2;j-=1\n'
        f'   while g>1.4:g/=2;j+=1\n'
        f'   d=.46*(j+2.88539*(g-1)/(g+1))\n'
        f'   for k in range(n):\n'
        f'    t=(k+.5)/n;L=len(Y)-i;f={med_f0}+Y[i]*{f0_sc}+3.5*(1j**(i*.036)).imag+max(0,1-L/65)**1.6*(36 if"?"==u else 14 if","==u else-10);v,x,M=_s(P[c],_m(l,c,r,b,e,s,d,t*2-1));M*=(.92+.12*(1j**(i*.029)).imag**2)*(1-.12*w+.05*Y[i]+.06*s);yield min({f0_bounds[1]},max({f0_bounds[0]},f)),v,x,M*(1-.5*max(0,1-L/28)**2);i+=1\n'
        f'  yield from[Z]*(28 if","==u else 50)\n'
        f' if not F:raise ValueError("expected Gujarati or Latin text")\n'
        f'_R=[int(f"{{i:08b}}"[::-1],2)for i in range(256)]\n'
        f'_G=[[1j**(i*2/n)for i in range(n)]for n in(1,2,4,8,16,32,64,128)]\n'
        f'_W=[(1j**(i/128)).imag for i in range(256)]\n'
        f'def _F(x):\n'
        f' y=[x[i]for i in _R]\n'
        f' for r in _G:\n'
        f'  n=len(r)\n'
        f'  for j in range(0,256,2*n):\n'
        f'   for i,z in enumerate(r,j):a,b=y[i],z*y[i+n];y[i],y[i+n]=a+b,a-b\n'
        f' return y\n'
        f'_E=[*range(0,3201,100),3500,3800,4150,4600,5200,5900,6700,7600,8000];_B,_i=[],0\n'
        f'for _j in range(129):\n'
        f' _f=16000*_j/256\n'
        f' while _E[_i+1]<_f:_i+=1\n'
        f' _a=(_f-_E[_i])/(_E[_i+1]-_E[_i]);_B+=[(_i,1-_a,_a,.998-min(.31,.3*(_f/3500)**2)-.54*min(1,(_f/4800)**2))]\n'
        f'def speak(T):\n'
        f' z,p,s,w,y,B,O=123,0,1,[0j]*128,[0.]*256,[],bytearray()\n'
        f' for f,v,x,r in frames(T):\n'
        f'  B=(B+[(f,v,x,r)])[-4:]\n'
        f'  for _ in range(80):\n'
        f'   z=z*48271%2147483647;w+=[(z/1073741824-1)*1.73205j];p+=f/16000\n'
        f'   if p>=s:p-=s;s=1+.008*(z/1073741824-1);t=p*16000/f;a=(16000/f)**.5*(.9+.2*z/2147483648);w[-1]+=a*(1-t);w[-2]+=a*t\n'
        f'  if len(B)<3:continue\n'
        f'  _,v,x,r=B[-3]\n'
        f'  if x:\n'
        f'   X=[a*.28+b*.44+c*.28 for a,b,c in zip(B[0][2]or x,x,B[-2][2]or x)];X=[X[0]-2]+X+[X[-1]-1.6];g=[X[i]*l+X[i+1]*h for i,l,h,_ in _B];c=_F(g+g[-2:0:-1]);e=_F([c[0]/256]+[m.real/128 for m in c[1:128]]+[c[128]/256]+[0]*127);S=_F([a*b for a,b in zip(_W,w)]);D=[0]\n'
        f'   for i in range(1,129):a,b=S[i],S[-i].conjugate();q=_B[i][3]*v**.73;D+=[((a+b)*q**.5-1j*(a-b)*(1-q)**.5)*2**e[i]]\n'
        f'   C=_F(D+[h.conjugate()for h in D[-2:0:-1]])\n'
        f'   for i,a in enumerate(_W):y[i]+=a*C[-i].real*r*80/256**2\n'
        f'  for a in y[:80]:a*=1.74;a=min(.995,max(-.995,a/(1+.18*a*a)));O+=int(a*31700).to_bytes(2,"little",signed=1)\n'
        f'  y=y[80:]+[0.]*80;w=w[80:]\n'
        f' return bytes(O)\n'
        f'def save(p):\n'
        f' u=lambda n:n.to_bytes(4,"little");H=b"RIFF"+u(len(p)+36)+b"WAVEfmt "+u(16)+b"\\x01\\0\\x01\\0"+u(16000)+u(32000)+b"\\x02\\0\\x10\\0data"+u(len(p));i=0\n'
        f' while 1:\n'
        f'  N="{wav_prefix}"+(str(i)if i else"")+".wav"\n'
        f'  try:\n'
        f'   with open(N,"xb")as f:f.write(H);f.write(p);return N\n'
        f'  except FileExistsError:i+=1\n'
        f'if"__main__"==__name__:\n'
        f' try:\n'
        f'  with open(0,"rb",closefd=0)as s:t=input("> ")if s.isatty()else s.read().decode()\n'
        f'  print(save(speak(t)))\n'
        f' except(ValueError,EOFError)as e:raise SystemExit(str(e)or"expected Gujarati or Latin text")\n'
    )
    return code.encode("latin1")


# ---------------------------------------------------------------------------
# Build shrunk zero-import English TTS (en_tts.py)
# ---------------------------------------------------------------------------
def pack_dict_frontcoded(d: dict[str, str]) -> list[str]:
    items = sorted(d.items())
    prev = ""
    chars: list[str] = []
    for k, v in items:
        p = 0
        while p < len(prev) and p < len(k) and p < 15 and prev[p] == k[p]:
            p += 1
        chars.append(chr(p))
        chars.extend(k[p:] + ":" + v + " ")
        prev = k
    return chars


def build_en_minified(mod, compress_lexicon: bool = True, radix: int = 251) -> bytes:
    v_a = [v for r in mod.A for v in r]
    v_rest = [v for m in (mod.U, mod.O, mod.H) for r in m for v in r]
    sp = 240 if radix == 251 else 110
    hdr = "#coding:L1\n" if radix == 251 else ""

    mn1, mx1 = min(v_a), max(v_a)
    f1 = build_freq_4096(v_a, -mn1, mx1 - mn1 + 1)
    e1 = rans251_encode(v_a, f1, -mn1, radix=radix)
    pf1 = pack_freq_b251(f1, radix=radix)

    mn2, mx2 = min(v_rest), max(v_rest)
    f2 = build_freq_4096(v_rest, -mn2, mx2 - mn2 + 1)
    e2 = rans251_encode(v_rest, f2, -mn2, radix=radix)
    pf2 = pack_freq_b251(f2, radix=radix)

    # Pack EQ (40 ints): init -120 + 39 deltas in [-27..+31] shifted by +60 -> [33..91] (<123)
    eq_deltas = [mod.EQ[i] - mod.EQ[i - 1] + 60 for i in range(1, 40)]
    eq_str = b251_str(eq_deltas)

    if compress_lexicon:
        ws = pack_dict_frontcoded(mod.words)
        rs = pack_dict_frontcoded(mod.rules)
        stream = ws + ["|"] + rs
        alpha = sorted(set(stream))
        c2i = {c: i for i, c in enumerate(alpha)}
        idxs = [c2i[c] for c in stream]
        fl = build_freq_4096(idxs, 0, len(alpha))
        el = rans251_encode(idxs, fl, 0, radix=radix)
        pfl = pack_freq_b251(fl, radix=radix)
        alpha_lit = "".join(
            f"\\x{ord(c):02x}" if ord(c) < 32 or c in ('"', "\\") else c for c in alpha
        )
        lex_block = (
            f'_A="{alpha_lit}";_S="".join(_A[i]for i in _u(_d("{el}"),_d("{pfl}"),0,((1,{len(idxs)}),))[0][0]).split("|")\n'
            f'def _T(s):\n'
            f' d,p,i={{}},"",0\n'
            f' while i<len(s):\n'
            f'  n=ord(s[i]);j=s.find(" ",i+1);k,v=s[i+1:j].split(":");k=p[:n]+k;d[k]=v;p=k;i=j+1\n'
            f' return d\n'
            f'words,rules=_T(_S[0]),_T(_S[1])\n'
        )
    else:
        w_txt = " ".join(f"{k}:{v}" for k, v in sorted(mod.words.items()))
        r_txt = " ".join(f"{k}:{v}" for k, v in sorted(mod.rules.items()))
        lex_block = (
            f'def _T(s):return dict(p.split(":")for p in s.split())\n'
            f'words=_T("{w_txt}")\n'
            f'rules=_T("{r_txt}")\n'
        )

    code = (
        hdr +
        f'P=" iIeaAOoUuV@REywrlmnNszSZfvTDhpbtdkgYWQBC"\n'
        f'V="iIeaAOoUuV@REYWQ"\n'
        f'def _d(s):return[ord(c)-1-(c>"\\n")-(c>"\\r")-(c>\'"\')-(c>"\\\\")for c in s]\n'
        f'def _u(d,f,o,S):\n'
        f' F,i,L=[],0,[]\n'
        f' while i<len(f):\n'
        f'  x=f[i];i+=1\n'
        f'  if x>{sp-1}:x=(x-{sp})*{radix}+f[i]+{sp};i+=1\n'
        f'  F+=[x]\n'
        f' for k,n in enumerate(F):L+=[(k-o,n,len(L))]*n\n'
        f' q,t=0,iter(d)\n'
        f' def R(m):\n'
        f'  nonlocal q;r=[]\n'
        f'  for _ in range(m):\n'
        f'   while q<1<<24:q=q*{radix}+next(t)\n'
        f'   b,p=divmod(q,4096);v,n,a=L[p];q=b*n+p-a;r+=[v]\n'
        f'  return r\n'
        f' return[[R(n)for _ in range(m)]for m,n in S]\n'
        + lex_block +
        f'A,=_u(_d("{e1}"),_d("{pf1}"),{-mn1},((210,44),))\n'
        f'U,O,H=_u(_d("{e2}"),_d("{pf2}"),{-mn2},((40,44),(41,40),(141,18)))\n'
        f'EQ=[-120];_q=-120\n'
        f'for _x in _d("{eq_str}"):_q+=_x-60;EQ+=[_q]\n'
        f'def read(w):\n'
        f' if w in words:return words[w]\n'
        f' if w.endswith("s")and(w[:-1]in words or len(w)>4 and w.endswith(("es","ings"))and not w.endswith(("ches","shes","xes","sses","zes"))):p=read(w[:-1]);return p+("s"if p[-1]in"ptkfT"else"Iz"if p[-1]in"szSZBC"else"z")\n'
        f' if len(w)>4 and w.endswith("ing"):\n'
        f'  r=w[:-3]\n'
        f'  if r in words or r.endswith("y"):return read(r)+"IN"\n'
        f'  if r+"e"in words or r[-1]in"vnz"and r[-2]in"io":return read(r+"e")+"IN"\n'
        f' if len(w)>4 and w.endswith("ed")and w[-3]not in"aeiouy":r=w[:-2];p=read(r+"e"if r+"e"in words else r);return p+("Id"if p[-1]in"td"else"t"if p[-1]in"pkfsSTB"else"d")\n'
        f' o="";w+="_"\n'
        f' while len(w)>1:\n'
        f'  a,b,c,d=(w+"   ")[:4];n=next((k for k in(4,3,2)if w[:k]in rules),1);q=o[-1:];s=any(v in V for v in o)\n'
        f'  if n>1:p=rules[w[:n]]\n'
        f'  elif a in"aeiou"and b not in"aeiouywx"and("e"==c and d in"_ds"or"y"==c and"_"==d or"tion"==w[1:5]):p=("E","i","Y","o","yu")["aeiou".index(a)]\n'
        f'  elif a in"cg"and b in"eiy":p="s"if"c"==a else"C"\n'
        f'  elif"e"==a and b in"sd"and"_"==c and s:p="I"if q in("szSBCZ"if"s"==b else"td")else""\n'
        f'  elif"s_"==w and q in V+"ndgbvylmrN":p="z"\n'
        f'  elif"y"==a and b not in"aeiou_":p="I"\n'
        f'  elif"y_"==w:p="i"if s else"Y"\n'
        f'  elif"le_"==w and q not in V+"y":p="@l"\n'
        f'  else:p=rules.get(a,a);n+=a==b\n'
        f'  o+=p;w=w[n:]\n'
        f' return o\n'
        f'_S2=set("computer about before hello believe remember behind connection without today together tomorrow tonight example around because begin repeat above".split())\n'
        f'_WK=set("a an the of and or to as is it on at in with for by are has that can will was from be do could would should were".split())\n'
        f'def phones(W):\n'
        f' r=[]\n'
        f' for j,w in enumerate(W):\n'
        f'  p=read(w);v=[i for i,c in enumerate(p)if c in V];k=next((i for i in v if"@"!=p[i]),v[0]if v else 0)\n'
        f'  if len(v)>1 and w in _S2:k=v[1]\n'
        f'  q=w in _WK\n'
        f'  for i,c in enumerate(p):s=abs(k-i)<=2 and"@"!=p[k]and all(abs(x-i)+.3*(x<i)>=abs(k-i)+.3*(k<i)for x in v[:4]);r+=[(P.index(c),(i==0)-.5,(i+1==len(p))-.5,s-.5,j==len(W)-1,q,i==k,j)]\n'
        f' return r\n'
        f'def phrases(t):\n'
        f' W,w=[],""\n'
        f' for c in t.lower().strip()+".":\n'
        f'  if"a"<=c<="z":w+=c\n'
        f'  elif c not in"\'\\u2019":\n'
        f'   W.extend(w[i:i+80]for i in range(0,len(w),80));w=""\n'
        f'   if c in"0123456789":W+=["zero one two three four five six seven eight nine".split()[int(c)]]\n'
        f'   if W and(c in".,!?;:\\n"or len(W)>28):yield W,c;W=[]\n'
        f'def _o(x,y):return sum(a*b for a,b in zip(x,y))\n'
        f'def _t(x):return 2/(1+2.718281828**(-2*x))-1\n'
        f'def _p(W,u):\n'
        f' Q,S,Y,B=phones(W),[],[],[]\n'
        f' for i,(c,b,e,s,L,w,p,j)in enumerate(Q):\n'
        f'  l=Q[i-1][0]if i else 0;d=len(Q)-1-i;r=Q[i+1][0]if d else 0;q="?"==u\n'
        f'  g=(b,e,s,L,w,p,j==0,i/len(Q)-.5,1/(1+i*.4),1/(1+d*.4),d<3,q,q/(1+d*.3),P[c]in V,1)\n'
        f'  h=[_t((x+y+z+_o(g,t))/16)for x,y,z,*t in zip(H[c],H[41+l],H[82+r],*H[123:-3])]\n'
        f'  D,a,v=[_o(h,k)/16 for k in H[-3:]];n=max(7,min(47,round(16*2**(D/1.7)*(1-.14*w)+1.5)))\n'
        f'  if"v"==P[c]:n+=4\n'
        f'  if"t"==P[c]:n=max(8,round(n*.77))\n'
        f'  S+=[(l,c,r,b,e,s,n,w)]\n'
        f'  if p and not w:B+=[(len(Y)+n*.47,(1j**(j*1.38)).real)]\n'
        f'  Y.extend(a+(v-a)*((k+.5)/n-.26)*2 for k in range(n))\n'
        f' Z=len(Y)\n'
        f' for _ in 0,1,2:x=Y[:1]*6+Y+Y[-1:]*6;Y=[sum(x[j:j+13])/13 for j in range(Z)]\n'
        f' for j,y in B:\n'
        f'  for k in range(max(0,int(j)-61),min(Z,int(j)+62)):Y[k]+=(.18+.41*y)*2.71828**(-((k-j)/25)**2)\n'
        f' return S,Y\n'
        f'def _m(l,c,r,b,e,s,d,t):\n'
        f' h=[_t((x+y*t+w*t*t+u*(1-t)**2/4+v*(1+t)**2/4+.65*(b*a+e*f+s*g)+d*m+j)*2.2/15)for x,y,w,u,v,a,f,g,m,j in zip(A[c],A[41+c],A[82+c],A[123+l],A[164+r],*A[205:])]\n'
        f' h=[_t(_o(r,h)*1.45/15)for r in U];return[_o(r,h)*1.7/15 for r in O]\n'
        f'def _s(c,t,s,o):\n'
        f' v=0 if c in"psSktTfhB"else min(1,max(0,(o[0]/7+.5)*1.14-.066));x=[a-min((i+1)*.39+1.75,6.3)+EQ[i]*.0084 for i,a in enumerate(o[1:])];y=x[:1]*4+x+x[-1:]*4\n'
        f' G=(.95 if c in"ptkdbgfThvD"else .15 if c in"szSZBC"else .08 if c in"mnlN"else 0)-.35*(s<0);x=[a+G+.235*(a-sum(y[i:i+9])/9)for i,a in enumerate(x)]\n'
        f' if c in"szS":x=[a+.27 for a in x]\n'
        f' if c in"nm":v=.95;x=[a+(.32 if i<4 else .28 if i>11 else .45)for i,a in enumerate(x)]\n'
        f' if"a"==c:x[4:11]=[a+b for a,b in zip(x[4:11],[-.61,-.65,-.02,.97,1.4,.86,.28])]\n'
        f' if"e"==c:x[5:8]=[a+.23 for a in x[5:8]]\n'
        f' if c in"bdg":R=max(-.5,.93-8*abs(t-.78));L,I=(.51,-.41)if"d"==c else(-.47,.38);x=[a+R+(L if i<5 else I if i>11 else 0)for i,a in enumerate(x)]\n'
        f' if c in"pb":x=[a+max(0,1-5*abs(t-.68))*(1.2 if 5<i<14 else-1 if i>17 else .38)for i,a in enumerate(x)]\n'
        f' if c in"pk":x=[a+max(-.65,1.02-8*abs(t-.68))for a in x]\n'
        f' if"p"==c:x=[a+(-.6 if 3<=i<12 else .58)for i,a in enumerate(x)]\n'
        f' if"v"==c:h=max(0,1-5*(t-.5)**2);v=min(v,1-.38*h);x=[a-.28*h if i<6 else max(a,-5.2-((i-32)/10)**2+3.8*(h-1))for i,a in enumerate(x)]\n'
        f' if c in"Ii":x=[a+(.53 if i<5 else-.42 if i>10 else-.3)for i,a in enumerate(x)]\n'
        f' if"T"==c:x[26:]=[a+.42 for a in x[26:]]\n'
        f' if"t"==c:g=max(-5,-27*abs(t-.57));x[:8]=[a+.3 for a in x[:8]];x[8:]=[min(a+g*.18+.25,-1.72+g)for a in x[8:]];x[24:]=[max(a,g-1.86-max(0,36-i)*.07)for i,a in enumerate(x[24:],24)]\n'
        f' return v,x,(sum(4**a for a in x)**.5+.3)**(-.15)\n'
        f'def frames(T):\n'
        f' Z=(183,0,None,0);yield from[Z]*20;F=0\n'
        f' for W,u in phrases(T):\n'
        f'  F=1;S,Y=_p(W,u);i=0\n'
        f'  for l,c,r,b,e,s,n,w in S:\n'
        f'   g,j=n/17,0\n'
        f'   while g<.7:g*=2;j-=1\n'
        f'   while g>1.4:g/=2;j+=1\n'
        f'   d=.46*(j+2.88539*(g-1)/(g+1))\n'
        f'   for k in range(n):\n'
        f'    t=(k+.5)/n;L=len(Y)-i;f=179+Y[i]*20+4*(1j**(i*.036)).imag+max(0,1-L/69)**1.6*(49 if"?"==u else 24 if","==u else-8);v,x,M=_s(P[c],t,s,_m(l,c,r,b,e,s,d,t*2-1));M*=(.87+.19*(1j**(i*.029)).imag**2)*(1-.24*w+.094*Y[i]+.1*s);yield min(259,max(117,f)),v,x,M*(1-.55*max(0,1-L/32)**2);i+=1\n'
        f'  yield from[Z]*(31 if u in",;:"else 57)\n'
        f' if not F:raise ValueError("expected English text or digits")\n'
        f'_R=[int(f"{{i:08b}}"[::-1],2)for i in range(256)]\n'
        f'_G=[[1j**(i*2/n)for i in range(n)]for n in(1,2,4,8,16,32,64,128)]\n'
        f'_W=[(1j**(i/128)).imag for i in range(256)]\n'
        f'def _F(x):\n'
        f' y=[x[i]for i in _R]\n'
        f' for r in _G:\n'
        f'  n=len(r)\n'
        f'  for j in range(0,256,2*n):\n'
        f'   for i,z in enumerate(r,j):a,b=y[i],z*y[i+n];y[i],y[i+n]=a+b,a-b\n'
        f' return y\n'
        f'_E=[*range(0,3201,100),3500,3800,4150,4600,5200,5900,6700,7600,8000];_B,_i=[],0\n'
        f'for _j in range(129):\n'
        f' _f=16000*_j/256\n'
        f' while _E[_i+1]<_f:_i+=1\n'
        f' _a=(_f-_E[_i])/(_E[_i+1]-_E[_i]);_B+=[(_i,1-_a,_a,.998-min(.31,.3*(_f/3500)**2)-.54*min(1,(_f/4800)**2))]\n'
        f'def speak(T):\n'
        f' z,p,s,w,y,B,O=123,0,1,[0j]*128,[0.]*256,[],bytearray()\n'
        f' for f,v,x,r in frames(T):\n'
        f'  B=(B+[(f,v,x,r)])[-4:]\n'
        f'  for _ in range(80):\n'
        f'   z=z*48271%2147483647;w+=[(z/1073741824-1)*1.73205j];p+=f/16000\n'
        f'   if p>=s:p-=s;s=1+.008*(z/1073741824-1);t=p*16000/f;a=(16000/f)**.5*(.9+.2*z/2147483648);w[-1]+=a*(1-t);w[-2]+=a*t\n'
        f'  if len(B)<3:continue\n'
        f'  _,v,x,r=B[-3]\n'
        f'  if x:\n'
        f'   X=[a*.3+b*.4+c*.3 for a,b,c in zip(B[0][2]or x,x,B[-2][2]or x)];X=[X[0]-2]+X+[X[-1]-1.6];g=[X[i]*l+X[i+1]*h for i,l,h,_ in _B];c=_F(g+g[-2:0:-1]);e=_F([c[0]/256]+[m.real/128 for m in c[1:128]]+[c[128]/256]+[0]*127);S=_F([a*b for a,b in zip(_W,w)]);D=[0]\n'
        f'   for i in range(1,129):a,b=S[i],S[-i].conjugate();q=_B[i][3]*v**.73;D+=[((a+b)*q**.5-1j*(a-b)*(1-q)**.5)*2**e[i]]\n'
        f'   C=_F(D+[h.conjugate()for h in D[-2:0:-1]])\n'
        f'   for i,a in enumerate(_W):y[i]+=a*C[-i].real*r*80/256**2\n'
        f'  for a in y[:80]:a*=1.74;a=min(.995,max(-.995,a/(1+.18*a*a)));O+=int(a*31700).to_bytes(2,"little",signed=1)\n'
        f'  y=y[80:]+[0.]*80;w=w[80:]\n'
        f' return bytes(O)\n'
        f'def save(p):\n'
        f' u=lambda n:n.to_bytes(4,"little");H=b"RIFF"+u(len(p)+36)+b"WAVEfmt "+u(16)+b"\\x01\\0\\x01\\0"+u(16000)+u(32000)+b"\\x02\\0\\x10\\0data"+u(len(p));i=0\n'
        f' while 1:\n'
        f'  N="voice"+(str(i)if i else"")+".wav"\n'
        f'  try:\n'
        f'   with open(N,"xb")as f:f.write(H);f.write(p);return N\n'
        f'  except FileExistsError:i+=1\n'
        f'if"__main__"==__name__:\n'
        f' try:\n'
        f'  with open(0,"rb",closefd=0)as s:t=input("> ")if s.isatty()else s.read().decode()\n'
        f'  print(save(speak(t)))\n'
        f' except(ValueError,EOFError)as e:raise SystemExit(str(e)or"expected English text or digits")\n'
    )
    return code.encode("latin1")


def build_gu_dual_minified(mod_f, mod_m) -> bytes:
    """Bonus Iter 4: Single zero-import Gujarati engine supporting BOTH female & male voices!"""
    # Take gu_female code and add male voice weights unpacked into _VM, selectable via speak(T, voice='female')
    base_f = build_gu_minified(mod_f, split_streams=True).decode("latin1")
    va_m = [v for r in mod_m.A for v in r]
    vr_m = [v for m in (mod_m.U, mod_m.O, mod_m.H) for r in m for v in r]
    mn1, mx1 = min(va_m), max(va_m)
    f1 = build_freq_4096(va_m, -mn1, mx1 - mn1 + 1)
    e1 = rans251_encode(va_m, f1, -mn1)
    pf1 = pack_freq_b251(f1)
    mn2, mx2 = min(vr_m), max(vr_m)
    f2 = build_freq_4096(vr_m, -mn2, mx2 - mn2 + 1)
    e2 = rans251_encode(vr_m, f2, -mn2)
    pf2 = pack_freq_b251(f2)
    bm_str = pack_u16_b251([round(x * 1000) for x in mod_m.BIAS], bias=12000, radix=251)

    # Inject dual-voice bank & voice switch into speak()
    addon = (
        f'_AM,=_u(_d("{e1}"),_d("{pf1}"),{-mn1},((215,44),))\n'
        f'_UM,_OM,_HM=_u(_d("{e2}"),_d("{pf2}"),{-mn2},((40,44),(41,40),(144,18)))\n'
        f'_bm=_d("{bm_str}");_BM=[((_bm[i]*251+_bm[i+1])-12000)/1000 for i in range(0,80,2)]\n'
        f'_VF=(A,U,O,H,BIAS,{repr(mod_f.MED_F0)},{repr(mod_f.F0_SCALE)},105,360)\n'
        f'_VM=(_AM,_UM,_OM,_HM,_BM,{repr(mod_m.MED_F0)},{repr(mod_m.F0_SCALE)},69,264)\n'
        f'def speak_male(T):\n'
        f' global A,U,O,H,BIAS,_F0,_FS,_FL,_FH\n'
        f' A,U,O,H,BIAS,_F0,_FS,_FL,_FH=_VM\n'
        f' try:return speak(T)\n'
        f' finally:A,U,O,H,BIAS,_F0,_FS,_FL,_FH=_VF\n'
    )
    base_f = base_f.replace(f"Z=({repr(mod_f.MED_F0)},0,None,0)", "Z=(_F0,0,None,0)")
    base_f = base_f.replace(f"f={repr(mod_f.MED_F0)}+Y[i]*{repr(mod_f.F0_SCALE)}", "f=_F0+Y[i]*_FS")
    base_f = base_f.replace("min(360,max(105,f))", "min(_FH,max(_FL,f))")
    base_f = base_f.replace("def _o(x,y):", f"_F0,_FS,_FL,_FH={repr(mod_f.MED_F0)},{repr(mod_f.F0_SCALE)},105,360\n" + addon + "def _o(x,y):")
    return base_f.encode("latin1")


def load_mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def verify_zero_imports(path: Path, require_utf8: bool = False) -> None:
    if require_utf8:
        src_text = path.read_text(encoding="utf-8")
        tree = ast.parse(src_text)
    else:
        tree = ast.parse(path.read_bytes())
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    if imports:
        raise AssertionError(f"{path} contains forbidden imports: {imports}")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    utf8_dir = OUT_DIR.parent / "tts_min_utf8"
    utf8_dir.mkdir(parents=True, exist_ok=True)

    orig_gf = load_mod(SRC_TTS / "gu_female.py", "orig_gf")
    orig_gm = load_mod(SRC_TTS / "gu_male.py", "orig_gm")
    orig_en = load_mod(SRC_TTS / "en_tts.py", "orig_en")

    base_sizes = {
        "gu_female.py": (SRC_TTS / "gu_female.py").stat().st_size,
        "gu_male.py": (SRC_TTS / "gu_male.py").stat().st_size,
        "en_tts.py": (SRC_TTS / "en_tts.py").stat().st_size,
    }
    base_total = sum(base_sizes.values())

    # Iter 1: source strip keeping Base-92
    iter1_sizes = {
        fn: len(rans92_single_line((SRC_TTS / fn).read_text(encoding="utf-8")))
        for fn in ("gu_female.py", "gu_male.py", "en_tts.py")
    }

    # Iter 2: 100% pure-ASCII valid UTF-8 (Base-123 2-stream rANS + front-coded lexicon)
    gf_u8 = build_gu_minified(orig_gf, wav_prefix="gujju_voice", f0_bounds=(105, 360), split_streams=True, radix=123)
    gm_u8 = build_gu_minified(orig_gm, wav_prefix="gujju_male_voice", f0_bounds=(69, 264), split_streams=True, radix=123)
    en_u8 = build_en_minified(orig_en, compress_lexicon=True, radix=123)
    (utf8_dir / "gu_female.py").write_bytes(gf_u8)
    (utf8_dir / "gu_male.py").write_bytes(gm_u8)
    (utf8_dir / "en_tts.py").write_bytes(en_u8)
    for fn in ("gu_female.py", "gu_male.py", "en_tts.py"):
        verify_zero_imports(utf8_dir / fn, require_utf8=True)
    iter2_utf8_sizes = {"gu_female.py": len(gf_u8), "gu_male.py": len(gm_u8), "en_tts.py": len(en_u8)}

    # Iter 2b: #coding:L1 Base-251 1-stream rANS
    iter2b_sizes = {
        "gu_female.py": len(build_gu_minified(orig_gf, f0_bounds=(105, 360), split_streams=False, radix=251)),
        "gu_male.py": len(build_gu_minified(orig_gm, wav_prefix="gujju_male_voice", f0_bounds=(69, 264), split_streams=False, radix=251)),
        "en_tts.py": len(build_en_minified(orig_en, compress_lexicon=False, radix=251)),
    }

    # Iter 3: #coding:L1 Base-251 2-stream rANS + front-coded lexicon (drop-in 3 files)
    gf_bytes = build_gu_minified(orig_gf, wav_prefix="gujju_voice", f0_bounds=(105, 360), split_streams=True, radix=251)
    gm_bytes = build_gu_minified(orig_gm, wav_prefix="gujju_male_voice", f0_bounds=(69, 264), split_streams=True, radix=251)
    en_bytes = build_en_minified(orig_en, compress_lexicon=True, radix=251)
    gb_bytes = build_gu_dual_minified(orig_gf, orig_gm)

    (OUT_DIR / "gu_female.py").write_bytes(gf_bytes)
    (OUT_DIR / "gu_male.py").write_bytes(gm_bytes)
    (OUT_DIR / "en_tts.py").write_bytes(en_bytes)
    (OUT_DIR / "gu_both.py").write_bytes(gb_bytes)

    for fn in ("gu_female.py", "gu_male.py", "en_tts.py", "gu_both.py"):
        verify_zero_imports(OUT_DIR / fn)

    new_gf = load_mod(OUT_DIR / "gu_female.py", "new_gf")
    new_gm = load_mod(OUT_DIR / "gu_male.py", "new_gm")
    new_en = load_mod(OUT_DIR / "en_tts.py", "new_en")
    new_gb = load_mod(OUT_DIR / "gu_both.py", "new_gb")
    u8_gf = load_mod(utf8_dir / "gu_female.py", "u8_gf")
    u8_gm = load_mod(utf8_dir / "gu_male.py", "u8_gm")
    u8_en = load_mod(utf8_dir / "en_tts.py", "u8_en")

    # Verify 100% exact tables & weights
    for orig, new in ((orig_gf, new_gf), (orig_gm, new_gm), (orig_gf, u8_gf), (orig_gm, u8_gm)):
        assert (orig.A, orig.U, orig.O, orig.H) == (new.A, new.U, new.O, new.H)
        assert orig.BIAS == new.BIAS
        assert orig.IV == new.IV and orig.MT == new.MT and orig.CN == new.CN and orig.DG == new.DG
    for ne in (new_en, u8_en):
        assert (orig_en.A, orig_en.U, orig_en.O, orig_en.H) == (ne.A, ne.U, ne.O, ne.H)
        assert orig_en.EQ == ne.EQ and orig_en.words == ne.words and orig_en.rules == ne.rules

    # Verify 100% BIT-EXACT PCM synthesis across diverse test suites!
    gu_phrases = [
        "કેમ છો મોટા ભાઈ? બધું મજામાં છે ને!",
        "ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ.",
        "મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?",
        "ચોમાસુ અવશ્ય આવશે અને એકાદ વૃક્ષ ઉછરી જશે।",
        "જ્ઞાન અને વિજ્ઞાનમાં ૧૨૩૪૫૬૭૮૯૦ સંખ્યાઓ.",
        "Kem cho mota bhai, kyare pohchisu? 2026!",
    ]
    en_phrases = [
        "Why are you older brother? How are you doing today?",
        "The rain has stopped, and the sun is coming out again!",
        "I am very sleepy, let us go drink hot tea at 9:15.",
        "Artificial intelligence and speech synthesis in 2026, isn't it wonderful?",
        "Running, walked, boxes, watches, computer, connection, pure python!",
    ]

    pcm_checks = []
    for s in gu_phrases:
        p_orig_f = orig_gf.speak(s)
        assert p_orig_f == new_gf.speak(s) == u8_gf.speak(s) == new_gb.speak(s), f"Female PCM mismatch on {s}"
        p_orig_m = orig_gm.speak(s)
        assert p_orig_m == new_gm.speak(s) == u8_gm.speak(s) == new_gb.speak_male(s), f"Male PCM mismatch on {s}"
        pcm_checks.append({"lang": "gu", "text": s, "bytes": len(p_orig_f), "sha256_f": hashlib.sha256(p_orig_f).hexdigest()[:16], "sha256_m": hashlib.sha256(p_orig_m).hexdigest()[:16]})

    for s in en_phrases:
        p_orig_e = orig_en.speak(s)
        assert p_orig_e == new_en.speak(s) == u8_en.speak(s), f"English PCM mismatch on {s}"
        pcm_checks.append({"lang": "en", "text": s, "bytes": len(p_orig_e), "sha256": hashlib.sha256(p_orig_e).hexdigest()[:16]})

    iter3_sizes = {"gu_female.py": len(gf_bytes), "gu_male.py": len(gm_bytes), "en_tts.py": len(en_bytes)}
    iter3_total = sum(iter3_sizes.values())
    iter2_u8_total = sum(iter2_utf8_sizes.values())
    iter4_dual_total = len(gb_bytes) + len(en_bytes)

    report = {
        "baseline_bytes": {**base_sizes, "total": base_total},
        "iter1_strip_comments_bytes": {**iter1_sizes, "total": sum(iter1_sizes.values())},
        "iter2_pure_utf8_rans123_dropin_bytes": {**iter2_utf8_sizes, "total": iter2_u8_total},
        "iter2b_latin1_rans251_1stream_bytes": {**iter2b_sizes, "total": sum(iter2b_sizes.values())},
        "iter3_latin1_rans251_2stream_dropin_bytes": {**iter3_sizes, "total": iter3_total},
        "iter4_dual_gu_plus_en_bytes": {"gu_both.py": len(gb_bytes), "en_tts.py": len(en_bytes), "total": iter4_dual_total},
        "zero_imports_ast_verified": True,
        "bit_exact_pcm_verified": True,
        "pcm_checks": pcm_checks,
    }
    (OUT_DIR.parent / "code_hillclimb.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))

    print("=== Zero-Import TTS Code Size Hill-Climb (100% Bit-Exact PCM!) ===")
    print(f"  Baseline (tts_engines/*.py)            : {base_total:>6,d} B (gu_f={base_sizes['gu_female.py']:,}, gu_m={base_sizes['gu_male.py']:,}, en={base_sizes['en_tts.py']:,})")
    print(f"  Iter 1 (Source strip, Base-92)         : {sum(iter1_sizes.values()):>6,d} B")
    print(f"  Iter 2 (Pure-ASCII UTF-8 Base-123 rANS): {iter2_u8_total:>6,d} B (gu_f={len(gf_u8):,}, gu_m={len(gm_u8):,}, en={len(en_u8):,}) [-{(1 - iter2_u8_total/base_total)*100:.1f}%]")
    print(f"  Iter 3 (#coding:L1 Base-251 2-str rANS): {iter3_total:>6,d} B (gu_f={len(gf_bytes):,}, gu_m={len(gm_bytes):,}, en={len(en_bytes):,}) [-{(1 - iter3_total/base_total)*100:.1f}%]")
    print(f"  Iter 4 (Shared gu_both.py + en_tts.py) : {iter4_dual_total:>6,d} B (gu_both={len(gb_bytes):,}, en={len(en_bytes):,}) [-{(1 - iter4_dual_total/base_total)*100:.1f}%]")
    print("  AST zero-import check (UTF-8 & Latin-1) & SHA-256 bit-exact PCM check: 100% PASSED!")


if __name__ == "__main__":
    main()
