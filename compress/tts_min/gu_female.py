#coding:L1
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
  if x>239:x=(x-240)*251+f[i]+240;i+=1
  F+=[x]
 for k,n in enumerate(F):L+=[(k-o,n,len(L))]*n
 q,t=0,iter(d)
 def R(m):
  nonlocal q;r=[]
  for _ in range(m):
   while q<1<<24:q=q*251+next(t)
   b,p=divmod(q,4096);v,n,a=L[p];q=b*n+p-a;r+=[v]
  return r
 return[[R(n)for _ in range(m)]for m,n in S]
A,=_u(_d("J£*»Ù¸:+Ô”&§{¦±'ÂD³¦qófI„!jžÄãòÓÀhV9òœ(r¸u^/±3«yEûöi`ÄÅÕœÝ™,ˆN&?/ÁÈ…M…û.?'J¦žY½ô	Ž¸TwÙÌ¼ºp­3<((@˜ê;•ÕÓ¢ÌœÌdJ,ž9ý åÊsÔÜ×H[D×ÏûŒab‚r”:7|4Y|-4ø<¢ß€êÂÁÄ¶‚}ruKÔjñ¢ÐFÍ­á!T“aò»!LfˆV‹%©z·6Œxf“¿|vÐ 8ÐnúŒ–…Á¦*qÚTKÝþ+,Ôœ•5ºq© ý·B/NÎyjúÝ:BÐ%m%€R„n#I†OAí›fèv&»æÃ7‹Å¯è`B¾Õí 9LNW¸Ü=Rà›d¹´§õJ0(m©¢ø!lÙ‚L[Y×uó•¬Ò<£‡¬gNËbò$ŒàqøéiÔ…BBÐ`²›XJƒ!'Â5}nM3Ã¤Î”œR‡x}TxWUtxÞV†õROLu—Ï`kh¨P—¤Ø`Îqá1§òïúó_Å7w¯‹˜Þ:‹£/ÄUÏiS[µ05Íº)…¦Ì#‰–ršì  ŽS´û)YÃ’¢µv'&¯˜Í¹‚Ú¢ö…{K¹2(˜/ME÷îøñ<ý.á‰xûYáÒH²øÉºžp…Ë’ªúWŽðÅôX·Ð‹Ó¢˜#Át1–`eÀzf5¾Fm¦PUß–ç-Z½u4Õ½1îÄÓ*Â@ÁØ@cƒßæ=J'.É0ˆ[)[	)ævVt¶î°”g²Ûc+ðk%­ˆâ%¨~TnÐfG*}°~Ö€a= ×BÓ]Ø¿zmýaùÝ®[Á+;cª+Î£á—J‹$[Ì×€=CÙˆY‰íW·ßîä	”å<¢»‘À_¹Ë‡qN>TÏóTû.ì[ˆnŒlµ pT6±pˆvKlF6 ú¶‹ª*¸ù©tNEVvûÚP41H·|t3©Ø©Ý¸D”ÜJ3²Aà93ûÝ¬o™±­ rTÕD¯•îR=¼èôs:ÐjAh‡D¼x›¡’ã¦¡¨3.Dˆ,‰À±ŽŸ?©äåí™?…Ôtøg×à´˜é`Ì‘|í{à2NA›õ1Jµ’ìJuq‚ôy~ì}žzbV-ì$Â#ñ½ dP¡ýÙÃkª+éb‰VÊlæaKl~åjQvm…q7Tœ]eùjˆÅ†ì¾$-kŸôaÓ¯ùÕíÕcLÊMý¶ªŸÍØ×ÖåÑ×ô?;‹ŸÄ:/,ñÒPÏKZ_ä(çzæ“yjPŒÛãwY#C§Ãýí6qªÝÜNOßrâ•ìÊ•)ñhÈVa-w-¹ë[´rXÆ[/¬‹)Ïœï%¤Fh¼1ðŽ!hŒ®ÏpƒÃz~P”øDðN&Iè¶ÿPu›:Âµø§8TÞéX°ÄœÍ=C?®à§²+ZŸVÂ†Š…ÂBùsµç6NH†&á…É–Í“z2×<ï'ùV–÷îŠÝpNŸœáßD£Õ¿R†ŒÂ1ÈXÇ€™°[HÛª,TÜõx5#Ë³ªsG(’ˆóf@!ª¹ÀQ£€ežúÛsè«I¬gM½-siz®åœEÂ¥®Ù¾ÑW=zeq˜û¶-f`v´¡ˆ,±rÜ0Â`ªø,Û¶ØöÄzrRä§9„•€ˆJ%šô6ú01lï$Þ¦Jþ¾.†D®ÿì~ôÓ‚w›–ØŸWïÇrûÙÉ¦PØ'WsÛw;•'Vu8ƒ ¦Nbß©·‘¬OÞ2:AûùQŽR9»•I9çNiÅ5Då9wh9–ÝŠC#	_Ì_Ú§¤ä¨4ÐDŽP›Šê]Iø%ÜmL¹¿²`«îïc÷ðÆw¯D¶ Øµµå$kÁU×øQÿ5ÜbH_¹yRÏµÈ†ÊpUí+FÃ›h…·iª¸ÑsƒïƒêGbµÿv¬H€®_Ö®±{JµUk&ê½É³huh•Í˜GRÔ«žT“†:&–þàU¢U<—s&»³ :„xÒº‹ä,/âø=øæAHƒédo¥{—WÓ«Ú0 ­fÖéM]Ø$+pß	r07rûÌâ$&Sˆ¯Ÿþ­ã!yÜt7«Úšóšhü„ÒÎkÔNÁFHŠÚëÓzÛ$hµ]L’“ÁF|øƒëŸÝŸ;R4¶MÔî•Æ~$‹Šù°`é™Þ>Uøº!ÜÙ9õ4QÎ1“¸:”uA ûnÎ>0ä†·EÌ2ÉW‚¬2Û§Wb>™V03}2ÇÛ¼=ÔÎ_´sjÀ’<}ïë½»®¤žkeƒž$ÿ,DnÊª?ü=ža{nš¸V˜á‡¸±Ö¤jd8I•©	S•Îh<³ £©|7Deñ{i5þúÖ<ô—» bXHÕôùÉ²¢ÒÖŒ¿_°öxPI‹ ½±Õj@î·!ØÁ±.âlE:ø³¤Â§w­9Ë%íùÓ…ÌwoµÇï[b¥^ÀÐOü!¯»´½æÛ•Ú„³—«àãáÔÂSFI³fþEÅµì›|>šŠÍ[tîÄ*{?£õ¹Á—T,ûÞ€ÎÑuÆÌX‚îØ‚ãÙcÔI÷.ŠëÒ<jwTîäJ¨©†rkxÏúfï‰¤&Ì¿QÑ½JÔ$Á…!EËXôà‹¤—LJjš…ŒÊÆcSÖNpòHÅìÚô¤-<œ[ñDù:4ë±ÆöÕ”¤`Ølé¯hUÁš+v¨‡uÑi’°ä ýQ‚Ò­2Ÿ®LKúÝx`œ¹¢ÔçiChý+hì!éw¥_ÚåSò$·s  <c_'ì7I;¸wÔÌãyÐª –ÝqEDTT9r»­qy;yÀ®äUÓMú±:ú9à@¤“È-?·´÷‹¹á¼&þ·¢kÒÈ¿¾Ê¼,v7£Èà…C¯eäƒ°,KSŸé5þ%ÆÇƒh)È§èË~÷—Øêmz{‡ÍÈ£kuN@Ç*–[¨ gˆoÁö·ÙæÊ3»Ø	Ä—™ã7ÙÚøºð½f(NÝ4øúV  Ä¥Ð‹­´Ô*‡û%ŒÆËÍÇÉÿÖåøˆ]L%Ð=ÆÇyaÅßAž&8‰@¡vBŒªp‡QŽ>FÝ-îmþÒ€þ¥RªÁ!êsw}9˜³»š2Øðj¬ÀU×ñ-øû”9˜tï¨ŽÝ5¥¼rìÕCfdÞÁmÁ£1¼J©¹ÚtqTÒÀšüXýócê£»¿w’ À÷J Â&ù¯ä¥…}cµL6ÓA]’qB¹Õ†‚î·/™ayÚþç÷–Ëb¨ßÈ@Í­ÓŽ‘Ýx,“€-	³|M6QéÇb›uJžEB•šÜi­tñPL¯Þ•2‹ 7¼ÂÂ¼pý1/Òeë	y”é®€iy¸IÖø+é'¢eÔ~C[ÁH@nÜ{EÄÀÞÌôÈÏ0bDÞ¶4ÉåüJÊÖ„”ƒ“ƒj]¬No:gýÜ5NnS—¦>‹Ëv‚øŒ‚e>2Âfp¤K0ˆX&VDö¤É–‹ÇÕ¦+]ÈioÛnY—=Pù?õ08S³ZPˆQ˜WÙ¥¯U|ÉŸîÏô¦2X×ÏplÚI™s5ËÄE÷aSÞ¢ÄŽuÖQœÅÁÄéõ?1à.æõD_˜rä!ÿfV¸³ÙS:WHËY@€¦'ÔJí3ñ#íÙMÕÄÚäýÖw¬…Y8{ì8[zÂî—æëTrÄv+½A±‡­°eqi™sEÈæd¶Bî&ù%y‰4û91zŸBÃÂ;>:Gºa‰$–uP¸Oœ.e¾óa›…þšb…'wÃBÔ‹„‡¬oC/ÊÁõ™Ç»(ûÀø	ÿ,K4Ž°‹ƒU¶‹ÉÄ–ñîÖ%KkÚÿ_²ßŒmá[9ý¿‹‚l‰Y9zóm½zä—Îø¹Æ8‚àªoù`?”Õ¯ßµ}ŽMC¨sº—QhZEç—ôºZïUzÿ€šžN?ZèŒÄ+¶XíïK£³©97}‚Pÿ5OÓÈÂU¿–‘ŸUm€Ô¡úKùŠõ1zÂ+ÆDk²ŠÐ!øx_ò¸ïp;YD=–í‘Øür'V÷D¨w:«Á– [oeƒ5#å¶ÈËXŒŒ–¸•Î$v‘UÜßºü†­ö â5mQ[“BŽêuŽ üå#ä)ƒ÷å;MÔÊ›ÿw+µAo˜å#-È¿±u¸ðŒ£úÒ£RuYAï»§Ø½[Ô¦oçÆdˆ¯unmuþEÛUX,füP,ïGYë‘‚F¼+vŠ&cC[‡±Xk­!Ä³63dÂRqo™…ø_éO$J¯fc`Îå´·,ýeœ¶•E”í«[l¬—(<¹hü/ëV$TÔŠ(×)|Øæì…nÈ’ö31	aËIÁîö÷8 çZH¢âD9áq†’;îT—¹1³ÆänÜíáèuK­3•-D[Ž›66.}óð4Ùù¯Y (Ì2¹¿‚æoŠgF…èd´¿‚öVÐÄl½êC4½«»ÍÑMª6$Ï'æ‘ã;(²;ÊúBÝè&T'¾ÊÆj#Ú;§/Ë«Ki˜Š™98]9h¦ü×ÖšïÇ©,È‘ý²&À-S‹Ú{qOu·?“ŒyBg•èõÍoD'……pZ¿Zž·ÿè2¦í+ñøÅÁïâ¨Î+>#ZýW˜6ÛTYºFµ4d¥¤jdzr„{ï0ÊØ-SŒâ»Ï¸!'×÷dÖ+¹€´ñÿp“™¡R“$ìq¾¿Zª½)‰†7!YÝüô*F]ÙÖáAÕ‹ÊŽœ~vÛ×uj±è0qC	Á[t«LÐz`4êÉ|n,An“ò@”a˜˜ûB'7!¶çC¾¯»ÎíD+±i÷Gšô_êò÷Ë&6}0åIöëÓFZ¶§¸€î‡t”ÇÁÒ go‡*åð—•I¾U¡&$î„Ä®Oç€’§üT~ƒw­»E•´YpÜ 3_Š—hÕì»O¿	O'ò”§Ç›ÎÙêÈ²²ÔVgÀ“oMÐè‹„¨n#ÛâÌkÝÎQ1ÍNÕÛ'ÊŽÞ¹òP40w&2|ìë?;ùj.±w—¿Íè¦°è'ZG4ÐöøÃë]¨!˜2Ä˜ÎöÄ|§¦4ú©vßgŠí}N{^QaKjÏj<]­‘•E´"),_d(".I¨õ#õèöŠ÷4ötõËõ6§X$"),13,((215,44),))
U,O,H=_u(_d(",˜ôìèÐ«is>lÔúKo¾9Èg#@á“ÎàÿóÁ—/fÉ©qÕò:…°*pUž‘L8“^«ZxÐÓHÅ}ÂíwóV‰Â¸!c¶kZºi?;Iµ¡5dEÉ	c	7qÀƒ`Vd@oóÑ%[SQkÇù…ZÏÁÇvÞ„‡äœÅó[$ä'VEÀÁÅ†)&¥à2#“I>7ÆI¸ûªD—º,eR¥ìé¨yVÞÍj˜e`î~†G.ºWX€:#é2Â×|´þ‘ü£7²ïì· 1#QáKñÃ¬Z‹¾j{¤yØ”b¢Ék›ÁãB7uäª¯Ðó`zˆ{œðí¼…À~­í(?ÉÝ]¡+LXUšYù'ÈáÔªÊ¹Z=úûÀEÐæ=SVÐý ~‰‰gòZ/«û®ïYµ«§wÆÉO›2µlx¤n9ÅeŽ!…QÔ¥,Ô·pâÏophêÑ†iE?«`n¹–•Ý0}ýíãÂßÊó#YÚ9%øm9~†>Òx¤W•i	†²Vàµ€LúÔ°8ô£ÇbÐñ@¦Qx_ ÊiÜˆ$9šGÕÆ‹4ö?ÇÉ$ÆG×E×„Ç!ÈäÒ¦_Äü³º³Àø¨j ïâ‰{u„È¬ÿtüdL;ùŠý'šDoó;À5ÁS!î:‹ÿ_?f£ïyî²ÂáÔ¤»3Š¤7,rE„Hãë®hŽÆÝî~ñök/²ÏzêÑu!òwÙ>mUþE‘u´¯äñxµÌ¬MÔqwÏjÓè›ÄÛ„²äõüƒBt$uÈ:Ý“ÅmÄ{½xÓ–ç6.üÅÞ½ìõ›@ý6 ùSUEÛna,Ã¯Î>¶äp…=¶'x¶ã×Pî¢iè/ò!“£ek»â–½<Xk”$¸Nö6Ô¤-v±‚à‡¶*L€ß#²ƒî˜Ö@‘Ë€Æfÿ²Zd^ˆ8ŸÐwRêšìÑè×)îíèþˆTÄlŒ½)O!$F+ì’á².”™k9óAÆ?2ŠäHÎ.Ë˜3&P¦ªÀ6Q ÒE„Ô[%mN+p÷ßcèŸôä¼„¶^ê–X_…Z?ú|l9¨Â»}¶±Û‰‚3¾1Ç0­äHq:ê‘•ìÄŸÐzBfXúÔ!U¹Ÿãô¼XF	¾âZÎr.‰Ó£hÄrcàYRgš^sJo¶à*Â^®@p»‚Õö`¢ˆ¸ÔÆûUú¬GDæ=¬H§)ôXß™ô+;À»ðçEøoÏ5Ý#¨ÐaƒŽßù·­F‰ÕüÙ½3#í-G‹áŠç¹^é½…EÐü¹kÙ ë˜¼¥ÔÎz©¸ÄÿûãÖNù¸´8ú!%(^‚àG/óM8ËZ¦q}œ,¾?ÒõÔª¥;Ëgm&&•e©=ñŒÜ:=p`ê‰ïö~v:Q %úY€&ç¤eö¾ðŽÔiÜŸ{ÞcâEv*ÅáR7ºüYM»h‹ÚøM÷`£Hh¶8æ4¾%N©ºÈûì%±B’Ž=>ÞØÌ}ÿ;·µ§ºÐÉ‰É¼ÊŠž+9ÁõV×Ü>ßÄ`ÿ+´dÎ1F¾w‘(7®}D¤U‡~^Ç‡Ôì:Hë9&¤ÖÞpÈ|	v¸Nåx“ªß±øŸ$ö€ð¾-‹›þõõ¾Û´WIéÔFµüfgKiáÂ`“>é|ß+{k;Q†ˆ_Ïyƒ|BhSH|ˆ7à“¦£¦¦?Ÿ²B_¾ªšå¥—!¶#EÛ<ÔQ33L>pª©“žÒ/©Ê<ôrö¿Íw[;ü64a¹|×ÉÕËš©Žª½2ºÏ1V1èÐ~çé`ë°B&6«F†”¦®]AÕ‘°¥€óg“Sl¶Hg 4ú”ð#sHµÜ­'Éër¢ÈÛÁŸº	úc2‚Ñß­­ïø9~ £µ	_ÛëŒê­EŒ×›r3W÷íoÐö3g S);á Êyó`X“yij÷ÛVBlI:Ðù¼‹CJáüì_ ¦ÀzÆeURíø&M¢TÈ#­½a±¦Áí¤Hë`9Jñ_UªØÄãåµòRý¾áûã¦ÌBå?-kÊ…N¼|¼’äÙ8ýûÁ	œöÇgšÖ]®MûûÙšT™çÐkøWÃ¡dpÂ/€¢­§§¶ÄžÙ²r¼vÖ„¡¡ýKØ´”'DCæÝž¾ü&¸š#šOöÀš¥ÆÇ›%F	‰KN+Fc*wA|Ñ¼iªôh~½í«ÝùÑ&šU,ª–©ùZ¶ÎÍ*‰¡É•côõ|s™‚c@eM“ÞÐFFz¸mêâõ3`ÈÄåÝãù9³/þ‡ZÃº‰—ˆ÷°Ñ ftì‚‘]!*õ‹†!çé¤ÂˆŽ´dü¶BÆ>±ç»ž¾Øgß©…Fié7eå'—z_%¡òªIÄ¥@õË“Ë~‚	ŠVWwÖï¦&Fx©ÕnÕº@²öYìÑ'±oOFËúíÀÒãcÕÉdjáÐØLi“ùë~þ¯yª:+IÀåvOÿÈxWÉœ<ðâ[‚Z„ŠSq(Ü¸†´4}_ñ¶ÝóôèÑƒ°åbÄöñäüQ»UùþŸVB‹½Ó$.Á{PcE‹ìˆ(vñð½b•¢‹!3=ÈüNçBfH8¾Œ_ö´_ÌV—7¡dU5V«¡Qü}MYÁ¹O?z¨ÒÛu3vÔßŸK¶ó¬ÿÉ+[†lßOM˜ò¨Ì‡Ô×3„?ÔsÈÒÍyÅ*´–#!œîÂðãHû¸eA5VWyPì¬Ó‹M‰/I©pO¤J¿oÜþð_ä(Ú›áòC¡¸§T´Î¥íçîÊì²xTe2ß®Õ–mýùÀ*±0ƒ2†÷Óåî%‘—ÔÐsð<¤Ïw ÜÀÚÅÜ¿ì„Ù/%Ê|Þ¸EC¹ú¿'1 z¥´)¢VÁÓhpKã`¹ÁîS´álÚÕ(º.’Z(}¸¤_¯<3ß¾5VWK†L'ë?‡IÑXvî|£ûFÛ|Td]pRÂ’ ­ÌŽM(Ë&ã½q™ šg!VüïÄîø…‡´£ª”¢Œ¼ju]í¼ÝóôC<Q$»v7©¢´HáÛ[=^øè,hÜ0@e¢@ãr²V¶‡»´‰J¼?Û*0Ÿ2 ƒ¢h„–OáFª~ŽŸÊ6¨>âjŸ¶ÛIÃ“§ÀdÄç‘!ÚnôÕÄŸÓÉQY6^Zq†ž‚x¿çZóÒ§J4O#ø¹Œ8‘nbTAw}éÊ[®1ø¼éãY43õ’À½Ã˜ýÐGU¯¸t>²ÿÖ•©ðþÞgû—2ý½#ÈõŽN7²µ!%ß(òF¦®7€f±gÞ	äQ´ü­sj¾Ïñ_¡;-°¾˜62%ª5TWÁÀ–Â+/år„Ãæ«ó´p3c%i†-Š/R$urIE·„I»QqBÇ“F¿œ(ù•ž8†Mâ©¯û´A‰ÇÒòbÆ»H7cys6StG@Œ‡€îFJÂ¾ß~¼ñs³Ú·Ÿ`¯ªÆí+õz?œæx&¸òÕwƒß±fÐÃ(©¶¬pÄc~A‰.Çó!huÞ¾â¦¶ÓK&Ò‰qˆh9VDh‰!?¯I÷As&³OuAâÊ•Cbc±6â'<ÃÇv©¼ÞÐrbU(óKâtØ'@Ò?ÒQg·7Ì^ØŒ¡{á¦u÷^»J(ðÓ/ù%Q´›é<¸ù u'î~zì—Qö“Á!#”KFu³Ó¸S*&n9õ¯²ª¤‹À w+‚B:ÖjÌh•ž$1¦žÚÿþ>´=n¦3˜«XB-CUåj{4Òæð$+‚7ºpÇbY3ëúcoÞ2°>é×ŠÜ!ãSˆ-Ù]qÍB“‘RøôZ›=Tÿ_‰î8þÍ4ˆrˆlš’¡šÃ•+dîXî…tšøBž1ŒÞ¬¥‘‘Ót0<hÑ÷àÓÛo‰Ð”òªÉ­‚Éo9°: Nêþé.ïadÛÃÙGã1ñVÀÓ>ùT]õU¼ËÏp`Ö{ÕÂÛ]ó±f{Ûµ"),_d("%;Ly—Ñõõ>õ¥ö;õ¡õsõPõ8¦{[;3 	"),21,((40,44),(41,40),(144,18)))
_b=_d("§$['`%Ñ!réáP§ÿ”?›/>i Dö7q•ôU°Ö¨	“8°„s	BªR");BIAS=[((_b[i]*251+_b[i+1])-12000)/1000 for i in range(0,80,2)]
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
