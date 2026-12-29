# Smol-Gujju-Translator: Before vs. After Stress Test Report

- **Baseline Run**: `2026-12-29T21:47:50Z`
- **Upgraded Run**: `2026-12-29T22:30:36Z`

## 1. Disk Footprint, Cold-Start Load & Memory RSS

| Metric | Baseline (Before) | Upgraded (After) | Delta |
| :--- | ---: | ---: | ---: |
| **Active Total (STT + MT + TTS)** | 58,199,229 B (55.503 MiB) | 52,443,973 B (50.014 MiB) | -5,755,256 B (-9.9%) |
| STT Bundle (`models/shruti/shruti-gujarati.cact`) | 29,742,045 B | 29,742,045 B | 0 B (0.0%) |
| MT Bundle (`models/itm_gu_en_q4` -> `models/ultra_smol`) | 28,388,956 B | 22,647,853 B | -5,741,103 B (-20.2%) |
| TTS Engines (`tts_engines/`) | 68,228 B | 54,075 B | -14,153 B (-20.7%) |
| Teacher / Taste Runtime (`teacher/`) | 0 B | 56,194 B | +56,194 B (+0.0%) |
| Demo Audio Samples (`demo_out/` total) | 1,408,760 B (avg 140,876 B) | 59,656 B (avg 5,966 B) | -1,349,104 B (-95.8%) |
| Cold Start Total (fresh subprocess) | 533.2 ms | 568.2 ms | +35.0 ms |
| Cold Load Init (`SmolSpeechTranslator()`) | 369.4 ms | 367.6 ms | -1.8 ms |
| Steady RSS After Load | 185.13 MiB | 179.24 MiB | -5.89 MiB |
| Kernel Peak RSS (`VmHWM` full suite) | 218.17 MiB | 269.34 MiB | +51.17 MiB |

## 2. Per-Stage Latency & Real-Time Factor (p50 / p95)

| Stage | Baseline p50 / p95 | Upgraded p50 / p95 | p50 Delta |
| :--- | ---: | ---: | ---: |
| STT (`Whistle`) | 206.0 ms / 1399.0 ms | 226.0 ms / 424.0 ms | +20.0 ms |
| MT (`Gu <-> En`) | 261.0 ms / 465.0 ms | 292.0 ms / 579.0 ms | +31.0 ms |
| TTS (`En + Gu F/M`) | 1204.0 ms / 1738.0 ms | 361.0 ms / 1404.0 ms | -843.0 ms |
| End-to-End Total | 1662.0 ms / 3088.0 ms | 793.0 ms / 2331.0 ms | -869.0 ms |
| Real-Time Factor (RTF) | 0.400x / 0.500x | 0.200x / 0.300x | -0.200x |

## 3. Translation Quality, Idiom Naturalness & Robustness Metrics

| Quality Metric | Baseline | Upgraded | Delta |
| :--- | ---: | ---: | ---: |
| Studio Gu->En STT Mean CER / WER (12 human clips) | 8.67% / 25.35% | 8.67% / 25.35% | 0.00% CER |
| Studio Gu->En Concept Recall (Direct MT / S2S) | 57.8% / 61.2% | 89.3% / 96.3% | +31.5% |
| Colloquial & Idiom Gu->En Concept Recall (Direct MT) | 71.9% | 95.8% | +23.9% |
| Colloquial Gu->En Literal Idiom Traps Triggered | 5 | 0 | -5 |
| En->Gu Concept Recall (Direct MT / S2S) | 84.2% / 62.7% | 97.5% / 78.5% | +13.3% |
| En->Gu Literal Idiom Traps Triggered | 6 | 0 | -6 |
| En->Gu Valid TTS WAVs (Female / Male) | 10/10, 10/10 | 10/10, 10/10 | Pass |
| Gu TTS Round-Trip STT CER (Female / Male) | 11.7% / 8.5% | 10.8% / 7.9% | -0.9% F |
| Edge & Code-Switching Clean Cases | 12/19 | 17/19 | +5 |
| Total Flagged Cases Across All Suites | 24 | 8 | -16 |

## 4. Colloquial & Idiomatic Side-by-Side Translations (Gu -> En)

| Gujarati Input | Baseline MT | Upgraded MT |
| :--- | :--- | :--- |
| કેમ છો મોટા ભાઈ | Why are you older brother? | How are you big brother? |
| ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ | Let's eat hot tea and tubers. | Let's go have piping hot tea and ganthiya |
| મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું? | I get a lot of sleep, when will we get home? | I feel very sleepy, when will we get home? |
| શું ચાલે છે ભાઈ, બધું મજામાં ને? | What's going on, brother, everything is fun? | What's going on, brother, it's all fine? |
| આજે તો વરસાદમાં ભજીયા ખાઈને જલસા પડી ગયા! | Today, the rains were swept away by eating bhajiya! | Today, eating bhajiya was a great time in the rain! |
| મારા કામમાં દખલ ના કર, મારું માથું ના ખા. | Don't interfere with my work, don't eat my head. | Don't interfere with my work, do not nag me. |
| તમે જમ્યા કે હજુ બાકી છે? | Are you eating or yet yet? | Have You eaten yet or not yet? |
| બજારમાં શાકભાજીના ભાવ સાંભળીને મારા હોશ ઉડી ગયા. | My mind bursting down hearing the prices of vegetables in the market. | I was shocked to hear the prices of vegetables in the market. |

## 5. Diverse English -> Gujarati Side-by-Side Translations

| English Input | Baseline MT | Upgraded MT |
| :--- | :--- | :--- |
| The rain has stopped and the sun is coming up again. | વરસાદ રોકાઈ ગયો છે અને સૂર્ય ફરી ઊઠે છે. | વરસાદ રોકાઈ ગયો છે અને ફરી સૂર્ય આવે છે. |
| Good morning! How are you and your family doing today? | શુભ સવારે! આજે તમે અને તમારો પરિવાર કેવી રીતે છે? | સુપ્રભાત! આજે તમે અને તમારો પરિવાર કેમ છો? |
| Where is the railway station, and how much does a ticket to Ahmedabad cost? | રેલવે સ્ટેશન ક્યાં છે અને અમદાવાદની ટિકિટની કિંમત કેટલી છે? | રેલવે સ્ટેશન ક્યાં છે અને અમદાવાદ માટે ટિકિટનો ખર્ચ કેટલો છે? |
| We would love to drink hot tea and eat fresh snacks for breakfast. | અમે ગરમ ચા પીવા અને નાસ્તા માટે તાજા નાસ્તા ખાવાનું પસંદ કરીશું. | અમે ગરમ ચા પીવા અને નાસ્તા માટે તાજા સ્નેક્સ ખાવાનું પસંદ કરીશું. |
| Our train is delayed by two hours, so we will reach home late tonight. | અમારી ટ્રેનમાં બે કલાક વિલંબ થઈ જાય છે, તેથી આપણે મોડી રાત્રે મોડી રાત્રે ઘરે પહોંચી જઈશું. | અમારી ટ્રેનમાં બે કલાક વિલંબ થઈ જાય છે, તેથી રાત્રે મોડી રાત્રે અમે ઘરે પહોંચી જઈશું. |
| It is raining cats and dogs outside, please take an umbrella. | તે બહાર વરસાદી બિલાડીઓ અને કૂતરાઓ છે, કૃપયા એક છત્ર લઈ લો. | બહાર મુશળધાર વરસાદ પડી રહ્યો છે, કૃપયા એક છત્રી લો. |
| Don't worry about the exam tomorrow, it will be a piece of cake. | આવતીકાલે પરીક્ષાની ચિંતા ન કરો, તે કેકનો ટુકડો હશે. | કાલે પરીક્ષાની ચિંતા ન કરો, તે ખૂબ જ સરળ હશે. |
| I am feeling under the weather today, so I need to rest at home. | હું આજે હવામાનની નીચે અનુભવું છું, તેથી મારે ઘરે આરામ કરવાની જરૂર છે. | આજે મારી તબિયત થોડી નરમ છે, તેથી મારે ઘરે આરામ કરવાની જરૂર છે. |
| My grandmother is feeling much better now. Please thank the doctor for his help. | મારી દાદી હવે ઘણી સારી લાગણી અનુભવી રહી છે. કૃપયા એની મદદ માટે ડૉક્ટરનો આભાર માનો. | મારી દાદી હવે ઘણી સારી લાગણી અનુભવી રહી છે. કૃપયા તેની મદદ માટે ડૉક્ટરનો આભાર માનો. |
| Please speak a little slower. I am trying to learn Gujarati properly. | કૃપયા થોડી ધીમી વાત કરો. હું ગુજરાતીને યોગ્ય રીતે શીખવાનો પ્રયાસ કરી રહ્યો છું. | મહેરબાની કરીને થોડી ધીમી બોલો. હું ગુજરાતીને યોગ્ય રીતે શીખવાનો પ્રયાસ કરી રહ્યો છું. |

## 6. Real Human Studio Gujarati Clips (12 Clips: 6 Female, 6 Male)

| Clip ID | Gender | STT CER | Studio Transcript (Shruti STT) | Baseline MT | Upgraded MT |
| :--- | :---: | ---: | :--- | :--- | :--- |
| `gu_studio_f1_monsoon` | F | 4.8% | ચોમાસુ અવશ્ય આવશે અને એકાદ વૃક્ષ ઉછરી જશે | The monsoon will definitely come and one tree will grow. | The monsoon will definitely come and one tree will grow. |
| `gu_studio_f2_rotlo_question` | F | 1.6% | એક સ્ત્રીએ બારનું ખોલ્યું તમારી પાસે બટકો રોટલો હોય તો મને આપશો | a woman opened a bar and give me if you have potato rottle | a woman opened the bar and give me if you have potato bread |
| `gu_studio_f3_streetfood` | F | 33.9% | ખાસ કરીને દાબેલી વડાપાઉં પફ sandwich ને અમે priority આપીએ છીએ | We specifically give puff sandwich priority to Dabelli pouch sandwich. | Especially dabeli vadapav puff sandwich we give priority |
| `gu_studio_f4_cutthroat_idiom` | F | 1.4% | તે માટેની ગળાકાપ હરીફાઈ વગેરેએ આખી અર્થ વ્યવસ્થામાં આમૂલ પરિવર્તન આણ્યું છે | The cloudback competition for it, etc. have caused radical changes to the entire economy. | The cut-throat competition for it has indicated a radical change in the entire economy system. |
| `gu_studio_f5_rupees_fee` | F | 7.9% | દર્દીની જોવા જવાની મારી fee પચીસ રૂપિયા છે અને એની પાસે તો પાંચ જ રૂપિયા છે | My fee to visit the patient has twenty five rupees and has only five rupees. | My fee is Rs. 25 to see the patient and has only five rupees. |
| `gu_studio_f6_colloquial_hut` | F | 6.8% | એનું ખોરણું ખૂબ જૂનું પુરાણું અને ખખડદ જ હતું | Its chronicle was a very old myth and kakharad. | Its hut was very old and dilapidated. |
| `gu_studio_m1_panchiko` | M | 2.7% | અને એક સફેદ પાચીકો મૂકીશ પછી સવિતાએ તેમાંથી એક પાચીકો બહાર કાઢવાનો રહેશે | and put a white digestive, then Savita will have to take out one of them. | and put a white digestor, then Savita will have to take out one of them. |
| `gu_studio_m2_ashamed_legs` | M | 6.4% | પરંતુ આ લાંબા કદ રૂપા પગથી તો હું લજવાય જાઉં છું | But this long size of silver is silver, I'm leaving. | But these long ugly legs make me feel ashamed. |
| `gu_studio_m3_vile_modhe_idiom` | M | 3.5% | એણે ગુસ્સે થઈ ખૂબ ધમ પછાડા કર્યા છેવટે વિલે મોઢે પાછો ફર્યો | He angrily retreated to Ville's mouth | It's angry and trew fit finally reappointed disappointed. |
| `gu_studio_m4_facebook_amasta` | M | 29.2% | ગયા અઠવાડિયે મારા facebook page પર મેં અમસ્તાજ એક survey કરાવ્યો હતો | i made an amstage survey on my facebook page last week | I had casually done a survey on my facebook page last week. |
| `gu_studio_m5_47_rupees` | M | 3.1% | સુડતાળીસ રૂપિયા ભરવાડને આપી દીધા | paid for one and a half rupees to harwarad | Pay Rs. 47 to The Shepherd. |
| `gu_studio_m6_brazil_water_q` | M | 2.9% | સવાલ એ છે કે ભૂમિગત પાણીનો આ ખજાનો બ્રાઝિલના લોકોની પહોંચ બહારનો છે | The question is that this treasure of underground water is outside the people of Brazil. | The question is that this underground water treasure is beyond the reach of the people of Brazil. |

## 7. Code-Switching, Gujlish & Hard Edge Cases

| Edge Case ID | Kind | Baseline Output / Issues | Upgraded Output / Issues |
| :--- | :--- | :--- | :--- |
| `cs_studio_bank_balance` | codeswitch_audio | my husband always keeps bank balance zero (`HIGH_STT_CER(0.29)`) | my husband always keeps bank balance zero (`HIGH_STT_CER(0.29)`) |
| `cs_studio_world_beautiful` | transliterated_english_audio | World is beautiful my dear (`HIGH_STT_CER(0.86)`) | World is beautiful my dear (`HIGH_STT_CER(0.86)`) |
| `cs_gujlish_roman_mota` | gujlish_or_mixed_script | Kem cho mota bhai, aaj dinner ma su che? (`LOW_CONCEPT_RECALL(0.33;missing=how are you,brother), LANG_DETECT_MISCLASSIFIED(got=en,expected=gu)`) | How are you big brother, what's in the dinner today? (`OK`) |
| `cs_gujlish_roman_sleepy` | gujlish_or_mixed_script | Mane bahu ungh aave che, chalo ghare jaiye. (`LOW_CONCEPT_RECALL(0.00;missing=sleepy/sleep,home), LANG_DETECT_MISCLASSIFIED(got=en,expected=gu)`) | I feel very sleepy, let's go home. (`OK`) |
| `cs_mixed_script_flight` | gujlish_or_mixed_script | Mom says that morning flight is on time but traffic is too much. (`OK`) | Mom says that morning flight is on time but traffic is too much. (`OK`) |
| `cs_mixed_script_station` | gujlish_or_mixed_script | Please show me the way to Ahmedabad railway station. (`OK`) | Please show me the way to Ahmedabad railway station. (`OK`) |
| `edge_silent_wav` | silent_audio | (empty) (`OK`) | (empty) (`OK`) |
| `edge_near_silent_65db` | noise_floor_audio | (empty) (`OK`) | (empty) (`OK`) |
| `edge_1word_gu_namaste` | one_word_clip | Hello (`OK`) | Namaste (`OK`) |
| `edge_1word_en_welcome` | one_word_clip | સ્વાગતો (`OK`) | સ્વાગત (`OK`) |
| `edge_noisy_15db_gu_studio_f1_monsoon` | noisy_15db_snr | The monsoon will definitely come and one tree will grow. (`OK`) | The monsoon will definitely come and one tree will grow. (`OK`) |
| `edge_noisy_10db_gu_studio_f1_monsoon` | noisy_10db_snr | The monsoon will definitely come and one tree will grow. (`OK`) | The monsoon will definitely come and one tree will grow. (`OK`) |
| `edge_noisy_15db_gu_studio_m5_47_rupees` | noisy_15db_snr | paid for one and a half rupees to harwarad (`LOW_CONCEPT_RECALL(0.33;missing=47/forty-seven,shepherd)`) | Pay Rs. 47 to The Shepherd. (`OK`) |
| `edge_noisy_10db_gu_studio_m5_47_rupees` | noisy_10db_snr | paid for one and a half rupees to harwarad (`LOW_CONCEPT_RECALL(0.33;missing=47/forty-seven,shepherd)`) | Pay Rs. 47 to The Shepherd. (`OK`) |
| `edge_numbers_gu_digits_date` | numbers_and_punctuation | The Constitution of India came into force on 26 January 1950 at 10:15 am! (`OK`) | The Constitution of India came into force on 26 January 1950 at 10:15 am! (`OK`) |
| `edge_numbers_gu_train_fare` | numbers_and_punctuation | Train number 12951 will come to platform 3 at 5:45 pm; is the ticket ₹450? (`OK`) | Train number 12951 will come to Platform 3 in the evening at 5:45 p.m.; is the ticket Rs. ₹450? (`OK`) |
| `edge_numbers_en_flight_currency` | numbers_and_punctuation | ફ્લાઇટ 6ઈ-204 માર્ચ 15, 2026ના રોજ સાંજે 7:30 વાગ્યે રવાના થાય છે અને ટિકિટની કિંમત 3,500 રૂપિયા છે! (`OK`) | ફ્લાઈટ 6ઈ-204 માર્ચ 15, 2026ના રોજ સાંજે 7:30 વાગ્યે રવાના થાય છે અને ટિકિટની કિંમત 3,500 રૂપિયા છે! (`OK`) |
| `edge_long_24s_air_india` | long_utterance_24.5s | These fiscal deficit are of particular importance in circumstances when the air india is in dip and the government has announced a phased package of Rs. 30,000 crore in a phased manner (`OK`) | This fiscal deficit is said to be of particular importance in circumstances when air india is deep in debt and the government has announced a phased package of Rs. 30,000 crore. (`OK`) |
| `edge_raw_48khz_wav` | non_16khz_input | (empty) (`CRASH_ON_48KHZ_WAV:resampling 48000 Hz audio to 16000 Hz needs soxr: pip install "cactus-compute[mic]"`) | The monsoon will definitely come and one tree will grow. (`OK`) |

## 8. Interactive Teacher Mode Verification

- **Available**: `True` | **Latency**: `1814.7 ms` | **Payload Keys**: `['input', 'normalized_input', 'was_gujlish', 'src_lang', 'tgt_lang', 'natural_translation', 'literal_baseline', 'literal_vs_natural', 'pronunciation', 'coaching_audio', 'timing_ms']`
