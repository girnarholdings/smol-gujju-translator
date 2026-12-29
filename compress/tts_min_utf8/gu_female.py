P=" @AiueEoOYWkKgGcCjJTXDQNtFZdnpfbBmyrlLvSsh"
V=P[1:11]
IV={chr(2693+i):v for i,v in enumerate("@,A,i,i,u,u,ru,,E,,e,Y,O,,o,W".split(","))if v}
MT={chr(2750+i):v for i,v in enumerate("A,i,i,u,u,ru,ru,E,,e,Y,O,,o,W".split(","))if v}
CN={chr(2709+i):c for i,c in enumerate("kKgGncCjJnTXDQNtFdZn.pfbBmyr.lL.vSSsh")if"."!=c}
DG=dict(zip("0123456789","Suny@ ek be tr@N cAr pAnc C@ sAt AX n@v".split()))
for _i in range(10):DG[chr(2790+_i)]=DG[str(_i)]
RM=dict(s.split(":")for s in"ngh:nG chh:C kh:K gh:G ch:c jh:J th:F dh:Z ph:f bh:B sh:S aa:A ee:i ii:i oo:u uu:u ai:Y au:W ng:n ny:n a:@ e:e i:i o:o u:u k:k g:g c:c j:j t:t d:d n:n p:p f:f b:b m:m y:y r:r l:l v:v w:v s:s h:h z:j q:k x:ks".split())
RW=dict(s.split(":")for s in"cho:Co chho:Co che:Ce chhe:Ce chu:Cu chhu:Cu bhai:BAi mota:moTA kyare:kyAre bau:b@hu bauj:b@huj pohchisu:p@honciSu".split())
WK=set("ne mA Fi no ni nu nA ke to p@N Ce h@tu h@tA h@ti @ne e @ j j@".split())
def g2p_gu(w):
 T,i,n=[],0,len(w)
 while i<n:
  c=w[i]
  if"\u0a9c"==c and i+2<n and"\u0acd"==w[i+1]and"\u0a9e"==w[i+2]:
   T+=[["C","g",1],["C","n",0]];i+=3
   if i<n and"\u0acd"==w[i]:T[-1][2]=1;i+=1
   elif i<n and w[i]in MT:
    for s in MT[w[i]]:T+=[["V"if s in V else"C",s,1]]
    i+=1
   else:T+=[["V","@",0]]
  elif c in CN:
   x=CN[c];i+=1;i+=i<n and"\u0abc"==w[i]
   if i<n and"\u0acd"==w[i]:T+=[["C",x,1]];i+=1
   elif i<n and w[i]in MT:
    T+=[["C",x,0]]
    for s in MT[w[i]]:T+=[["V"if s in V else"C",s,1]]
    i+=1
   else:T+=[["C",x,0],["V","@",0]]
  elif c in IV:
   for s in IV[c]:T+=[["V"if s in V else"C",s,1]]
   i+=1
  elif c in"\u0a81\u0a82":T+=[["N","n",1]];i+=1
  elif"\u0a83"==c:T+=[["C","h",1]];i+=1
  else:i+=1
 R=[]
 for j,t in enumerate(T):
  if"N"==t[0]:
   u=next((T[k][1]for k in range(j+1,len(T))if"C"==T[k][0]),0)
   if u:R+=[["C","m"if u in"pfbBm"else"N"if u in"TXDQN"else"n",1]]
  else:R+=[t]
 if not R:return""
 v=[j for j,t in enumerate(R)if"V"==t[0]];K=[1]*len(R)
 if len(v)>1 and"V"==R[-1][0]and"@"==R[-1][1]and not R[-1][2]:
  if not(len(R)>2 and"C"==R[-2][0]and"C"==R[-3][0]and R[-3][2]):K[-1]=0
 for j in range(len(R)-3,1,-1):
  if K[j]and"V"==R[j][0]and"@"==R[j][1]and not R[j][2]and"C"==R[j-1][0]and not R[j-1][2]and"V"==R[j-2][0]and K[j-2]and"C"==R[j+1][0]and not R[j+1][2]and"V"==R[j+2][0]and K[j+2]and"h"!=R[j-1][1]:K[j]=0
 return"".join(t[1]for t,k in zip(R,K)if k and t[1]in P[1:])
def read(w):
 if w in DG:return DG[w]
 if any("\u0a80"<=c<="\u0aff"for c in w):return g2p_gu(w)
 w=w.lower()
 if w in RW:return RW[w]
 o,i="",0
 while i<len(w):
  if"ai"==w[i:]:return o+"Ai"
  if i==len(w)-1 and"a"==w[i]and len(w)>1:return o+"A"
  k=next((m for m in(3,2,1)if w[i:i+m]in RM),0)
  if k:o+=RM[w[i:i+k]];i+=k
  else:i+=1
 return o
def phrases(t):
 W,w=[],""
 for c in t.strip()+".":
  if("\u0a80"<=c<="\u0aff"and not"\u0ae6"<=c<="\u0aef")or"a"<=c.lower()<="z":w+=c
  else:
   if w:W+=[w];w=""
   if c in DG:W+=[c]
   if W and(c in".,!?;:\n\u0964\u0965"or len(W)>26):yield W,("?"if"?"==c else","if c in",;:"else".");W=[]
def phones(W):
 r=[]
 for j,w in enumerate(W):
  p=read(w)
  if not p:continue
  v=[i for i,c in enumerate(p)if c in V];k=next((i for i in v if"@"!=p[i]),v[0]if v else 0);q=p in WK
  for i,c in enumerate(p):s=abs(k-i)<=2 and"@"!=p[k]and all(abs(x-i)+.3*(x<i)>=abs(k-i)+.3*(k<i)for x in v[:4]);r+=[(P.index(c),(i==0)-.5,(i+1==len(p))-.5,s-.5,j==len(W)-1,q,i==k,j)]
 return r
def _d(s):return[ord(c)-1-(c>"\n")-(c>"\r")-(c>'"')-(c>"\\")for c in s]
def _u(d,f,o,S):
 F,i,L=[],0,[]
 while i<len(f):
  x=f[i];i+=1
  if x>109:x=(x-110)*123+f[i]+110;i+=1
  F+=[x]
 for k,n in enumerate(F):L+=[(k-o,n,len(L))]*n
 q,t=0,iter(d)
 def R(m):
  nonlocal q;r=[]
  for _ in range(m):
   while q<1<<24:q=q*123+next(t)
   b,p=divmod(q,4096);v,n,a=L[p];q=b*n+p-a;r+=[v]
  return r
 return[[R(n)for _ in range(m)]for m,n in S]
A,=_u(_d("e%YxKZB<|M)U7MTMs:MG2yk/%Q!X0x :T.{EzmEM`P# +?^Ij iM&<j0p!q Jb^U`7:W#CtRqO~As)wctGu5Z!Lz1^ObQ?)e=4YVhiW1	Sry;dR{kapLv.4Mq@yp)Tg<bK:f|g1R~]ciR_NUXA&fC^qdT{cD`O;)kE=Lz(IkN))3W5}zB,3$8 kbzejP)2:'i5x~UUh1IGVM tMZGllZ-,`T%@xhZB	O(*(88&iXe*nl9=(W=RCrA0)HNB@h$;?TCK~UwIe1vJ|:cf|yA SlJ2}Ej^{RAa$R<'/2i_#AzViBK@BKN&{_9Z{6	7e?TSFmKoAZ P2$j(IPF@n!YScl!L?}P	!dC+#^0mgi0YE0{Wt3-|pOkD77o'=&&H:N	jvg<<$,)n+lE}WRj#J[)u aGs 4'$Jtz!K}IL'XS+v6tKo0iE{7X*wo;v##{2)Y&2T+Y3;`bqj>[W_~+nN-A(m{+imcZ3)97)c@bd`1b~}dU$U{b.R2	8cioXW^%aX0z3cM)baLP21*Q(gR9kV|<Q?9Pggyv.+OOYrm|W8~{}j,:Hf,Mh|:DZ*@ZM>t6RC<osBAL^O2R`5{k?S=mye2e,RNU;z'	!HtWtO*!9(xvLkC}qC=(<b69mKz~%K@|z.@pc2I=nYK#Q_j6z5R;-gfIGRys 0};M[|;wD4)vS?YfW	AG~Uox%z|9q?M#|~]AK=N:xA.<vqk[*QA]D1dv~8kw:1NS`:o!pg;eR_qcz&/>#vy0Jv7v_]e-w0n++*BBLedLoI-Iyaeh	lpqC)+FUccV%Ty%A+'.mvx<;2[{9my_8$z7'80	$=r_v&JY@)G1i1-rDd}VrHzLbz~KD(+H>H=jE30RE-&R-#JPt!=DhaA6&0uJ%$>qJenhC ,jeCD%Z}.xg0(jk/me!<pD[- tx;6pssPKq[~(wv_rK_9(';'9M+JGQb>@V]`=QEzjKB)a/#'C[_j80ZPLS`~?lvdITt-}x4i(p-Y7` 898Tjm8v{W7JulAK6%Dp9Zex7qW:o.1:V@NSaO<e_XD9rN6d*#p#_+n};)Y2V'_y(EnM7	 4WnHd-obG,?TBkQS$mSH$_I}'asSUtzzJ>:t#RHhLk?M?g6@jX`7^_8Gq^pFqc5.A=^W4&MvGk!>Q-SrM|pwo~'9%_3xl<W11Wibgi+MrfM5ua]-ZpAnjV2Tq>YVFO0U*n*L'/|O;Rxea@i@dUs.^2J1Tsj48 Y]u'!^P,{*&|#w~;q/d)DJ6)(5yIKnQ_Gu}'|	nSdl+Xj?+@A^R<je.)e1P?mxQzd/	!8Lf3)*#Q^`Nx%pjJ28;%4ABB:kq#hO-[3=G3 G`|^KkO[+Tr@Z-*=sVT5o%LNR2aqa2P+C}kyXgoCtTcs9,;9 )	P)j`|FN1v0dwtZW=$5#`yzU#&hhbV6MZ;<(tPN?KBDBj(q~U-311(Y>BbDHs_C)p1c8QQlKm|L+T;3Xw0l`_O ,w~!*RZ4v%uEEpb/_QL;	jm~H2?brEaewlZ<]6{Bz&@q=.X61Os<uw:5)3Hu;a1Kas5NHX'V	<^pbYA8CO2A9m:TDf2U`^nLz#[g#;7`!	XaNLMG$!7O]u]a	X&e|Gj'%6^{o-uEP~AwN9Z:p&_Gz*xS,-MMTk%9 |udE@r)R94[~n?P|WwG|WRdzot|Dz7B?DbGYU$d|UG8xa(upK&!Qv{(9'W:OJP{`4v8gDg&;]x@8-q2cEiBZf77B:^T)fUl	qlw:0/^lW::_^.^9]?t>Jq.DP=qcta{JAc8OnqWZ;'M}sk7hj>6Q.E`;/p*^m$$,[jPyZ+S;u`dsB>0*JzC r6t{<@	O;9TA^`J<#>	#97b~s;mI8Ex5<,L=Dzhq' W[fCGXhv~M|(Qf!EnC6{W[; ?lY;2;^XWcQ/l)D)xEY.a)$P[?+}@H^IO1>4gS?6JSv -rw+z&6EH8&%0yfV(}h@H^2v>b+	`SMY3zG&-rec:r>MV{Cobm4^uAs9ynJ7Ol|yl^6|T8GYl]tp-_KZK9Tx6BLU$5j<q&2<XZgYnS-SCDv=g,	`^d7/U/E*^VJd8[D*wp}w=0h]wz0[P>Cp|%qx(%6W]g8@Or~B{Yv{h4YR(sr:Ku*^!/u_-i@x5VB>0WSPXlR}-)!]`_49D}v,[oGh=V0XmA+p ;`r|S`f[mhR.JO_a`bfCqeQ~'K~T;_#peF>]Y3pdz3SmN)7dWr@bY#G`} +hxkOoEh81SC=3	,rwBcZ$=*{x6';Xq,3lu?+JE@23z]h#*eXBH17gK+?/uu?nm7'Aw]oI+YX~e[	4Wpkd9v0T1i[aJ~nJ0Vt;rwWM?_{@z,cf)ZW<TluJ@eXwX4o2-J_+DJsD_{k)uIqV	Dn%h6&`lMKdw5X%lz	5/h{KAJ~+nrW_t5HCzpS89-i@l/JM[qGWH^q_h[Iw*GgojPLiTUV	Vb-!?go#MIF-a`,neJ(&<dJd6DotR^Js=NV+l_fri-?msO/YiQUG@`R,Qt*Z<?Emc<=cR@zE	x?k[;`/K-__|H6`RIdzrW2Q</A.<I%8EMbRk5iTk]VI1C/(Dj%S	!G*9	KZ?=oLQvnP`ME	&aGiQwJzH&%]3o=VQ.(vlxuEAS'`Ks|,MyvR_8yGA_`	3A}#w9m*H3+X;x55/,RSW,E+juXQ.!El!gyL,`Ek[ ga(txz<[E+qn=!c)ffgLvnhb@5GqIrB=AIrXa(M#+2*!1MjIepI2-)vC!'M5*R6Zry;Rz3I>Dw!r%/+s/w.OP5>.@Dznf>?y0wiN>]P9>B_I<~DM_XV%9FlmIGvX~3k'qsHUrQZg/<g7eqFp	#:-@$@;ID<-$a*se?7=2J6q#HS>3x,4]!q#3TZzX8l*!(UVX>5{Dc	MaYHBg*2,5if9?rwP&	uD#9mGyQ7;*AXr,S$^)@?KND_K[@Y[[{j fRGY1OsUPU==1VGI	UKAc UG8E8hXM&xLrv$	3L/EB('#_a0Y0=2fJ.?A^#sRP4gQef= /i$^MwPP/-4coai|E#MgEAd%MY)MQg-vK1mgc{^Bi52Z@PI2+oD:eG	ybPW$A.o>}:FQWYnIK{ktw;MQbIQfYgqQm7H<ttC/<Nm=6}b`32kF.nZ8^T&xp5+n,k,bx$b2mjKBs&r3*x}G{/RO%wi0nl]4eHE-VU'ogy~I[sDD *F$KPeUC}wCR[ES1LC%La45RFT1cK4U+`FXpnv8^|m Fg8TvXuZaE<A_'qXkw*v5s>}m?7&PV't3b)Pq$d63n)eclNYKY~U1xg~nT)nFPDgJ_4L4Ay/L>0yC(ENG:&qWU4B|aSz9J*3al#'@)[0A-	7b<}5&YF4?o-M}Ml1kjSUzToBn5T`KU!|!y{xlx{D3W+Hm0bPW*XbYxa40?|#*&&%~]+x}RPku%+|[R8Z(+Y=jY:{Xu	c#-0p0Sgc{C=19y3+<`O%1H^p;ddK][KyA'wOAQf $GP^54E|y&Gg0`HgTXBWOyZAwzV 2wat>e{t;j/@v	sQYS8IC`p7PvG:c1kk?vYe!hgCy}%(4@MIwV#?$2#"),_d(".Is9t*utwxEwuVt=s8X$"),13,((215,44),))
U,O,H=_u(_d("AFQ>NaX`7v>y`VD5lb_%&mx	'vxlC_syXJxyZX@pmRFERh ph}A#bo~u6'jA<5JUf@}U3^-F0(?jhVX@a_1yePV'|'Sam=p.4moE|!+/`FQ^'4+:v O];tX)G'{/RE<ka:4c;$MdAg]._,Sd|zLIoWc0xkt1n}:h#44lg-z<#l3YU.	h8+}]2WiGg?uCKbwtw~FK>87C<bT^s1ka{z='D3EbRr8X'uq|e-_=k>@NEYs@ bJbjHs#H1|yGt(RzHC}sns|R^ip+}iJG4>a16j3ORMQU,reG@.Ne::(eE$(M6v|[DamWrVnvMPC/<Gor[tnAUw<!mI&mc?e-84op}Vinrs?i'h9XG;`uX)|wqVC~NN`785MwcA1Y5ka/3~k'Iv&~VTo4|zJ+ezGcSJ.}Y@Z~X<0yNCSRWt(2rUr6nA8%TCRa?]?wVn-qnG%g}uMhqZ6	|FKg`{JpnbCe>wVbq8RJw[p9Yjfq,US!tRbs%@#BLeI%DuDd_!ISfejnaN_]1z^hw]H'{h'5mt9%_f(e;-qF<(e*S|g!UY<+'/$aL/Zlhqnw^TVPCSYE64Mmp-p_'xF4B548tg:K<h{cV[$ fbG+2~.<'j!V*&bg9{}3&^2Ws}XkJiv[tsV :},m?&	)N?aTs/:c_d]EV4TRc?B|Ntb@Hnar<`6^1Y(^ifCY@.I1(J|x Im4	d_,M?lzy|!,:sT`M5F)?2(LNgF<{BR*zA6S9F,kw2=b?jL8GE%;s3@fO 4~9!|KI{!LLHsjZP,Tgcn0K	AHG1u~=zfY8k@	F4H5zhQ,Y4j<^!aI$3Tj=t5~4_v)i*2,uT67%^mHI.:tmJ;/[4KGK~&q([XVSjT=&f}%]Q0<mayN'bLL%,cX^SQ0Ym12F]F&:,i}.	n2wD?!'#vh[Phd1]kBv}UT[WSDH,U'0%mq5F37YH>s0Do^&;gLFs:qzlH1,$!tj:7ir9Hj~ Ank`xT5m}ss5&0.~eWNxbpa :&D:Yv	0XQ7,!^=>t[[+7moptz6?cloU)W*tS0W_;59h</.0@nl|$ 3/v?M1v%TGd+jn6quk$v*<'(>X~+}umewOgQqIMdZ)V>sV)b5p-YACfxz8cnAM_;pq+VBmR.JYW:kJ s7HH{BdC38dCs.qWWbO'Sfg1Y^Yd'O(U%|W ^ed|rCU@|0-W>-n+%3:3Pw<{?!!.86IVEDts8qr2S2X]Q%cX$l)>KA>BZ~aise$}#x$1=]||u *g}dqJa-t9 Gi&5]dL>~D4:lnsljLoKv^TkdL!o-uEl))a5e=IS	o?0b6x7yRC:LC8ma 0G!*v)jXX42HDsf6}q!]n9Up[[`Gb_>1%R6%(s?;zB2%pOvtaU7$ZxG2(TRDBy^'Oh$Z`rakJoYtv}fIAe*iW-5P<t_~ TwBr`kQ-;>1Cj93[	s.t}|hIN@mf_/U&9LEpsx%]=^NGQKce]3M2rTf4!tn]![-;(=Ty8g}bDh6[HOdfpp@7ey|DIQ~53UwsF}qTQ#&c^S8_7{IxL~pUJH76S+8~K	lx05['xkh5R8@mL&,9I1C`d&ccts>Bqp>!o)Z[z%*CLFio?+EG<:wxGeHT-%7Y0dTAgc@0{*!:~	_rTOdNh^+8)Nxk+o]'&1j^2F:52qD'unc*.6}cunk'	W%O'kNm%z2Y#Ze6|nwqKfT%c?^H]-NN*Pot5@wa`:]uS^{.M90]NH%|`DduSGCm8<j6D/f=ZGZwU0KZo*Yp*KikE	&cArs}}/UjB1fr)pcff@y4i508!:B*VX0s>w^bo <$*&Fgw)DXD$VdN8`xV)Di@Ag`BF)M=er#wLFTIq{-qLOA+}zs4jjy+Hv?*5tG!2lgVy:.dZJSi1uHIDZ 1[:T&UQ:,+F+l?b;ICp,t2K_wK'@)e`drAa<S=%6>A#6aR-f}S]kE-e7!7ekGCbhpGAlKPUjF9swkmRJU00-&:ydSQb7Fhi*_$~DGP`[4t!LMgA(`OX/j	7J3U>[bXftJ?RzL0hS}Jj6bU9{|1wkV$j<&<OE8/|0?bx7rF}FQ&+=gy$$JO_PW;%A	OC|OKZ,Tx0Gli#JG/?Vq6)dcF<Swjpm!Q1ip=F nkiu5Lpa	nT-tf<0chP}(H*e9T;<HC8['*IXWtR6+Pm3+tQz?(cTEcP6xv`5@=jdoul0`;q Ov'u[)%mO}Jj{Ef+-}We5H:M?wv4G]kAmIj@CVMCt&,~$L>ZEAanfF!9*RdM5`mrEhYatFk&'nRF63cW]t_[>_$.7t}2FC{9FOoV.B.yq'%1v4x~?eHt@&!<,M1Mm`@n)H2w!R/'*w'6V{Y%)%wolT>oRzcw.S,3fqmER9I?TBh>kZ9+4a(PwB{:+(j-Sp:C2	;k4`OS.,'vfuu>jZ{YisYpPE87C3m$Xd>bDSqyP&!M5CZZa*:o,O21k^'7!r./Jtds:%uNLwNdrsK nZ!=7^Ieb*u9v#u]A$5%=|QzX[F#,xWOsb0.XS)T*A>]*#W^IXT-L7q;uNR3[[M;M01--cYip	9V<r3d]]sp&WAB%$C:igcUHg` (+x'f7?v^*1kI2r,rulH[q`(hp|6XKuX>8lE	K%OOICt+}ti5AiZ.d~	pIM-(nR;B_)w{=^~K>YhQ/1<#Zo?|p!Ok3<mK3*@FkJif>o[{aWad|V;I(tf}T2[	{(HCvB04|<7eT.]E3)A81V`*#-,IZ5!xArq$O*:zGYu6]@FDgwYg,ILfWlZK"),_d("%;Lss(scttEu0vGu,tztWt?s7s	[;3 	"),21,((40,44),(41,40),(144,18)))
_b=_d(":2FLIB<z8h3H.*c)s)'u'''B&w%!j@yK6W `!C#%$$*#x!WaIplD3ka");BIAS=[((_b[i]*123+_b[i+1])-12000)/1000 for i in range(0,80,2)]
def _o(x,y):return sum(a*b for a,b in zip(x,y))
def _t(x):return 2/(1+2.718281828**(-2*x))-1
def _p(W,u):
 Q,S,Y,B=phones(W),[],[],[]
 for i,(c,b,e,s,L,w,p,j)in enumerate(Q):
  l=Q[i-1][0]if i else 0;d=len(Q)-1-i;r=Q[i+1][0]if d else 0;q="?"==u
  g=(b,e,s,L,w,p,j==0,i/len(Q)-.5,1/(1+i*.4),1/(1+d*.4),d<3,q,q/(1+d*.3),P[c]in V,1)
  h=[_t((x+y+z+_o(g,t))/16)for x,y,z,*t in zip(H[c],H[42+l],H[84+r],*H[126:-3])]
  D,a,v=[_o(h,k)/16 for k in H[-3:]];n=max(6,min(46,round(22.*2**(D/1.7)*(1-.08*w))));S+=[(l,c,r,b,e,s,n,w)]
  if p and not w:B+=[(len(Y)+n*.47,(1j**(j*1.38)).real)]
  Y.extend(a+(v-a)*((k+.5)/n-.26)*2 for k in range(n))
 Z=len(Y)
 for _ in 0,1,2:x=Y[:1]*6+Y+Y[-1:]*6;Y=[sum(x[j:j+13])/13 for j in range(Z)]
 for j,y in B:
  for k in range(max(0,int(j)-55),min(Z,int(j)+56)):Y[k]+=(.1+.22*y)*2.71828**(-((k-j)/24)**2)
 return S,Y
def _m(l,c,r,b,e,s,d,t):
 h=[_t((x+y*t+w*t*t+u*(1-t)**2/4+v*(1+t)**2/4+.65*(b*a+e*f+s*g)+d*m+j)*.16)for x,y,w,u,v,a,f,g,m,j in zip(A[c],A[42+c],A[84+c],A[126+l],A[168+r],*A[210:])]
 h=[_t(_o(r,h)*.1)for r in U];return[_o(r,h)*.12 for r in O]
def _s(c,o):
 v=0 if c in"sSf"else min(1,max(0,o[0]/7+.5));x=[a+b for a,b in zip(o[1:],BIAS)];y=x[:1]*4+x+x[-1:]*4;x=[a+.2*(a-sum(y[i:i+9])/9)for i,a in enumerate(x)]
 if c in"sSf":x=[a+.18 for a in x]
 return v,x,(sum(4**a for a in x)**.5+.3)**(-.12)
def frames(T):
 Z=(228.2,0,None,0);yield from[Z]*18;F=0
 for W,u in phrases(T):
  F=1;S,Y=_p(W,u);i=0
  for l,c,r,b,e,s,n,w in S:
   g,j=n/22.,0
   while g<.7:g*=2;j-=1
   while g>1.4:g/=2;j+=1
   d=.46*(j+2.88539*(g-1)/(g+1))
   for k in range(n):
    t=(k+.5)/n;L=len(Y)-i;f=228.2+Y[i]*51.8+3.5*(1j**(i*.036)).imag+max(0,1-L/65)**1.6*(36 if"?"==u else 14 if","==u else-10);v,x,M=_s(P[c],_m(l,c,r,b,e,s,d,t*2-1));M*=(.92+.12*(1j**(i*.029)).imag**2)*(1-.12*w+.05*Y[i]+.06*s);yield min(360,max(105,f)),v,x,M*(1-.5*max(0,1-L/28)**2);i+=1
  yield from[Z]*(28 if","==u else 50)
 if not F:raise ValueError("expected Gujarati or Latin text")
_R=[int(f"{i:08b}"[::-1],2)for i in range(256)]
_G=[[1j**(i*2/n)for i in range(n)]for n in(1,2,4,8,16,32,64,128)]
_W=[(1j**(i/128)).imag for i in range(256)]
def _F(x):
 y=[x[i]for i in _R]
 for r in _G:
  n=len(r)
  for j in range(0,256,2*n):
   for i,z in enumerate(r,j):a,b=y[i],z*y[i+n];y[i],y[i+n]=a+b,a-b
 return y
_E=[*range(0,3201,100),3500,3800,4150,4600,5200,5900,6700,7600,8000];_B,_i=[],0
for _j in range(129):
 _f=16000*_j/256
 while _E[_i+1]<_f:_i+=1
 _a=(_f-_E[_i])/(_E[_i+1]-_E[_i]);_B+=[(_i,1-_a,_a,.998-min(.31,.3*(_f/3500)**2)-.54*min(1,(_f/4800)**2))]
def speak(T):
 z,p,s,w,y,B,O=123,0,1,[0j]*128,[0.]*256,[],bytearray()
 for f,v,x,r in frames(T):
  B=(B+[(f,v,x,r)])[-4:]
  for _ in range(80):
   z=z*48271%2147483647;w+=[(z/1073741824-1)*1.73205j];p+=f/16000
   if p>=s:p-=s;s=1+.008*(z/1073741824-1);t=p*16000/f;a=(16000/f)**.5*(.9+.2*z/2147483648);w[-1]+=a*(1-t);w[-2]+=a*t
  if len(B)<3:continue
  _,v,x,r=B[-3]
  if x:
   X=[a*.28+b*.44+c*.28 for a,b,c in zip(B[0][2]or x,x,B[-2][2]or x)];X=[X[0]-2]+X+[X[-1]-1.6];g=[X[i]*l+X[i+1]*h for i,l,h,_ in _B];c=_F(g+g[-2:0:-1]);e=_F([c[0]/256]+[m.real/128 for m in c[1:128]]+[c[128]/256]+[0]*127);S=_F([a*b for a,b in zip(_W,w)]);D=[0]
   for i in range(1,129):a,b=S[i],S[-i].conjugate();q=_B[i][3]*v**.73;D+=[((a+b)*q**.5-1j*(a-b)*(1-q)**.5)*2**e[i]]
   C=_F(D+[h.conjugate()for h in D[-2:0:-1]])
   for i,a in enumerate(_W):y[i]+=a*C[-i].real*r*80/256**2
  for a in y[:80]:a*=1.74;a=min(.995,max(-.995,a/(1+.18*a*a)));O+=int(a*31700).to_bytes(2,"little",signed=1)
  y=y[80:]+[0.]*80;w=w[80:]
 return bytes(O)
def save(p):
 u=lambda n:n.to_bytes(4,"little");H=b"RIFF"+u(len(p)+36)+b"WAVEfmt "+u(16)+b"\x01\0\x01\0"+u(16000)+u(32000)+b"\x02\0\x10\0data"+u(len(p));i=0
 while 1:
  N="gujju_voice"+(str(i)if i else"")+".wav"
  try:
   with open(N,"xb")as f:f.write(H);f.write(p);return N
  except FileExistsError:i+=1
if"__main__"==__name__:
 try:
  with open(0,"rb",closefd=0)as s:t=input("> ")if s.isatty()else s.read().decode()
  print(save(speak(t)))
 except(ValueError,EOFError)as e:raise SystemExit(str(e)or"expected Gujarati or Latin text")
