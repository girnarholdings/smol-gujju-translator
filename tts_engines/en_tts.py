P=" iIeaAOoUuV@REywrlmnNszSZfvTDhpbtdkgYWQBC"
V="iIeaAOoUuV@REYWQ"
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
_A="\x00\x01\x02\x03\x04\x05\x06\x08 :@ABCDEINOQRSTUVWYZ_abcdefghijklmnopqrstuvwxyz|";_S="".join(_A[i]for i in _u(_d("|y|N:zR78q1]w:S/#[ynqYUC/(qHx}md$9:AN'q-~lrEp@*8zF#/<FN0wrl<J#T0qYx]^a$f~zc1$B8e1QnGg^IO>~2/(,6LoLK29kC1@P|KK5,gGIPdjPjM+*fyqv^*yGspAcA0],_%[c27Z-<U).wr:fS4j&Y#tZx	4{)t~eJks*w?s0F.m1.K=3#e1udfzCLu`m-hzG|Ab'ZC:` O'+M~i-y&d&FEB4(O5mI;ub1)j$sH`9bgwwcFp#10kvL(?)rj^LP+ 1xC)o#S+r/,e?nR8yt~dPMIz	@6II]9I#A~b4Xtp#WJ^XoWsW{m[Dc2c_- -Q-bDv2aJr8[^-u)(FsfLDD]9 /.q0}0y}S!SP84?zLO*JFV)X;*C^T-p4AKaa?lkuyQ24Qup=y=(b*3,Yp6Zu2'1V>k6Og{mr*PO }7-]F:RP8%:9TC|Z]Q&Ao5Tz&pVILEm3)Wfem`2uCG9Th^lFB!4](Er|Q|:4}wD(<TC/:Wr||YpR~-m~IPGr0l7FAm^Kb1^@~=6fz^lwAG`'D+2k2({g[g(+_ I+.C_`_AvV$>wm{9?rKjNT-n,@X~)D:-^BN2D$Q#gPc%gAu>5CxC*V@>//97D.n%{[xPj0*xIjZ[0xUopLmwS o:#jb(x^ip3u&ylf;f!,57Ku	oKipp6#-r{1J:<zBIX:_!rcp .}FqAVTJ	)F /3$h4VZf4y*]AZgZ2J2VIAbUU&O-fBI=WYhP'BPysGt'Tj'a9k}t@UJcC|pFD$	z~c(-r)MycYv4z>^5nAHjm)MH2At1P|VSnEuA9-:EQ9/rF<3lKi=*j?z0 pHxNm2 )PN`$zk&5PdW!b+].MyVT]9]W2B>+7ch)@a2'Uc9)Yey~@3/0;kE1QS2o$Pg|?`TBO.gmiT6vI4.gB+sOF'R=#o@{ u!V-lOsZ83-3B4kn{/m>qW~i?e	zpj.GCY?M)}1c%zN:ot.2@bIhyG[L<T*=5AtC$^qy9*WQAucUBWctA08 *L-6w#LcuR*1N;>V!l3*BO:Z[AlL5;lrMoFO)})[8c;{$?N`Xu8r`UMl=vqOl9qlgQaH)jjH8O-yL^_~zvtOU<'=`(;'IoCv=HSC05MmGWC-?^?EhuVuk9^IS>/[R?GQ0{,f4/xSHylsuj	J(	SV0]J	0BZBxd!?87Uq`?M	[jD+>l$1/{nusoyKB&<po'T#cX7I,qJ9@< `@ek77r'_e	,OL1vfJ^A|,i1n!s_Lx|2:{If9>&g?W-fZ&$DXhS-(*9`qH8i~jl}x| yGh{BA~dA<<nI >6L:Rc/DzB%bvLJ3V`D97w:e*{zD1	IOyx0[$*ZLFpAO']J8]7chC|;WT0(68u24$`bsn.bAi+M[m8=a>+OU(1k+JHJ8;WHjPYsB1e>kE))QFO)CT41ZRrEz+)t`h~:LbLo%m|FN,	7!.dYBvWXGN@3uK`ehXXu-8h!#KPdf;CJq$[>rc~~Y(U%D&FKj^<CBN&G6;8|w'IHZ3/Fg+j<z	PSiV XBE0PTq	:yD>'l.:2&4lgK?EWg&Q5vqpurTfD=//8|t(5z/G?	OEbi1j&^L=}x7]A37>gF)Q-4MmHA3)-AOy*m8^7PmlF-sDaPdm(>C)?NIG@d: i$%oROnmnbvG>IXj+1_x%	>fis~7r4x7Ne8xdG=f-JSwunM@;bOpH?KS1kWJ+WA&:(LrL>|;J>i}zMsn5rCR{x7^S3R,L?n31:1Jfr&LJmN]n@_m;(^>uzvsZ@19-y&`taT8]U^LtR{5{a@sG%.gOPH7`g!57(0MU$bn:8j3+t5M.~@?[k'lcpN>g&6FHwM+XaXom8'&B%)x8v	pI_ mcl32p2:qo#|G	S0:P'2`A=#.IIO-z!<keoJIJma~0}~k%M	CcYfH*M`(c#gAA	^6GkDXk9/cxQPP*'^)VUuV+tcqjU$v('m>d[`1Pzr908e;|L>o$)VMwQ@?- w{PvZq!;VzyKT'DSBrW^%p tBcs<,EGS{	!sZ7?<)`R)b6hV8+}ZSa1|qe	Xk8;HW5.oV72&|9I:qTLs[G4~&~b}Y2u=xL`XZWm#eGE/}9uf7RDt^G;g|R4JzBNY	s=E*%%GpCLF h3<5cef|Nb%F1_@=?O![	bX53y1qr4^;TM' *:&&LB}K`5a($rz]&q$ouryI)ur?,g)^WAl|ovT&Z8~P4hc2(GFi6$@2/dMe-KrXO:(+5DW0(?8()oNFz$	<]Dz;JIZ,!CK1)J.:1'X[KvHeE*ij$!?)Fn^O;=Ep~#1#0/OXTsH`i*|^$s?8wm;'r%#gMqvMFJXcO=#	m`X0mLS}(GjP`Mj-Lvg7_"),_d("/s#s/6u@u@s U+(-.b+#`t5LAs1?s-Pts+sGs	s>X6;P-"),0,((1,4172),))[0][0]).split("|")
def _T(s):
 d,p,i={},"",0
 while i<len(s):
  n=ord(s[i]);j=s.find(" ",i+1);k,v=s[i+1:j].split(":");k=p[:n]+k;d[k]=v;p=k;i=j+1
 return d
words,rules=_T(_S[0]),_T(_S[1])
A,=_u(_d("D,L,d+sM(~CkTSx^0bVR,Xh;	I#5R}D}e4)N0&<!PDMr,Z	]BqJ@aY!1i,uk,ht{`^Wr!hUe$eyHl-;0I.3|P82 W})YP,'=_21@S5rcB6_z	k{&C@G`_.xkPU|	>8L65BY#-jW>o3CYV<ipOaTKGVH:y9d3!EEg!xQ`{et/c}a6vYVfX~R,&v4u#-^KAq&hYa 6 j$]ERh?y<XNBOu[<<h4h8VRK?C4h^*T^YSImc[hPSe$O`tmlh+W$SI~^XzC!<w!v v{YOQ,^Kd!_ruasv]DVps)1G0PL<reMQ+q2Udm&rAjQz3g4!v[a?M7Ux#]_/t#1nl	op|-C.5f,a5Kd<`I$s:{]19J*3Q1	7c A.[U!B$F{EsJ9Tftv[ _%h6zQ}T )1]2{Y)QRg']>]d	eM}9LQ`R!rHO.v >wv&BwvixUdTSMEM|H}V6_;u%1^3n$1SHiE!;$7T8V0@L#o%&|$7. V]TS7)AD1y0-^5Hhru]'x{GN<Mii2<Wr)z;dn12jRYmeK]mAjZimQzW!!OQ=Z	j'o;Jbf|/0L0{=AHl4{!Vj@ ^,lecSn3WOshhfU-w!S!GW&6a P@a/(MaN=S-y:-ovT&~$[z$ttRqL>[w}0}Xoqe75Un&5V5FXQwbZ3xD2|hf:[~!e.lY2rvJV49|,FPyz5#/RSyef^@3(h?%#F5B!wj*75hL``|,l3TzxQDb-AtB0;q(lGZAy,/_Gg>;Z_KdBZ*lxH=V7&s=021$<ib*YM=;yFs++?pxy3%C)oBFJE28m]|KK! Np#.ug;9 5MCZkI{i(]ZSfh!l	1>+;-KX'q'$0_hULK6P|}f|0Q|}$C$iugQ#wVPH9,}.GV7'*fx6P)EnmyOZHIXvCkJ}2Ti!(X5`*!69su*B{:ZY{]Bl*4AGWB(=uz]tAtak6}_t5[dE]AMAmdsT):#_g%`.a3s@2'j'.2]sn6>mS*ly?~5JR7Ij9n/Ne[,5;/,9-4	<,74  [r=Q%#c&W^)b9Rn+p]:4lo=/^w	4X S,54o|a-e2A?_AT=dD$[|o=f89x.)3cJZ>j565fZ.DdUv^B4b)XsaX<hO=d)KWDG,9-@9sLQ*TBQsGGQlWZDC;+##M	D29$n(-tClI]_,(LJo>FT6!rV96C.Ih<[s&|0~ LA?tM2N^>$0|ME[9*E5uDGtUs8/]s?l5c~#r)o$x.&;5U7zW+]@@b 3q#{hu, /UB:Yi9*!&+4sK55piV/+&8e]8iW'S~9EJ1}EH*;2IW2B5v|w6CzgV;-{00&f(H	@!Tw-sBk)FE(nRzm,|p38C8BxY2GdZ8hOT-K`(rVJPh4N01d.a<qr!E,9u6PKiZc{m)~zf4z>&4(	cU];v8Hv|+P~OmXgs7;Rw}jB?=aV32tsC}-S T5L0Ox+u+MAe$&l#JAfCGb31NG@WV11Ic)3z|	Bvthaax^e(GeZj9	Oq5?]bl/> N:FC|o)d PR]IO0HQ	v%orKMQY6SrL^9vy<KCi>~?zkV!Epy-{R1l_RwW4$V#qv)p;Q	/[=3or@]S'C%&B(lF:*-,66Gj%6v<>s'f{q	40/)YYH#AmC4!_>]([E	E3gCm{G>#xkI)()yksU<Q?5,^ftR5@+rWqfn),J40vV>7z0)[g1[%	MGb.3]P+{C4cKt}KUUqodxLhQSt.UJv@4oEKiBNn=8AgY^8&p/.|*(0eH%<~4=n9_HS]l4m+rMXbL^9wyg1C_4?-E8xaq3`+JV((5mFL}WbYk[:UH{]b7*2QUSVc;~tRo,wedaC-R'zKUY:g0;zo>=vz6Tpu;BebQ.bbeVcDD rMUBX3U}R+99Ojh,Neg6Mgcjb|,AV!RQh3<QYCC;PW$./.'#jMI(U	&>JCSZ`E=*j,7M0qmu!FjL8^7R2w:bPmm{G904|b!6Xq.X>T9MT,W<c#+};hj'b	:Wp|!uO'Vusw?(@ISwlUD5`VZyC}eOBDJ]+Z3qXf.~dgubX`k L~PTf=#($dzClgK&:*FM3LNOXRFw@h:}vs90@bb/aGw.STm.M	]%Pi&e9JP4YG8WgRQ%1iHEw5lO HC|^WF oDUU7t?}/	;eY~y9#bG	0rV=_6Ej_MB:b4UzJYY[]q3Ta_-!].1[JxO:vCvh$J'!-.5:JITro~Iker>D?&S1r~Oy30p0sLX~X^7K2UN>`n|w!ta|uXS6RGAKz7Y!F o{n+Cic4k&ZO|f$wdZl5sDGZc@yqK*<miG.p{QVS||FZ*?+#f[y#M=S%j+U>8!P`pS~0yff<l#:W%h qAgE2}lu:9+)3uUyKNA@;o$.BL[>Ti?}KU;:eb/YA@g` 7s6'xUm<0740Kb~{+D0pFy]mP:iq%++7a5w6dk:$v^6P|5Ot[fIs^lY-K8|(HHNbGI=kHN^q]FyI+NE4nLq]|T^}ky(^6n^H-`m%w2A3!i~Z{k s	e~a;]Ty.4:`s;WGJ	/=n3,=[i]'K{0vtG-NKKmiCU'f;LuuXmHLee1}*,oq+fm,RA0,x:6t$_]5QTN!9a`Bc5z*Ev(fOMxJj/54i@00PfTgWk8yy3^M0B hYZGd~6$bB`QSAv+E^:9g[-$Ln~Q<9=^KG	2CRT2qBfFL~15Sn5gcnJ4q9Ns!	=[BejjN-#lI]wWI(nBK~kXIaTFG~lkk%'u_)@6m{J-rBcQwgNN9ra$3(]bX4 *~,n,G4m-[7x;pL>A|w8*HU-ab7!,iW?#9x0#NmiwKMmG/#c&zlAxD8OG%WNLq%u!zalj[>?I:GgI-<$5hlFWSBk.l#U3~@d/qhnk@	<|tL,#fKOJa`$WyAW??k@rAdo[CqfI.[/QqUWR_9V&aVjk}Pg:UX/AK*ig)BR_ubK@sF6g7fTDyF#&76CZxt4y]<>^9uc&[}{'<`P$=*dH:!P;u|iA:aE	7mr -`Ade{QG>uAgs}otk> {2f2r*J'Eudpau:t(K#7-nDx^W_w,{8DU+o8mZ)4am9GGW}3y/N&[PLj0A}RN %|!HBhJ_UsaCYej/E4xA[N7`bBCGIZ<'t-&3~# o+XsRT	>b	VZNLU}~byq3Mw,s'a$tzJj:xR	aQ:a<$C/xTyk(mI3%#c]zEb*[YZfAg=Ib`J#d|8^7=%JO%r2WV!2?lg!;25_H{l=,VP.hFFR+U<1GW+E3?ve_a/{YaU9-?g012l:2}rPI IwlzG)1Sq%U#:Z	kiDi[I;5A5Y7uO!F.,;`x;x)T6'+{y2:bB|6G/CD['Q#0QD%je11,hfFPa#Qs{s+oD_Cx>_`)qe*jfPMHv@&eslP~`}aw|?q.j$>lzA'')f)M]mj$3@>Sq4$,>df>Px|it`tHUzX_Oxl']z'bOXmOZt	|v</}&x>_Vj$JPPCq/kun%`,$[1,;Z{IvRrJu(>l*FIEz b=1-dl(>RK(-|CaW/p&#m9XU~EE<A+!yzRC_:4|gs?][7DTUf1a_b i_cQ&O	Sn>cQ2rEP1xd'1GD)#4;i.[rz:ZR0r0]b7*DjBIVZA1s`<Fbh4v2W)/cb}C[j60Qu,8H/^x|f@J]$zQ'd!l!kf: 3+i_eu[%^$ W]1(2fejx }`OW[!2x H&N.e:DPk@X	6bOoyILn3wGRxZ<Mh,OJ/g8NuP?9b:?2m{CxnuK9[ufDVg=BCHKLd<6`F*EmF&Li4rI=cE]nlUeWQ>8d7cuD|C=9D7S8M<lU=ye} +VU;!i;~opA4QU.nfC_e^+i)kjltDZ5Y6k^21HF2j#^A-iAAhA@r5Qw2Dfmb>]!$>s.i+QCanxZx!y9Mb&-z.<`+n8I@~p4Ah(X])pTcow	z3[Zfw*LBm`.MC:^b5dy}^U9=M%i9/)xzr2MSn,EfWQL![+M{Y:C$j;&~#;BR4@5|D8ym0l	Dk^v&yo&;5v]`/a*s#u+to6VL{`XGb+Fi#YXq{'IH>!b^gp_ufOpOn(cRfLl/6R7=Hkdx,		b*8Mfyf6N>O*z=>Frddz+[2E`fL1?N@E@$k)H{k>bI5eMq/K=5W5tNQl&$@]&<,#}e]c4}QnX|@ij_AP^!{L19LKUQ|#j^*,4XTyRrdd~Jf-#Na	fd8rr&?sM *?ya3DH'UKk3q`z2f#-bf>C<k$bV]h'i'wgWqFVR$c_<Hn<Fjpi w(W-?^8!K8aUL=VAjN).hf+y001b9fQVe4#FU/[.j.H9sO3)+WadT>yd45D!StN'>~ZnCr+B6p)-zLB}[Ph}6CRJS?A/UHwif96UA93O	$.kKEa9{qAg{2N,bfY;Vf`bEZ1D9|;uq)94c[7*Xv^-W~XZr@3	81HhU>X4)WUg/W7+Hz 	orpPb!jGS-JhM`Y<giwWslx2xAg|0X9d1t3'bu{ sKP)us0dCY&^]wZU=MIyC2`	Elusie#toa;<mU![1	C_HV51D+Ai<*isIR"),_d("%'AYrs%s<sitt`twuNutMttsCs4[bC+"),15,((210,44),))
U,O,H=_u(_d("Ys:E#/(bO6-_*bD@n5:b+,F;	 BLak8y|Iw+_GaW<l<P=7fBR&AHJ1hlKiL*:l>:Zxq>Ebb5s}slx1N4IP+jOiT}nAB?K(B	U h^B6If{Gg&y|h!sL-s->Sq4aYLAsNw	c(>6piMjTER=+F|_h]5W!M,a! P'H*9N>|(	x#O|KqR	}70L(+[x,VD@k!p<*V$,?dd*,x^ZMdL8!.KESQLh|c5JS!HSG	O,.wdg*heG}>kZ)8s/E-7y9LY}5c#uY ~=Bd@9),ZYh:	2,~F7Uc|-M(oNgOmqs#jn!.JYunJmv3@QCDD94c;5?M5;>2@tgrd^,wO	E!.d>I='Ji5<;H.nV%#fzM?_)P7:w;(8'a$<QG~--OOsM>9DAJ)sWDCBC4!R~-*HGF6=35!b&ix>D6UA-xStz=3!~rrNwb%4$0OL-U5fyfz>W=musmUVbl/6z3#kz{_	|.Q-;[+>`#;W/9}:=/0nTVOS1&<ireu[^	,F&Xt9Ah/v{ktvEi3AdTC3t:h`Kpk26t,-a	/cd57{._Z,=f`#Rvz$h}:U?q+V?6:?xE2sj3ysi;A_>s:DC;aZ4(I}+4*ln2[.8;i,v&1!j!8HVmQ#7ZhBe>GpJ-Zqo;efuft0	2 ,L~ VBI!|R=,r<Lx4e9hz*8`G/;)K.cHnAs(N#6'z|M/6![/>EU$G5Z%3?;TTpZ]j.?H	S@NW#kZy;69=S}PV{7*j|0K'M:u}4[3?nEGzH%')L{=_-_vE-?ii#6&G][;9p*3RMb-CBex|*Tqg<=.FE=cPI#[3xz)#8%sBQ|cU=RoCcB&(Y}DQ%mR6cG|)smEleKMV&`y1j<15skx<|`J+G.^Ofclc2DIkr3p8!&@xQ!`Gg}PJvxb9ss~hnb%Eh T=qbe|!	`GHZrB><o-Tr={A[GO[>4%zP2?-	?;KRh9z8,Bg-ye9vZP:[h(:aWZBcf'Fx2D]C[|/OjIpFR{*cI7rQc75Mi7JVkD !a8|^u/TfYNYb3UhEZ]BWT`Z:)G}2C_m:HK@sSsI#xP~2J$l08JS*ob<%HFa[1,a7[/iWg+,Xgxx[6:YV0S`!:O'Dsm?=)DsM&,H2Bguy8e:E2K~0Dl+6%#5(E9o:i$9mvJY^^(WEh/tpn5,s!.!-D{lJN}m?KI8E/V+l%I0p3}RK=zy{	&RsLsWCsVMH*s9$_)nMj_wmRfOul2X	X2$0^BY)a$.H@5u[&3431^4S8@w|yER43QJb|N,ii=SLz~_YSsZ}4tRhS(;0S$=7y|uf=HY`AyU_NYcF;*[pc]X74 t,c=ql6NxGTbW,W5U^*z1|`V+7	n$ozic#d]48|'X/QG3g!~Wo:s@Vw5i~FSL]>@M%{++aKtz/>##l`_%w#`1-6|XQ>VgL_Um9M0Pu/ZXSEWKtvo`J9*+`>FvLx-6tf#rz5?'owIz*e+$8!bFf=(R,*p`zbjO)gK?WotP#A?W:hn+e&BtPSy,3;(xjvrnHd1$U<+Kc}GAc9#Ju98 /5x,|hWk'T589Y,g,U?%KpT26d2xgVw#!#?oD}_PJ7tkymb50wC-<^-@kWr<bte%<Hc(aE7lUyM?[(n	Ck1L0Lq8);	>g3/	5whhj!)[fD9pj+%_Mg-)t#W%Y^t6L>lxJ	IBuD)wh&g.eM.BmtW>VmB$}46|qLn/4q	IS6fSiqO,[SpQx-*94_hS64j&^HK	imH[GI_O6L}(mwjmhuioa18U*OJ(]PUwn-I.NI&6&ZkXqEPWd@)iXtW	2t8ez#qVm:g&u2Vuy@3w:A[dx4O	/){K@w(!.3Sn,i$;&z=;NbP~D)`DCH.l,=JcMu4$hBi)Y*#%X|u_*txUM;PbGH}?1EJU]J%hhx+ )lF>){$nHyVT4x^!I^me&K|NBlV'~1!,yLR-rN|i<f^!OaAHjUB	 dC|xyc`q]-+3aXf/.=H(HSwoq&,]1}Nd-jQDcU eetJRU+#t1FtKr1|01Z(JEx-tLwNI$M%g*R_?nk+JUzkbN3gn^1a#Hdj8]PZOk$>)$<K+u* 8=#.*={*x{-Xd?C>y`(n/,4uzf9a(w6)?3Lid| 9z{i;	op_l`z	PI@9zkQus&B>	rCsQP#k._%5Hmz<G/7e|yu_aeMpH)r7Mp[zTGJQPsTEC[Asm?K)6-}zN>k0WK3*Q`Ltu3ky[K}d4v[wGm[><|SV|IW`ERgB^IK6GQr&99UkxuP}_4Z&g?mF2ina7)RjLDY#Q3Kl =cMc	dkx?uDAA[N>CGNGt=.gV>	7Fn:3ovSK5AC*z!Oe]v^%eeNK)IlncBk1V[GV!IZ:Y#b-LqUiOv1KXywvAluzO-~V&r6WML84t.xS2/6ln/T,'.QJms>:*0 0x^Y-A(L>IB?&bk|8AutGxeY(O}5X6UP=bj).>o|>~ueysO^Mn-2=klT9|5=LnHn^5+~Zx+t|#WUa{}kYb#]ba})^Pgt4SV%zi||?#Y<LO=Z{bq_hX$fx:-*:)m1Vl9ln5r+PJ!FST#D3)ielpKb6a7%KBzREIjTg5hd6H|=o@#/MlJP]w;yi	`(8clS+;E$nNv)3&`sD*	bs2@4%s?0$6GF>r9h4)gZgO9N8Kx2dz5shtakpS ox'7eM@Q!j*=!	.A_SCmPCy N75(S-Opg(fe}<':7TR97hkg4'q>0Rn5I015LBQ@}Ne*/&:V0<JBh7Cg+dP1FVUI!e0<q mkZb_NKQ&xoUxlN3b}Q2h@VRl8fF1|T;N<rw}sv]LL'SdI}<owRumX,D,X6Rg`=`aoy*$u&4X.8m*/8WeH%cc)/U,)	8e,mU-qfKY:B5-&pXFo`c< P`xi]^CkL;Y yIn-2V;6D!],~r{*Ec!(]ZgjNl[/F{Kj/F.c?Z=(KO|GB#UT-a)NSqWr[P(|KV62>w=5$3gh_>W3!7dkll=,lu]+Q7l9+	g3%zPN<zV7mR>gob7WzLo^3q;2$Cu(= >LC'j{7sa:>8z'XeR/YWXI/e+009W}%Yb~Qib1k!&Gt$g<$gq_FSfMLoMnxZ"),_d("!6JQhs$s<srttuutct;t/tsasdK:)+!"),30,((40,44),(41,40),(141,18)))
EQ=[-120];_q=-120
for _x in _d("Y`__UPQPKGIIGCACBA@BCBCFEED???@@/%3,472"):_q+=_x-60;EQ+=[_q]
def read(w):
 if w in words:return words[w]
 if w.endswith("s")and(w[:-1]in words or len(w)>4 and w.endswith(("es","ings"))and not w.endswith(("ches","shes","xes","sses","zes"))):p=read(w[:-1]);return p+("s"if p[-1]in"ptkfT"else"Iz"if p[-1]in"szSZBC"else"z")
 if len(w)>4 and w.endswith("ing"):
  r=w[:-3]
  if r in words or r.endswith("y"):return read(r)+"IN"
  if r+"e"in words or r[-1]in"vnz"and r[-2]in"io":return read(r+"e")+"IN"
 if len(w)>4 and w.endswith("ed")and w[-3]not in"aeiouy":r=w[:-2];p=read(r+"e"if r+"e"in words else r);return p+("Id"if p[-1]in"td"else"t"if p[-1]in"pkfsSTB"else"d")
 o="";w+="_"
 while len(w)>1:
  a,b,c,d=(w+"   ")[:4];n=next((k for k in(4,3,2)if w[:k]in rules),1);q=o[-1:];s=any(v in V for v in o)
  if n>1:p=rules[w[:n]]
  elif a in"aeiou"and b not in"aeiouywx"and("e"==c and d in"_ds"or"y"==c and"_"==d or"tion"==w[1:5]):p=("E","i","Y","o","yu")["aeiou".index(a)]
  elif a in"cg"and b in"eiy":p="s"if"c"==a else"C"
  elif"e"==a and b in"sd"and"_"==c and s:p="I"if q in("szSBCZ"if"s"==b else"td")else""
  elif"s_"==w and q in V+"ndgbvylmrN":p="z"
  elif"y"==a and b not in"aeiou_":p="I"
  elif"y_"==w:p="i"if s else"Y"
  elif"le_"==w and q not in V+"y":p="@l"
  else:p=rules.get(a,a);n+=a==b
  o+=p;w=w[n:]
 return o
_S2=set("computer about before hello believe remember behind connection without today together tomorrow tonight example around because begin repeat above".split())
_WK=set("a an the of and or to as is it on at in with for by are has that can will was from be do could would should were".split())
def phones(W):
 r=[]
 for j,w in enumerate(W):
  p=read(w);v=[i for i,c in enumerate(p)if c in V];k=next((i for i in v if"@"!=p[i]),v[0]if v else 0)
  if len(v)>1 and w in _S2:k=v[1]
  q=w in _WK
  for i,c in enumerate(p):s=abs(k-i)<=2 and"@"!=p[k]and all(abs(x-i)+.3*(x<i)>=abs(k-i)+.3*(k<i)for x in v[:4]);r+=[(P.index(c),(i==0)-.5,(i+1==len(p))-.5,s-.5,j==len(W)-1,q,i==k,j)]
 return r
def phrases(t):
 W,w=[],""
 for c in t.lower().strip()+".":
  if"a"<=c<="z":w+=c
  elif c not in"'\u2019":
   W.extend(w[i:i+80]for i in range(0,len(w),80));w=""
   if c in"0123456789":W+=["zero one two three four five six seven eight nine".split()[int(c)]]
   if W and(c in".,!?;:\n"or len(W)>28):yield W,c;W=[]
def _o(x,y):return sum(a*b for a,b in zip(x,y))
def _t(x):return 2/(1+2.718281828**(-2*x))-1
def _p(W,u):
 Q,S,Y,B=phones(W),[],[],[]
 for i,(c,b,e,s,L,w,p,j)in enumerate(Q):
  l=Q[i-1][0]if i else 0;d=len(Q)-1-i;r=Q[i+1][0]if d else 0;q="?"==u
  g=(b,e,s,L,w,p,j==0,i/len(Q)-.5,1/(1+i*.4),1/(1+d*.4),d<3,q,q/(1+d*.3),P[c]in V,1)
  h=[_t((x+y+z+_o(g,t))/16)for x,y,z,*t in zip(H[c],H[41+l],H[82+r],*H[123:-3])]
  D,a,v=[_o(h,k)/16 for k in H[-3:]];n=max(7,min(47,round(16*2**(D/1.7)*(1-.14*w)+1.5)))
  if"v"==P[c]:n+=4
  if"t"==P[c]:n=max(8,round(n*.77))
  S+=[(l,c,r,b,e,s,n,w)]
  if p and not w:B+=[(len(Y)+n*.47,(1j**(j*1.38)).real)]
  Y.extend(a+(v-a)*((k+.5)/n-.26)*2 for k in range(n))
 Z=len(Y)
 for _ in 0,1,2:x=Y[:1]*6+Y+Y[-1:]*6;Y=[sum(x[j:j+13])/13 for j in range(Z)]
 for j,y in B:
  for k in range(max(0,int(j)-61),min(Z,int(j)+62)):Y[k]+=(.18+.41*y)*2.71828**(-((k-j)/25)**2)
 return S,Y
def _m(l,c,r,b,e,s,d,t):
 h=[_t((x+y*t+w*t*t+u*(1-t)**2/4+v*(1+t)**2/4+.65*(b*a+e*f+s*g)+d*m+j)*2.2/15)for x,y,w,u,v,a,f,g,m,j in zip(A[c],A[41+c],A[82+c],A[123+l],A[164+r],*A[205:])]
 h=[_t(_o(r,h)*1.45/15)for r in U];return[_o(r,h)*1.7/15 for r in O]
def _s(c,t,s,o):
 v=0 if c in"psSktTfhB"else min(1,max(0,(o[0]/7+.5)*1.14-.066));x=[a-min((i+1)*.39+1.75,6.3)+EQ[i]*.0084 for i,a in enumerate(o[1:])];y=x[:1]*4+x+x[-1:]*4
 G=(.95 if c in"ptkdbgfThvD"else .15 if c in"szSZBC"else .08 if c in"mnlN"else 0)-.35*(s<0);x=[a+G+.235*(a-sum(y[i:i+9])/9)for i,a in enumerate(x)]
 if c in"szS":x=[a+.27 for a in x]
 if c in"nm":v=.95;x=[a+(.32 if i<4 else .28 if i>11 else .45)for i,a in enumerate(x)]
 if"a"==c:x[4:11]=[a+b for a,b in zip(x[4:11],[-.61,-.65,-.02,.97,1.4,.86,.28])]
 if"e"==c:x[5:8]=[a+.23 for a in x[5:8]]
 if c in"bdg":R=max(-.5,.93-8*abs(t-.78));L,I=(.51,-.41)if"d"==c else(-.47,.38);x=[a+R+(L if i<5 else I if i>11 else 0)for i,a in enumerate(x)]
 if c in"pb":x=[a+max(0,1-5*abs(t-.68))*(1.2 if 5<i<14 else-1 if i>17 else .38)for i,a in enumerate(x)]
 if c in"pk":x=[a+max(-.65,1.02-8*abs(t-.68))for a in x]
 if"p"==c:x=[a+(-.6 if 3<=i<12 else .58)for i,a in enumerate(x)]
 if"v"==c:h=max(0,1-5*(t-.5)**2);v=min(v,1-.38*h);x=[a-.28*h if i<6 else max(a,-5.2-((i-32)/10)**2+3.8*(h-1))for i,a in enumerate(x)]
 if c in"Ii":x=[a+(.53 if i<5 else-.42 if i>10 else-.3)for i,a in enumerate(x)]
 if"T"==c:x[26:]=[a+.42 for a in x[26:]]
 if"t"==c:g=max(-5,-27*abs(t-.57));x[:8]=[a+.3 for a in x[:8]];x[8:]=[min(a+g*.18+.25,-1.72+g)for a in x[8:]];x[24:]=[max(a,g-1.86-max(0,36-i)*.07)for i,a in enumerate(x[24:],24)]
 return v,x,(sum(4**a for a in x)**.5+.3)**(-.15)
def frames(T):
 Z=(183,0,None,0);yield from[Z]*20;F=0
 for W,u in phrases(T):
  F=1;S,Y=_p(W,u);i=0
  for l,c,r,b,e,s,n,w in S:
   g,j=n/17,0
   while g<.7:g*=2;j-=1
   while g>1.4:g/=2;j+=1
   d=.46*(j+2.88539*(g-1)/(g+1))
   for k in range(n):
    t=(k+.5)/n;L=len(Y)-i;f=179+Y[i]*20+4*(1j**(i*.036)).imag+max(0,1-L/69)**1.6*(49 if"?"==u else 24 if","==u else-8);v,x,M=_s(P[c],t,s,_m(l,c,r,b,e,s,d,t*2-1));M*=(.87+.19*(1j**(i*.029)).imag**2)*(1-.24*w+.094*Y[i]+.1*s);yield min(259,max(117,f)),v,x,M*(1-.55*max(0,1-L/32)**2);i+=1
  yield from[Z]*(31 if u in",;:"else 57)
 if not F:raise ValueError("expected English text or digits")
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
   X=[a*.3+b*.4+c*.3 for a,b,c in zip(B[0][2]or x,x,B[-2][2]or x)];X=[X[0]-2]+X+[X[-1]-1.6];g=[X[i]*l+X[i+1]*h for i,l,h,_ in _B];c=_F(g+g[-2:0:-1]);e=_F([c[0]/256]+[m.real/128 for m in c[1:128]]+[c[128]/256]+[0]*127);S=_F([a*b for a,b in zip(_W,w)]);D=[0]
   for i in range(1,129):a,b=S[i],S[-i].conjugate();q=_B[i][3]*v**.73;D+=[((a+b)*q**.5-1j*(a-b)*(1-q)**.5)*2**e[i]]
   C=_F(D+[h.conjugate()for h in D[-2:0:-1]])
   for i,a in enumerate(_W):y[i]+=a*C[-i].real*r*80/256**2
  for a in y[:80]:a*=1.74;a=min(.995,max(-.995,a/(1+.18*a*a)));O+=int(a*31700).to_bytes(2,"little",signed=1)
  y=y[80:]+[0.]*80;w=w[80:]
 return bytes(O)
def save(p):
 u=lambda n:n.to_bytes(4,"little");H=b"RIFF"+u(len(p)+36)+b"WAVEfmt "+u(16)+b"\x01\0\x01\0"+u(16000)+u(32000)+b"\x02\0\x10\0data"+u(len(p));i=0
 while 1:
  N="voice"+(str(i)if i else"")+".wav"
  try:
   with open(N,"xb")as f:f.write(H);f.write(p);return N
  except FileExistsError:i+=1
if"__main__"==__name__:
 try:
  with open(0,"rb",closefd=0)as s:t=input("> ")if s.isatty()else s.read().decode()
  print(save(speak(t)))
 except(ValueError,EOFError)as e:raise SystemExit(str(e)or"expected English text or digits")
