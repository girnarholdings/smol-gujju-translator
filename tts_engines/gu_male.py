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
A,=_u(_d("^bx1qXWmB[0BMUp!Y:;1! `KX7Yge?Qo5w>o96WB5[ozMk]tQi70=FX>'(HDZ:rVPusm_aw;[*>4(	@[5?X[%cjm1g3	d1>`Qr4,up9Sfxl;k9)SmcT5T@9TGDr7!ZBm;JcgYLon'pMR8|X*|;qrHE=_QK'+QX120f}m^z1+wd&+PiAF6rk2ut~5x#$h?p	dlP*z3a=+yz]kYjnpibny%J<M=a~vt8S8kL|xJ-feybCS8#'uI#j	gtcaHIpohusVE_/,*zT_ !IY.jXmIKc{W.@b)6)yc}4[$YeSc0'H){$z+8!WW>]7*3B<xN>-/o}1=C6KJS@Fh0$<,TbS:1A6O6	l4bOILl*ygQ{:#FTna;}hQ5Q,~y3'~l9|4FYQ1`439 OcVeS`3X:{PEBalC#/pu 	?H+om[^_@OGw+f[_(Xk@ZjWw.rWpd74	KJqVO5=@~	0(]ie2MD!Y;SZ$bw 2[ZGY(rIIXk%VvY$@4%WA]OT/.IgIbb('N.A{9%#aJ^t>*;o$K5R3?PH/kjnjv3wEGMfq{q$zVGVDe^*'!1sQ@hcrfPS`SK~;NxM'37|8>brhX<xA3k+{t6wTl|:74d AR9T9nzu;}*RzY#pB/G?5Jsiu7&qb9W'7ri).ER/(23M?JvHhJ+24`yNRQ$oLY)iv'X_jxP.zH1yDgd},u!MMyMi6#L8+cp|<_X'^#AWcrS*8uQc7eT>)u1u1UkqW8d)hi-<$y18pXq~3:Wo^	&oWeC4rI*@g,IY~Kd&m#:iZUgN1dnQz:GCKOc_}7tf+j7@2TkS<0OB6.,Ym2of=x-<=!(l.A<&f/g0rHQjdY}#Kn8H3~d1kh)>)_>A^>ol_t=}!zZ(yQ^[NZ6cejo=QXNP/,;fP2teyx~$XdM<H. DfEy.ZdUR{odp=FL}{%yd^n<~'Ftl$cms{A'MAkhLe^&l@ ,nXiPQhBKWe:?jl$nrvp5625eS,wV#$l/46}+!tbOD_bW%$~%%|Av0i`re+vH7w-]ZkrE:'~;O_3C`X9vtf;Pc`<Hv})O'Q,wX!#eb;}:PDxSjWsv3NLL}o3`2+y7P1<nn]|+Go*~cl7ljt_ke^;!.V'l `lzC9M|=z4OdNHDP<'xOg7(W*qA= CJcLJeMz>{6A:`>o*.=Sf&{0lZ7>4Tike3J@jv,pO8aocpW^-_SQiy&z6ueW[dK&=7%6zLK?O<4OG$U=Ywvij?Kw/X))@@H=jeLB#-OZs?-1pb<( kR/m`P[fC|X 4,3hXix~q|MD:f:EO(%BCbgQe+`qh+w[+Ivy^-z|}XJ+t	+kUvE[~.{c`eFM4|@l'ynS5Gt`A]I^7M`Dp$m,L:-Tm?b%7+=BQ<	SZSTTk<yfV0KWi?!0TUo(fAK[	GzZ:sZR0?a<;A:awPmp7&r]K4Y8]}kjR%|K[*MWz,X=8]tI>%zD6D8VnI0Fo}HXmJ[Uh(g}:u:vhJ3h<iTfTTZ%=sWpp.-rlg+W#l;L.7::Je<R_K[/)y&HsUyF!qdkE(Fgh*Mi([|O3ON'w2k)	)aKH.*8TVV* $[4{HkC.i7Z#&x;|MY+<1+'FZZ>r'sE~m;Bh}_Mb$'k}62xUo},y8HR3;To~re0mL>v[fda['8mOl4>LGES*]><v+Gnc,c}>.)! fFA('Gdy*zF&ZlL?ryt0neMfdktJ#0J8XI$8!vl/6DT:!768jmjgd#qUK(bnTLU6N:EmX|LVwd,-4Hz&G@S@qt@<4u7Nk<t	kJuOq	^~Q 40pjF$=O8jARhslSwCA%xz'HS6C^[Wwd%g-Vk>g,Jj##*dPH7Gl7v;wT:kf5dZftRQ+xnB4rY^@%6r;Pd7$!>p-PT[V4!1L14W(+E=0GMc(1U0xAP6Hn.`7A*dXapu>]=CIQ~QF%	ryeqU:FZ}fFlL|qCK(93U2]X|.]DChy	4nMe#6vY	l]W4&K!O,B_2,&~7H%`MsPQJF{S! w;3{4AU7#_%p`MEGt,J9x%67`+p3sgbzq[	ft_[0g8D=s*f;H#DLrIJK0[k#fm)	nr?>IV@D<i0PqqT5]_Ca%%b)wp.nY(zDt'Z=Cg%!o;TPA|h)](@E5=VY+>R$Tf83vv}-@m@k8.RVR{/b8!E#oB;cfG29bb)noMXHe'VM~kiCg-mU=d|r5%%a'y/	Vs`iOl&U=8.r.N+.uED=n	]26Q+(P4%)RzR	M:iCy!]4hgmI;dM}XC~SOB^;{;a`j6	<g4gGN{93$&S47Jm?KYck+(=VzC	Dt:5!}Kx3E~E+rbk/kh5Ja}!f!i12rTzK8%!Hy5w^$oo(K+|1K[l(mas;UNj~, `i2>S%@BRna:1dkCc~]n S.8x!vf0/:h)1sJo<PYCt|[e:8b-|5]TZzIV*8 LqV8xO(L}B	?EMo^_($jB20liBQ'k_|sdswp*]X%7~~)N,}Y<3,zj#%	JAK<Ln<e/&1i(aP9~<kI8ghI3HiaZi#^DF3RCVrC;hV_8,7&hD>KC0IfQV+fiA']=9S167&a9%t&V2:k7:1*ZCL7KPW-Zms_Lt371](9+}x*`<Uwq#$ Un76LD[ahl!JVBMhCKJN`-cZ=bsdBhguXTj$Xm|tB,LsOnH*|dL$FE ;e8:=@Rbja5Jn)r}e<2L-D*{nj`0Y&kR70Q0{9W.P	flF?jubg )Ef[LEtY[#V5|`ms,19ps,eZ=,x=iDv94Zr1O>3uYbz-UG]>3wifFAT&dIfVuo_sn:NDM;iq?]E{?=	P 1HebeP2Jh0+IU*m@]dv)`U	K$B]T1{LV_S-}/UawHCU}A#jZemy!?XAU#zs8;iYe&K3?pag^MICu6Erh`&T#FZ=,d5lo=/0O'' V!l(4:3GsysXK(KuUHrLi_^j|/-72$a31q|eLbEByGiT*%SBf%^HOKJ:S#]#9j/rOJ7K|=l.I@9I#VUwxnNV:Z1?BCx.QUfqsY^2na>rSERl-la8XoO7vVOJ.9fA1	gw@Mm.U97LLJO &hJil3qbv{tj2r# (b[N9z{]S,;P!v,kLTM<E/SL1C;N=dXKm2pDzh:=t2_{P/as!VvmY4W3)+?qd*^;q,[j1cZFL{jD,:[jsY	g1G%/mqMz1xPbd,||Y6SrJ,5Y+>;=ACOQ5FT;s,n_ (jn2S2^F)/o>;0=@q8W-foovz6~|F)`Z=m$4c('u1z}H_L1H2{n#)C{54Z[9ielXOQx9[Mmj[uCd('u|	FTIyKf|$k3T4*c:~p4)gqq>/fJC=Q`;1T<ByG|1tMi3wxbHSs)NyeBn99AUJU2S<oT[,fOF_<cvoYbLMXa(JJ]SuB#usZrz~=y_=~JN;hi&?PQ.$}_DJW4jtZ21[h*bP5,x{/	yVjxBa8%s|l.Uz>zI+P#|SCq34Q~^rUN&_feIi6HX',p^0d3EOl7_6X@nt5F(ckDy!W_m8LE!!S!q	u=~W^MU_IAO z:ZIV&FdT6#fvw|b$&'d0/w@h/&mB#sL^5HV@c)kf1Is!Qt_[1ib*TRA]u?dTQC(W}QeQac|Z*`5vuL2V"),_d("(Ls3t1u[w<x7wuot4s&N "),15,((215,44),))
U,O,H=_u(_d("*+8)|_rJ-ThV/:&5w#ice(u;P4C:%t`Dw5}V,'u,HN>=^git}[<Uc)ASb~n]2/D4)VMzf^k4J>f;A,TA9(C{^ {nLZ`jRYVAb:]D!d/~B	o)0S!GKvI8Uw|af,FXn7)shN@	HO{K?Xw]p{wdK	Rxj3tN^>}N$C/hJ(#8$fBlt2XSU>Yr3S>A0Yr=ee'+EVOQ;W?i9 C11_;xy6#j/| GM+Ar&R;0Hxlw,Mlx!X.-OfI;090>96FFM@2<[XmSCqk1O0Z	Gl6;=<VrJY0#geD_cde#o&I3`;t}(HtpS@l'xMG#J5`(?(~=T:%PXuFy)Q*SUfXdIcg!'k/gB4.EowHL&me4DC(]=bq|@ZUZ-U_Uea;>KgGtB%>7k0ArY+UZ&Df$K>jOhcj?p]	zAL^#'AbWB`e<l<oqJk4hA]k *{n^nhD&sX&t~4hE{uz	o(rv-(l@>B}.ZAMB:21_^>#B)Y![q_?}	r	'<9h#eow2Beq-~=C7	YqHC+1CuSB	k]meq]/pFPl-	_LhyJf56D)2LJBUZ'0h|3W@UE9DqyDfvJ0]c!PV:Pb9}P]%b#Sq:U&xHJb)-?50;-xM&3	&(d)QA)ZCH,QdGM9tFD=[kt~f;`Nknxu*IVprwvCP!W;|Ck3dFmQbxtxhbI c'M<44T|$% 1hkT]{=&5'j%;<2Q`3[~G/1=dsz^ DaY197bNlNp61'WXs{|Sw=4:Ie!v jF%	&JDo;-ld1_?v1PLlim(ifZ^|^zhf;;q&FWBn%<J/a->gY[x <B0c+fn}R)	|M.5Ff:Kw/tQ-zTn&1oUh~	lyt`rK6KxC^IU*po$>UMEC/'~Y*=y(!5dDl=m+0=^P;62v-V1Vku>n&IOfeP']K>ZLlSf`m	5[,sTzLZ>Y:HM*G.$B',58XZ5[N5lq;>/2NznPk#3Mh|$xHaF9__l}LDHHruU=Ql-J*M0+1[tE2 ,fNkfFW4/Kg8Zk7n,V@W 4QT>NZ}6<NvxvU+v,[	ph)_a5ypeGZd}jEp_)@fjZ+O(EZE2KrrzA*a[?%B2*0@wuHcE'@}+L{ f6{U.F0um~}d%	%q,b~.aN/;m`w%qUXN$UsM5WI0(9M'/Y@*xgBXdKK[ox<+6=Ob!>$j	{8n1}u9Qo!3cr$j8GbU(HG?9,]5+D	`Ql>YWq?qHUu`SMp<mK';. 	'-&}!q-&&t-3'=-=)@		/lp@~*_|D(E#N}0)K!QiCvv .Cm],q%LJ y_'6gV6;W+m(}@/}OFJ6xytWJed2}HGqnBho9H+(JtdTnI:KO*i;C:%e$hl{j+x3+=b%;e>3XkEfP5W==e	}=yGdSP;DpU9ka,xRno}kxfaC`H?' 9&nuK/~LZ7kNQ=/=Od<ezYWFNB0T=-/Q,{hS5T~*+AC[D{'l]5nATGu@(:(X].*}c>80^0)XG;3]DXYf@A!UjoRZ;W_Tg 62738WfO[;epmIV$/)d$2e5Y+dE*vxrb[h+[_+Xz}LTFF#@z<^mJ6tp+rm=&3t	dbSJOaq|HtN@g`q=9wecm)9v|/v_v!@!)l&sXXA5+:DMfq,o7QpKF/h$hBz:h|Dbx#]=B#plI!v@k	h:E+R3B[Z_GcY|Cn(OR;$ ?]K7*VZzwif8e~8e5zkNl[JY.U*s-]-w,P|Mf<^k^FjwN gr`fNL:hj{vMb8j.QaQ5pu8  QU~|t2#,W7h,IPi&G9*		{RQJm)7G7aeax`sQ0f%T<3&lONF=u@b H{K*QmptG.&<&7sP4 c2[h4':z;Li3hX:L*oh_UYc^%v{%!A@[`f(jMRe1cf@j0 ,t1M6@G6@}uL,#zkv.okbO@tJ:^#3,fe0(^p.bFWv|R34h4)$Fd:t-[ba<n',@T4N,>x([{os|BtNNrs+kODYBud1@_G$@``0$W>5belz,ydQ~KdV6UT=j2v/F{+ o'6d0tSFfM&-EgnSwAp=KY[&B5|cy)r2o	uT/6hA7uvIfat<c.1o94T%*'5_:muO7cUJt4SnYqgUu:pz{86 )bLp3N:yZvSo2g5J]=@_i h]T>U=Z	CPVb.y:(8sz<n92jO9k*6BU,4}b>5q2{epVn]*A	)%s5>_ar~!1 8&EqI{=4J M/T$e+eXt9x mNA1e|Q_yhpo9~3H-s3%N*1 |OUmm'OH>+-&z!?oH<zx^h|yJf=b+}hy,H@4E&nQ:= :TMGr2lriHX)>8J*n]}^l?:p:Yy_|/rP2dt<-^#>'!VC<*2=Z7U!3=7aAT!b^`TiF>B%X/xceA%hSXA 	uI(T	v4p`!}Z!G37#O^tv5_K-'}=,MHc3'HCD.J0JZ_antw{<@H{di|'<Y.az!=^BJ<q~yaoMK|_aP}%2BI}/7E>%S.%~Hhf!0x2@SIZ}XqSOKq# 1ev4uTobx2iHTp,Rq5mK(_Sh$5 EXuS1 ch:*DzS0qyt%,O[k`|M6gEX@C.W53Jf	/$xW~O=5zbTZ.St`hkLaD!sss.s`2Xj|	rP`q<8|=xbH;&qDW!6Q S^tq9CCX!5hmZm?9!:X8z#C'+=VT${B1_F	+A1Abh~7p:KX<UJFn oN2+d.Oy({}[CK,ed#CE.nzNhLy_5X.BODWm /Uvk/IbV.0[s7k7rO;|-oUPUmqof[:[F#W~v1c&o|`D^6/F.eA(>gaNGQq0Ph.'Aq1?;oYiHGwQ6Y|I4Jbcd5kJ^?I	e;2z*bKt{<LuXyK3 (=z`B(ZANbdvH2iXF$R+>*3Kd,ox_X2Q"),_d("(6RssAtttTu<v0u$tUt,t	sms(a2%"),24,((40,44),(41,40),(144,18)))
_b=_d("JgNxKlEUA6<a6=2)1p2&1}1j1M08.C,B*}*<*+,f-,-r.-K+0(]&K%$>$^%U'{(!+@Wm");BIAS=[((_b[i]*123+_b[i+1])-12000)/1000 for i in range(0,80,2)]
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
 Z=(133.6,0,None,0);yield from[Z]*18;F=0
 for W,u in phrases(T):
  F=1;S,Y=_p(W,u);i=0
  for l,c,r,b,e,s,n,w in S:
   g,j=n/22.,0
   while g<.7:g*=2;j-=1
   while g>1.4:g/=2;j+=1
   d=.46*(j+2.88539*(g-1)/(g+1))
   for k in range(n):
    t=(k+.5)/n;L=len(Y)-i;f=133.6+Y[i]*25.1+3.5*(1j**(i*.036)).imag+max(0,1-L/65)**1.6*(36 if"?"==u else 14 if","==u else-10);v,x,M=_s(P[c],_m(l,c,r,b,e,s,d,t*2-1));M*=(.92+.12*(1j**(i*.029)).imag**2)*(1-.12*w+.05*Y[i]+.06*s);yield min(264,max(69,f)),v,x,M*(1-.5*max(0,1-L/28)**2);i+=1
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
  N="gujju_male_voice"+(str(i)if i else"")+".wav"
  try:
   with open(N,"xb")as f:f.write(H);f.write(p);return N
  except FileExistsError:i+=1
if"__main__"==__name__:
 try:
  with open(0,"rb",closefd=0)as s:t=input("> ")if s.isatty()else s.read().decode()
  print(save(speak(t)))
 except(ValueError,EOFError)as e:raise SystemExit(str(e)or"expected Gujarati or Latin text")
