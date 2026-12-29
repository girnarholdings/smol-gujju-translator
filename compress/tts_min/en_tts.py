#coding:L1
P=" iIeaAOoUuV@REywrlmnNszSZfvTDhpbtdkgYWQBC"
V="iIeaAOoUuV@REYWQ"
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
_A="\x00\x01\x02\x03\x04\x05\x06\x08 :@ABCDEINOQRSTUVWYZ_abcdefghijklmnopqrstuvwxyz|";_S="".join(_A[i]for i in _u(_d("±£¤4|¼dóò¶ÿ:à­èg!CÏ[É>ÇÇþ·à(€pCî¡ú‚ÑAHêõª©ó„YâRöpÔšoÚ£dáê¢z¨ÓÔäUlïg«VÅZÕ°/Ådl±´ž4Í„–°¬S¬s%aè‡mˆ‚K™åç7X±‡/þ0ò_,Ú·ž•~¯M7¤£¾«V¡DjD{ušêÂYšIå	]u^]Eó„Óõ ö&)'i‰šëN=bE]¤ŠŠ´©`t)+âÇáÁâÖ®14?Š¬ç¥KTÐ‡üy“	¢é'‚xÜKÜ¢D»r5)3Ê	õôL¸«) l~|±‘j)) Cœ:qÛ+€€1ÎçNs¬í¸-£¤ùƒ£øçZS,Ìä™Ý¦˜ËyêAŽìºZù°{Î§G4W¼QrÀ3+<YH R÷©ÔÂ:»#õsL{ó¼}f•Øþ~sØ(gšß»{‹à+ž¯£‘T¥€ÜÁV>vRW ¾ñqÄ/¹@çX4«M¶Ú–j¸ÙàYr‡§€w¾^”š,ª²ocd¢öÈ$¹ªN‡ðBìR$/´qZúi+öIƒžûè[tFŠ4QÃ°Râ¥™Zº¯ÇSü»¡™±jCZ‹;£ÍtÿŒÞPò»ãÝ¸qw Ñ¯”n|,SqŸs¡^èïhçR‰ü·¢p–þIÔB…òGšÙÃJac1˜©Ãmp$±ÿ–q&N÷XÙ¾€÷œmôæ]×uXŸ¶Cý¿Wîˆº­þNÏ.Æ>Š¨Iªì1®»E®oA qì@œvdà…ç™£ÐOý¼ÑÝiw€Ð¦Ë-ÐU;”Í3Ž¥ª+üÑ×Yo	Õ§ˆÍfŒæ‡8äíâÂ„`–p²Z‰i—&	„`Å˜“‚ÐN=Æå_Á(Û	ÐDYˆÛ‰»Ò`A{&Öø¸X¹¢ÁiR1B)N$D ÙèPôôžÝÔ=—¨Jè£s—[@o‡3ùZÖgÝƒ–™ËlÖîŸ$Vq?|×‚Wnóžî9JîB¸×g`ÁFÆJ¥GüCJ@cSYjî­ªYêX p¹Ú¸¡Ž8ý¿—ÚÝH‚ö:n$'èKßèÙ¦Žgº•áçyØñ›Y”ööJU	ã‹]!>pGpzTë>²)”H‘ö¯6^£`ŸƒQuA€·ÉŒ×Û+è­ûF²ý«VÖÝGªgÉÜ	»½û%Wó5½/.äçóä/gp}ÝåsXßž_U•Õ”HgPEÚ iva›ËˆT8¢6€ß3~S¨°äìt{ïZPòËKÌÉt5rÆ¶Û¼ A¾ž;e!)óà@Å¨LOìq¡ïXàÃu:?‹EeWes¸™O¹›£-¥vñ1ï«ò´æµ,l/° dwŠî ]G4d¢eÖÍl´F›bp%>Põe	Û³–	uûzÜÕ™hÓ=¾5a§»òD•ìIy÷ý)üšÝí³]¥“joò‘sÖÆÐ;²ËØ½FËÉeŠÉ“$h_dŽpyú&¶l·ÓZ¯¨XåÑÁÍ(—yÍß&kõw{²H`¾53B<‰/þmßíàÐ¶ÝÒ9ÎBéL½¾lO¶2Û§Ö¸‡ùóÊþ@Â;[WG|l¨‘ °^M‡ðYÐË+íë˜ýçpàÜSý[<o(uf¡!1	‰Vhè«w?ÚN:,&|éøÅ–Ž-ùí×”D<Ï¤“R¯ã×æYjÑ¬XÚ ‡DŽ´ÔylhFê/¤|V?õô¸2ùnàƒ=ì)zéËÚÉ	ß-'[0$ r˜àOœÍ‹TÕÝ­èLŠQŒÞEÌå@¡“Ñòº}é–`l_y»ð¹ÞþÁšABjÂ;lý„«ªñxÚòìöeÃn`àã{•»mìá{gƒ”i¾t¦'öŒÑæDAaFÁ‰¶Œñ,Ú¹^NDáÐù3F¯Ó;±ÝáÙ‹žÓ˜/»/šVÄ1 žºéRKiW®ÎOÒÑ;]­Ä*$°;ú+Ú>Âæ5R°£ªidm‹þ	Ÿ½DÿCÌwW“;Ùqáõ“~ÊTgõ Sí­+äu³§¦¼ÐZGk/á¨UæÝƒâÐ¢.Ð_nÒj6Â‹{ü«SãsÂÐt³9ªÉÇïöí=IT×eWoŒÎQBþ¹ÁZ§ °Å+( ’§¸>¼·b‘;-ñM}G‡¡YVáY0X DP•nq¾ËEc[ãWDG#¿þ~$]K•¹ÖÂL´ªç‹äÎa¸ù­H7,Œð¾:£Ÿ‰qÔd¸ã¹V.küüƒîcæšB€X“¹8FõTà¬yTÕLâŠ;©•=Ç+Ü— ÎÝ:ÇÓQvii~7Ü[Š³U¾M,ÙÞ;m'Ê¥‡Çn$àTc£ÐR¦­Í`¡ý¡2vu´kãçG1£!Ÿ†a“{xyçOÇõ©˜{ÂÉ¿µù²N=OJ+÷¼åÇdYÆ>_ŽJX´¹`°„Sx±Ú7%Vm‡áÝnó^'ˆp(ÐùK¤ÎTA06ãÉ;^~ë6¸CÛúe	ªêIÔçXßò3ÒÔ°òÛäålÒ>‡…RŒ>º´'/²ÏwÈ%–UÓ€N8é”Hã{y…¢âŠ}3Ï±xmhe5^XóÚô®}z‰Á5yŸÁOŽ&Ø3šVÇÖÇ Y0Óä2¤cÒŒñ?ŒÈQîØsUÇÓdƒq:«v’GX5Rm±+0[¬±§1fN?¦¾Ü³TòeÕ4uPÏmøidqâvO}Œ8Ñ­ øRôþé,N&}Ò¢ßjd÷QþDU£Ô¸@V÷$rÁçõµûjÀËœŒeÖÊåè¨±SÐŒä<|ÇW3èšG¾Í]õ¨*}Wð3ViBõùŒÊ?On¤ñÅd½w*RH„VµNÐ1ÇíÉ¹¹AáÛ6í6×‡ÎÉ‡q³Þf)9Jy|£áN3ô(yg&U¡²ÈÞok9EšÓg©MÞAOq~Û¶ÌÚ÷Gnü—'ElCm¯¥÷?:)%¤·¼ƒI¡ü>À+­ÏˆiöKµÊ'^óWc‰8BMø¸M6ëÛt*Í˜¯Ñ7Ìã“éL¡Í_D[Ämèõ”…œûµ¬6ô­jÜ«£öÍâêÚ™àƒ™I®ÄH—y	&B'ÍI½à1^¼ÛrÂ¿1<IR®YßOëý-Å t~ñ±ÑçÏåúAÈ¨5&QoÌ*xdÁcóðkŠ$D¡^ñ!Ú°Ì¤ÜÔ{Ñ;Ÿô.f)È2u­tHITÌ_ŸA ¡*‹ÕÁOU=«:xš; œ£kØ1~ÏÆuoÀ9d¦[vEEÆ/ÛêÚ*¼s(Û˜ðÏÇ0ø#þË¦·¡õàO<Mk4 ˜ÚÅ2šKâ3Ì— ó½‡ï çé‘.¹_6Šï1eàá=É+ia©dí"),_d("/’ž6õµõµt U+(-.b+#`õ5LA ?œPõ~+¶{­X6;P-"),0,((1,4172),))[0][0]).split("|")
def _T(s):
 d,p,i={},"",0
 while i<len(s):
  n=ord(s[i]);j=s.find(" ",i+1);k,v=s[i+1:j].split(":");k=p[:n]+k;d[k]=v;p=k;i=j+1
 return d
words,rules=_T(_S[0]),_T(_S[1])
A,=_u(_d("Áœ¼C»ÏW-Þè‹Ex×šz^Y±*ES”IZ(­©êHó¿žPJ˜Ç^„_«»›HŠÃü?<M5Öù+c§¨¹ë‰‡™¬„<¡ûº¼tNÃ˜Û¡ìEÇâ0L¤.°° &¯Ù/Ku°,ÃwÛØÚu94ó]#ô+‘ŽÚ˜ÊHYÝé.J2kàÕ²ƒ~ø´„°·:À	Q—lÌh^ )ÚÁ6ÿA%W®8éöÁ–Ä“wKŸ”1´Å1 )<¬…€1q’‹:Ý}U‹ºoŽz*Ò4F–!–¦bˆ‡5ñU´Ï«{|×]ºTÆº„Fjtãab—-1q|¯«ÂsŸt}Ÿ<ê‡¡úú¯4m·&8ùŸÍðÊÓ™4¼1¡lG·ÚM³BsSÕÖZ‘çÕê¨Œ×ÇÏj¤—€ð8ZÕr(ñ¶ËÂ¹f­R~uä;m¿G}À4eþ…nÇbxïÝSõ­Žâ)N¿Å–]å^ˆÍšLàÝoA)ý®–ÃMiúÀ?3ç3]}ªz[ñBïÃõf+ŠŸ•r=Ø‰è±N*°‰¿*³ñýJ&2+äR$w÷:qG#]^–`F­qPS&ä1íANûºkI[¿efö9rÑ9µé2q£¤²òÕNƒ5áHß¬Œ&»}pˆ^ø]Í¹ŒìKÓPÙPW%cí…:–M•·ú¥›)$É7ƒÂï¬eo_tñkz®—0J›Þ3~œmàÔ4›ó„Ð»È,zžN…/ÆtÕà-|Ê‡¸¯þ÷×Hbèõ°ÏRÿº6›2kÀñ0}‘Ÿ}nèAŸÂIý}aNÜfÜÐ¼hz`,kÛ±»eø$RÓ©§J Är?>^Å¡¾ƒ¸”à¢”ê®5E^Ò^Òàó™Í;ZXø<ÒÍDjÉ·ô#ñÒ—@Î¥Êq)çmâTÓKÃà]/¢¾éÅ,„”ˆí^9wéý·Î‹4x‹ÇÊ±„²=ðâ×ÔQÊ¸Ê]Q¾ïžâòöX$P÷ºŒ]‡bºW Mu bc™8ý4ÿH!V»Xù§)3ŒºPë®sîYšúFù¬ì üb›ž‹'çÜÕ	E‚NGk‡¤a½G¼>búWN	-u¤©|² 'Æ/FèòÞÍž‰ØýÙ¼í·?ýx#³‹ÌX©*Tƒ<	»a“*l›´X®sKCáè–Ý4åwÝ¾ÆžwÞ–™Ó€³l•“æ¨¬zë kÇxõL’#¦IôJù™Ü6O]šW¢!Éú…ÄÜ;9g?´xÏ`¨Âª’EÕãÿ¤C®’å'ª1­±ôPÂtËý^Ô»>”<+[}{áBªe9IJ¬É[M—mÙ9%ÍÿC5ƒ@ÑÓ³cØ>¹©Ukk«Qn>.[Z€ñlÝÃP±g¯©ñã fóFBUL]Lø€Ç¥@å^t[My?§9_¨ØŠðb~FŒSêßÍïR9±(=BðpÔD½•ý‘æOFûšýh¦³šQ‘Æ³“ÖÒ0œ°ˆ«kƒqù™Ú¯ç–©XK0 Ç®íÅ`ºJa'‹ÿ¦h®¬¶c&—q`óé‚àTkå~Ö7çÝà[Ú«õ²PJÀSõ€6,)ëw6Ñ†Žß6àIZÝØ(b‚„NË÷hü”ÿa‹šÝˆ0g(§ÚmN„Ê“–¿CeÝÑiÒò–»qyŠ0]ïØéZÓi'ÎÝcãoÂ¡ˆG•ÌáX’.Ûá.½ÉxÊïVÐ¾l¨RèKn2zàÇ…”´ç¿«¼ù_èl=	‘í(&ë„ð·•0Ð.TR·&vÉ°ûŠnõÕ/G	ð/ìË}ú´Êã`’Š¬µ¨xmèÐÎŒC	e‹‚9Dzßc¦éçÄàÀóµMQà_+¯oz0©1Gæ…î{/«!ëÍàk4i‡ÁÒÃÊDC…q@õÌñë)­»½ž/öºÉÐ¢í'e{é!nÝ6ã•»Up/˜Æ˜$ôÂ—š ÏÎ·3¶•­°dýƒ/Á$÷*mY6iZ[­¨ôLÌö–&ÒŠ¸-‰…~ZÌ¢XiïÙùõS„¹4óCƒí	yÛU2¾ÿ„åäZhË_Ð*áª:ž±Ó-ÚDy'N¸%»ù®°DcA™Eôß)?IãKJº fø~m™¾à¦5=„ç,Ûé«:&öjQmQü“ÆVICp,šÄéL­{zúU­”lfìø‹OpÇÏ¤À±Xï÷²Ü­o…ðàÃ¤a{å~1îŽ¼1V-ÖÄju2“NâÝÙ`)*S‡~vd¨¯ªí™M/U‘6÷W´ˆ8V”ðruÀ|ˆ‡P÷êÙË~§œYÊñîà,­	–5Q‰hÃ]	~A>šüfñ[s·e9ÊaÂË­„prƒ¶ó­nuwåpXrSë}ˆL_²~ŽI=>Â#©žSØ‚hU½•)ª2ª&éÞN¦ëyéAŸÍBi°vë¯çÉkéµX‚Mè§×p[´ID<BoA¥ÔÑVÍnò_'ÇX¦3FQÈ_5rðd4+® N+Ûq,Îé¼*ã‹ s*Û¾½ËÂ›¹ÄO˜VDÖúùÓ=Õ¨‚âÅiuÉLf—+¯Ì$­ãE32òdÃVlU@ïÛádÒŒÔˆMê™aÔV$ø¥å„ú´jØ×…9RoÕ‡Qój¹·×cy©ì×e8^4@‘ªO[Ìnz{b¤hòvFH0tÁÂmœ®CÎ6DüþR4}3°ýÄ©2s?{s…HÜQCù§‡ëWüt€äµ=5„oä©QÙð×bF´<ÁÊÃO¸ÓM=JÓT….D9~bEï¦•8PòmèƒZ´+¯NM¶îÁÐú¡ÚüÄiÜÛÎNd¨Àçîþ%Ì —aÖß.Å$¼Â±‰0·(1Õ­bmˆxìê7·´3¦m§xYMÂvûÛÆ¥)SÙdzÕIS1¿vûs5Ý ýð˜XÄ(ÄNäšOIiÈ9Õ+2­OIO©›‹Í¾„J¸Iôé»m¼.´’¯‹	{+Ìˆ³hT}IOQRÚFo~ãþõä®t›àªS¾ËP>tZaºbÜûûyÌÄ»&KDD#vV…6ƒ“T ÕÓ†-ZNëúm¯…@!M`LÑ9ûlÉ†'agtïfbÄZ<…ÑAwô'S‘c-ùWÝ°å ÎaúL§¾½Ÿë˜0§±¶‡qÎƒè¨w¯€ôX±·ÇXÕj€óÏ¾‘b®?¶+G¬ºñŽðú–‰ETËË[¶ÓNSf%1Õ5Ÿ$Zxõ)a/zÈ–íd	 ™i»àù§Ö™i³åˆšÿÅs>ïõÊùi¸íµõ{Ñ³ÈuO,8Úí20ç »@%ê>€pÑ_v­¸­§Aúæ—:[aóéü%	/qSW<r0Dªñ;*Z„G*?,bÍ†ìÓÛ&Øæ4jgPyþýg/W­þÆqîdiö<$è*˜¼©¢]‘Þ^„Ss2›ÜA|V²³2àg(¬Á¾ÐlÓj´³uö{ÏžëÖ¦œt$õÐŸÒ…I$¿¾Ÿõ]q6?U+	°¥ÌÎR$I=Œm‹.:‘Jí4ØíÁ50oDN²Éœ¥0äpm,;/‡Îü	Ú}<Ì_‚R»÷T¯±¾¡®†8Õr&û8–l>Å<ÃR<p¼B8~tD*u‰ÙJKqó]Û´j—>ºB%–dphŒŽÕ­¦uZÅ“¶Š5É®ºFB)·Aß{˜òý+9™&ylÍ‚¦tŸ¿™î¢‚y%>iÅq]tTg©}ê*ª¨Ül-F±Ö¬$0çÄ_ªáº¥XûüÞdM/u^MŠ ¢àœÌ7¿_¸Á›Má tüìÒSå€«QÚWsŽE…¥o!ýø·ö¹KòHÙn‘ƒ‘»érÍóSå+z)Õ'2wý:ãî{Œe¬7PÛšjÈ&	‘îŽ^]É‹;ÏD(BÁÎ×Ú˜å±š›/Ã“r9)7EOåvkØ'B¤ÊL·´¸õXò½òïî‘µˆtBðRßæ*P}3ˆeu)°+ÙßÇuu˜Ã:ò÷!k7ýÉøöhxÄØ1¢Á^ü½Êß»i3~±;¿ëzzzpë-¶(¶v&,­bÞ|¸«>~CTõ“U‹I?Ú>Q›¬Hb™Ý,Pãƒ†ÈŸ†2Ôžo§aûèš©žÓD&<4ˆã_®Ãòü?„`y’/æM%FgXA‚Ùæ‰I*f¡²?j©ÏxGý˜	³^yz|N!s#é€÷´•¤€˜x¹jû³y@X¢ðÎvCa „DËH„´{‡Uf= B` H)^#­¯0V‰·Zÿ³[.l÷fK›Mû«ÅŠ±èÙ~3#sè[¬ÈSNÖ(sTË/Š­ç#•´34ç.•þ*ÏþM—¬çö—ñMµˆµ?©F|¢Ô“†Eg˜M‰<{Úß—ls%¦IX¤YHûÉ„~¼ŽßàûÄ‹k´'`Êwoxçhœ–Bÿ‰~Idä‹¦ÖœÛ8KÓ³yP«á¡mEŸç7˜ø£5Ÿ•J„ÊIøqÝ?VB%†Ðð—]ïùý½š°Ø:õaÊó$´.}…ÑØ#¬1[Ä¹ uW¸‹÷jøýìbåÏ7ò§Ñ—+öI´%ûŽé^×ÉñCaã¾ÇÏûBÆ-Å¤…Ù&€aAøš—D€1y.ï!±‰ý=¥V§¶>ðó¦Ioª·)Tž”Ãæ¨e®‰é|`½ŸJ4’áüN•^Ò+†„UÝÃ×<{µõ´$ppˆ‰÷Îë­7¦ p*’õ€Q¯Â°ìôzÆ7jŸ‚Ì6BrŠ~AK1–âd4òœÊQ7WM€kÔó¢èu¼Z7ÆšÇTXðƒÒ®J:Ëx ïf;wº”7Mî±rüðƒÿ¦÷á‘ï€äG¦?(¾¿„1>Ýu][Õ‚¯'KÊj œ5wwµ';ˆÌAOj Ê“2Báäof4.„ÍÖ¿2”ë¢œ„¡°%Ô ÀCÄ$®Óê<î†À¿w¹Kn g{F]öZjJ{Œ½Eê±§(ó¼ø&lšIsIZ6|1#/à‡–Œ¦Aä	5##ÙíÝ©!‹Ù°Kg•U±¿÷å™æ“m.»«r@W0úàŒÕÖ	‘uPFeÿ¦Òj4uó<Èš)[•‹ÇY{@+ž8´z»£ÏëG tm~@‡½+ $©îh‹:<ˆlÙãÅÒÒ!gdõ°ÝÞ1Qì`bGåijv8º/XÇ‘&g?ä®tn@Òš3ŒÄ“:ÒË/-Œ„{ªX¦Ë²øtÚ³³2!Aþ{}Ù€œ÷A~‚íxí[Y&ø0lfl ä{v-4'J¬ÈD+çDÒàAÔ<Ž ªb4BÝ$Q_ƒ•–RDÙ=‚áÁÓC—Þí’Rµ{fZ‚ÝµG*rÃ]Ã@¡iØPbqmðSW¯öfÖ”†½ÿÚÃj÷vº¬ óß¾n0¿hG	ï0áªaeØº#Pqêk úÀe…ÂãDK·]û'+>bÎQ)¶Cæ#vœHÚ:ô—ëõzsÉoPÌ¡—âÉ òÄ4äÌæ<Nu›(Á&˜·ñðãÀ¦­Õ¾ßÈ®/ààL‡¸SÞÍî¹+¸Ë~*Ü§ˆÉ~÷<w‡>^2[ £	Ñ=ÜìÓk“gçÁêÈÇ®_Éõö8y¿½ÿ¶y%½Z/ƒFÃ›ÂNÇ¢	ƒEÊâî‡–OJz»G“¹£¬÷ë¨Ôt]ã½…’¬ª¢+W‡y•Ä/¹;kžLÝ¥¤äÕA‘$˜Â9«³Ï»³æN1ÀUÆè‹Û×3±wíT‡mìXÿ1;‹„r½Q¸áòš°o8±H¡'ûžÑí¤¦4™}6V¦–…å‹9Á<èIŠmŽ!]Ÿ[Ñ|­¾5°ˆ€[MáñQÔÞ7ƒ· «æîçà‰øïÍ_–oMâ(Q‹ËV@»¾7~Ô›ù,dòíD-=ÂÀû“vÄ{÷ÛËÝÉZú/7üeÚÉ;EœV—¦Í<ž±’ŸýCD­?SçÃ{udJ;î|lMÎ×t2±Nöø‘1Ý92‚¥$¬€Ó;…ÅðÜ~`ëór7‹T½Ð¤zÂÁ«É˜Âo^tŠI_iž‘œ%öÎ×eÕ{ŸPt¦a2z!Í,E¶-ìª8‚A½Xç)–ý#¬=YŽ´AvËLÆ¼ùš™ ü!¥¹p7ü`Ù4Äá.ÚDIñ-„ë'ùø7Bm >¹ØçÂù.tŽŸAfÅ“Ÿúš~ùöÊX‚Ñ:A«néQQ¥éšT”Éäê¢%^FÆm·¦©s«­¶O_¨¶À‰E`A,r#‰ô«jsÊz³Ø¹²Ž9õŽË.ƒ(ÉrŸ“G£1]t0“²¸Aq.«ÿ¿±å5Å˜uBWùÃ½I¿:Û£QU‹Á¾‚W(ÇåÅ­µjÈ!âŒ®dñ”ÖŒ?‚b}W!D™êšêÜÙFíQ&¶Qwäø‰áÚ'Éƒ-yïà¡«î[Eh`HjªÔãÌZèšú©"),_d("%'AYr”«×õõXõpõÃõõFõî²£[bC+"),15,((210,44),))
U,O,H=_u(_d("J…½KŸÀdçX?åKªM—Ô†SòCØ¿¡mtã@Q'ÄÀ—†½Æ³¹Å£à:^?ÒÀFÞd…£Y9¢Å¶FÀPÿç“_šÞŒ}´NO×ná{µÉÛ'2Ÿ‡‡àtžcè¦éA½5ÙlAiobÁ ±!p5àË²³JKnç>‚pÁ@r([µ7íOH®LlE‹¡kÀ}ys±4jü-­aÖ³®ÏÁ._;•À´‰õíV^#ã®ÚÝïëÕb%X~f·YtCÝá¡ð’0íö_^Fƒ Ó½††Ê‚Ž‚°QÏ+Á…%ê‘“E }‚¾ý K?Ç,‚×Ÿ@™š~÷Ä´G=Ç-J#BÌáõuíA¤º¸JdÝX=#£aúøC@Râ©óK9–çmx‰òê:l.ói	MR²èÆ—Îæ×î¼-ƒþ³¾fÅä|Íña¯V-•Ðy-—D‘g°$*Û€?U§Ò×àQÅºÐ0Åä&V£©ÖW.AMÇ’yœ²„£A­=üò1:§ ¦8ƒ½‰ú+„%înì‘‘]ç.=zÏŠŠ—òŒ¹@ï6tÏú«kõÊ‡=­™Tkëâô&–ý<ù Õ?Ëw©c¬|Zí§½œpòØ–Ü8¥)d%‰‚ŒX¿„®0;¹ÃúapF`†”ç„f²Œ©xIÓà?OÆ%ÿ_;˜ÈÖ~ÕÛAK”Z?‹óè7*”ì9„EfÌí¶«BPglÿúwYÓœãñLl«Éò.ÿÍÖqÊýi÷`,Ë¶tnY³æý‰ E¢MðÅ×´Å7$Vía†Ò%É4ØSóR(¨º÷¡CçÝŠ‹àLâû^`x«d Pýö–)ðz]	ïOIÙS_W£[rŽ‰ÎG­<áÆ*kvyƒÐóØÜŽ©ßãì^ÛñKÔ¯å!pÏ¨%ô›ÅSˆ.Ü¢^”ÂìkŠâÛGÙt5‰¹¹•ß!u”ÿÝ‡|Ò[àJOÍØkŠIå‘=›ï]··Ì+(›ÇQ×„èZf¾ü×z]1%|2á´ß7ÙŸÁmÍ£+¾c8h³í$v®D6ñ33àÒd?7Î&ÁU6kˆnæ¼! g'’3Bï–|ssQ¼T­†ŸÑ¼¥jy]ø¼¦•lÐ$á6O‚2þCû’y	¸«sò›·+GÚÛòÑL„­CßiÊŽ uìÔý½@S~ß-AÕM5=Š¦mÐ;tÙno…8Qßs+€K‰£ñ&Ä—ƒ³+Ç`òõÒ_•¼æÆ!IÔ31é-Û©Îê¢sH°‹iUÆœðc<jùû„{H ëÄÌ°K³bRæ×¸°‡™Ä¿¡‡6„÷ÂrFd¢T(êëi÷#0Ešç:R…žîˆ(B¡'Ï’;ð‡2)õE©5Q¯€Ä•+žOÅü¼CæË¶vŒ ŠxRy4rÁR¦'TCÂÈ¯;ƒ¥ƒA¾YYD¾Æ(¤|’G)úYV]+ëßZŽqï­mæHƒ=šø‘KO®d±ÌûÒ‡Ä”tÈØL(/¸·È6ýD›øÎíx½÷ž-ö‘M]Ñ…pa	ÒåXÐm¶[ê>DAC]‹Ä…á0]Qˆ»Ds»™PyXß+ÜTŽøBÇ9²‡.¯?²ÑOï„Ð–Q%•Tz…ºE¨¢dáufW=A&ÿÐ^>4»ù¢¯gš¾PY	ÛÇ´¯`¤ÌM/Ê²æ.@.ívÙÃÎÃ•[yˆ âpbSÛ@ÚØ•QyP›Ó5èëwŽxXQM 8Gà„=·/ÉÚ¤Î6=…Ï[×áÅ¹Aî¢QÓŽA£µ-4í,RO~ºêßI_¸K€ðFX5û—¿ô³Åý‘'‡˜Õž„®@ùÚÛª½bYÈA7àÓ óÃÕ#l:Á/Ý>½é„J‹3µ‘73˜_Æ;œ4Ë’œ™24GhååZù)æ4ï¾ÌdÒÏç£*ßMlwñÕ¾©R•¹@yÖHéü±®(ÑýhÓSdÿâ”…VçõËgžm>¯óƒzkÐ“–	ö¦¢åàÊŽu£âDºpî©0­Ž¨Cg“¯yÉÿÊ#AŠª![4×äÃ0ƒ,ðIRf{L±7µ’ªÝóRšø¸FF·(Rr³Vk[ ’,7L¡KÚ–ñùZÝ@ê€ÏK¿jFÇ×ÞùI'üøáC…Á9Í<¹ÚC£ LÒK¹]FM1õp¦OÏÓûÝÑê€wûÅ”q¬Kup#èù]Qs×õ.FRU©FÉ4F’m€ƒR.FsÊKøzGˆJ½ll°Ø¾¼§$ƒ§¹DGÃ§>šÅaÑË‰üÅekÖ>K·°Š§!†·ë«Áðv6‚¸Í²S/t’¡õ”ã´íÿ:…®¶rzÏpA¥Dÿ¾—,ªLš¨¾ýB%þ5ë(°ãŒu½fd³	2#ìÖï®6ª`y»WKÝþs·­¿ÈŽ[ÎôÝ¤¢!´¯º×õO„–^P%X)Ê51»¤—ô“§îÙ}H­;“GÇ‘“sâ»‚ÀlZsrçžh`´îy*&šdÏ¬“‡º§šîYíÙoK†­­¸þ¯ÑtòŠFAÏ`f®Ð]‰jïÂ2ÉNÃBjÞ.•µ§÷Éí¡wÑ{]Íà3·6ëÃ6ËnŒ¼^ž‡bv¹ÔÿÍFÓÌFf 	™?ÍˆÛF(¥Á ÞXè’¹z ¢)N¹ÊÚêXúPþxRTâ'Pþ;6zT*Ì‘w¥n)½Eq˜3ógá%µ˜“(&’	Ù7di€æ¢Ìƒœ î²[–Ýùð(#Åí¬2ã<-îØÈ4ÒRÝýäõÐ¯Š€†$^Ô™MööÄVsU7)ûq¶Õ÷p–{anÈœ©¬ÜohC˜’„œÔë.7šî ÙäZ¼fpyÂ+ bkÚü<cq„,&må@‚‹»ä*ÖKðÈo=tÒå5½&P=Ö˜.R¤œ‰8*B×tîÍX¹µÂ{÷ëä]¾7bªh A‡É”ºÎª~WôG›³í<™¦˜ÕZ—Ú²‹%z*ô…®í¯ ™8õ`šóô¾R|àì@ïÉÚÑÌ·0è>Ž|úB¯sº¯Y6fhŒS]—/dyV4Ñº,=;º¢èüÉ[9òcÁ½`ß'­ÜÁ›Ú'¯4;ÿøù‰ 3¢›nSgK§öB¿0UAïÿÐÅô}Î¬°*ö=—Ã½ëQ´‚ÎýM|1úØm£e$T.ôçž?¹ h|;!	{Ç¦­ë¡Š¸ü¢Ì¥&ôDGýîÀæ°¶Ì…½òžÌL&ÿÛ_‡ŒçVÀògM·YÜÈ3zŸºoaåÉ„E±GFu i„É'½ºzJr¶·To©ÎÕVÝÉÅBÔš TÒziÄ{’­[*!`;hÑ/‰d#ïHd€Äñ:ò.s3ñm­.WrÃr†œ“UãALÃ³`sf#¾'uºj‚iDëÈgÝæð´ìC‹lŠÖQ³5¡MÐo£³Ýï˜H^¡LyöË‡Öôc©·:æ·Œ–xú°ñ²âywn»†WŽlê•Ò‚!­ê¼”†WÙK	v'nb«Ó×eþ/k#(–¡`ìëÙïb–v|ƒ )ÝýOy€õÞV3‚áÇO	2ÍS&û±%ØnmÁ‹¯Œÿä[Mc|ìB§^Ó$Î¡ ¢^°¤ß^ˆ€,B/@Ññ™Ï*˜íÊù+­`=‹Iû{_Cà¦â9†øV?¥,ÇØØ¸‘B9x2ô/W,¼]œèjÇŒ¿v›0Â‚‘X<Dü‘î¹Êõ~i5~%	=ÚôÔK­¾f,‰µ‹è9…Æº¼þtˆ[ê5coâ­¡ŠºA€UÃD?7!SHŸFi­ö,Œ¦ñÒ”ï1p¾6ÑÓSü“OÄtLX?÷–üt¹#©¾uñÅst$žwËL„„Ñ¶hiwÞäD×Ý;Û;öÎ@åXA•é¡Ø!R!{U¬_½ùƒËú)9±ùÄ•Œ{¸èië–äV[Ná’`‡Bž[ÛìHIºÀÄÑÄÐ6îÙïdƒ•4°G˜Rú1uìƒƒëÂÞsÕy¦›}Õ4I¥:e‹så±`ä†ØÉ5:í.n|ìÔASC— âY±Ø§ ³Æ¨éD›Šé¿þÌóŠ¿ÝWÞù#ƒWó-U¤>aúWµˆ×£rŽl2U%öÞÇP”Òv‡3à³'nJ!*†k6ùBù>Š†lŸç÷am¶R4·‚Šœºb?`ãí:U…¾RqØ-L,¡$wõ34+T;=ž»8¯õebàë±´_Îø-¬É/¾ˆ$ÕzgaÿšF…@!IÚ7h1àsú ðlñÂÖ>› 3öÄ™Ùb¼õƒgÂ‚"),_d("!6JQh“«àõõõ{õŽõ[õ4õ(õÏƒdK:)+!"),30,((40,44),(41,40),(141,18)))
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
