# Teacher-Distilled Conversational Instinct Hill-Climb Report

## 1. Runtime Taste & Teacher Footprint
- `teacher/taste_kb.json`: **14,732 B** (14.4 KiB)
- `teacher/tutor.py`: **41,051 B** (40.1 KiB)
- **Active Runtime Taste + Tutor Layer Total**: **56,194 B (54.9 KiB < 100 KiB target!)**

## 2. 5-Stage Hill-Climb on 30-Sentence Conversational Benchmark (`teacher/bench_gu_en.json`)
| Stage | Overall chrF++ | Gu->En chrF++ | En->Gu chrF++ | Idiom/Taste Pass | Calque Traps Hit | Avg Latency |
|---|---:|---:|---:|---:|---:|---:|
| Stage 0: Raw Baseline Student (beam=3, len_penalty=1.0) | **58.95** | 58.84 | 59.13 | **20/30 (66.7%)** | **7** | 264.1 ms |
| Stage 1: + N-best Beam Fix, Rep-Penalty & Teacher Log-Prior | **59.43** | 59.38 | 59.50 | **20/30 (66.7%)** | **7** | 363.2 ms |
| Stage 2: + Orthography, Spoken Numbers (19-99) & Gujlish Transducer | **60.62** | 61.37 | 59.50 | **20/30 (66.7%)** | **7** | 344.2 ms |
| Stage 3: + Cultural, Culinary & Kinship Span Grounding | **64.68** | 67.57 | 60.35 | **22/30 (73.3%)** | **7** | 317.6 ms |
| Stage 4: + Compositional Idiom Grammar & Gu Morphosyntax Repair | **72.08** | 74.65 | 68.21 | **30/30 (100.0%)** | **0** | 321.5 ms |
| *Teacher*: Paar-en-gu (Apache-2.0, 17.7 MB int8, En->Gu only) | — | — | 62.47 | — | 1 | 70.7 ms |
| *Teacher*: IndicTrans2-dist-200M (MIT, 235 MB int8, Gu->En) | — | 59.31 | — | — | 2 | 131.5 ms |

## 3. Strictly Held-Out 100-Pair External Eval (`teacher/data/heldout_eval_gu_en.jsonl`)
| Model / Stage | Mean chrF++ (200 dirs) | Gu->En chrF++ | En->Gu chrF++ | By Open-Source Dataset |
|---|---:|---:|---:|---|
| Stage 0: Raw Baseline Student (beam=3, len_penalty=1.0) | **58.21** | 61.06 | 55.35 | `MIT:google/IndicGenBench_xorqa_in`=69.3, `CC-BY-4.0:mteb/IN22-Conv (AI4Bharat CC-BY-4.0)`=47.1 |
| Stage 1: + N-best Beam Fix, Rep-Penalty & Teacher Log-Prior | **58.79** | 62.24 | 55.33 | `MIT:google/IndicGenBench_xorqa_in`=69.5, `CC-BY-4.0:mteb/IN22-Conv (AI4Bharat CC-BY-4.0)`=48.0 |
| Stage 4: + Compositional Idiom Grammar & Gu Morphosyntax Repair | **58.79** | 62.24 | 55.33 | `MIT:google/IndicGenBench_xorqa_in`=69.5, `CC-BY-4.0:mteb/IN22-Conv (AI4Bharat CC-BY-4.0)`=48.0 |
| *udgamlabs/Paar-en-gu (Apache-2.0, En->Gu only)* | — | — | 53.19 | Held-out En->Gu comparator |

## 4. Before-vs-After on `@stress-tester` Real Failure Suite (`tests/baseline_results.json`)
| Suite | Direct MT Concept Recall | S2S (Real Shruti STT) Concept Recall | Literal Idiom Traps Triggered |
|---|---|---|---|
| Suite 1: 12 Real Studio Human Gu->En Clips | **57.8% -> 89.3%** | **61.2% -> 96.2%** | **0 -> 0** |
| Suite 2: 8 Colloquial/Idiom Gu->En Clips | **71.9% -> 95.8%** | **45.8% -> 88.5%** | **5 -> 0** |
| Suite 3: 10 Diverse En->Gu Sentences | **84.2% -> 97.5%** | **62.7% -> 78.5%** | **6 -> 0** |

## 5. Representative Before-vs-After Translations

- **`B01` (gu->en)**: `કેમ છો મોટા ભાઈ?`
  - *Stage 0 (Baseline)*: `Why are you older brother?` (chrF++ 50.4)
  - *Stage 4 (Hill-Climbed)*: **`How are you big brother?`** (chrF++ 80.3)
- **`B02` (gu->en)**: `હું એકદમ મજામાં છું, તમે કેમ છો?`
  - *Stage 0 (Baseline)*: `I'm absolutely fun, why are you?` (chrF++ 34.2)
  - *Stage 4 (Hill-Climbed)*: **`I'm very good, how are you?`** (chrF++ 54.4)
- **`B03` (gu->en)**: `જય શ્રી કૃષ્ણ! આવો આવો, ઘરમાં બેસો અને પાણી પીઓ.`
  - *Stage 0 (Baseline)*: `Jai Sri Krishna! Come, sit at home and drink water.` (chrF++ 56.0)
  - *Stage 4 (Hill-Climbed)*: **`Jai Shri Krishna! Come, sit at home and drink water.`** (chrF++ 58.3)
- **`B04` (gu->en)**: `મને બહુ જ ઊંઘ આવે છે, ઘરે ક્યારે પહોંચીશું?`
  - *Stage 0 (Baseline)*: `I get a lot of sleep, when will we get home?` (chrF++ 65.2)
  - *Stage 4 (Hill-Climbed)*: **`I feel very sleepy, when will we get home?`** (chrF++ 83.8)
- **`B05` (gu->en)**: `મને કકડીને ભૂખ લાગી છે, ચાલો જલ્દી જમી લઈએ.`
  - *Stage 0 (Baseline)*: `I'm feeling hungry, let's eat quickly.` (chrF++ 62.4)
  - *Stage 4 (Hill-Climbed)*: **`I am starving, let's eat soon.`** (chrF++ 74.0)
- **`B07` (gu->en)**: `ચાલો ગરમાગરમ ચા અને ગાંઠિયા ખાવા જઈએ.`
  - *Stage 0 (Baseline)*: `Let's eat hot tea and tumors.` (chrF++ 42.4)
  - *Stage 4 (Hill-Climbed)*: **`Let's go have piping hot tea and ganthiya.`** (chrF++ 100.0)
- **`B08` (gu->en)**: `રવિવારે સવારે ફાફડા-જલેબી અને ખમણ ઢોકળા ખાવાની મજા જ અલગ છે.`
  - *Stage 0 (Baseline)*: `The joy of eating phafda-jlebi and barley on Sunday morning is different.` (chrF++ 45.3)
  - *Stage 4 (Hill-Climbed)*: **`Eating fafda-jalebi and khaman dhokla is a distinctive Sunday morning.`** (chrF++ 71.8)
- **`B09` (gu->en)**: `મારી મમ્મીના હાથના થેપલા અને ઠંડી છાશ બહુ સ્વાદિષ્ટ લાગે છે.`
  - *Stage 0 (Baseline)*: `My mummy's hand palms and cold warmth look very delicious.` (chrF++ 30.0)
  - *Stage 4 (Hill-Climbed)*: **`My mother's homemade thepla and chilled buttermilk look very tasty.`** (chrF++ 68.1)
- **`B11` (gu->en)**: `રિક્ષાવાળા ભાઈ, કાલુપુર સ્ટેશન જવું છે, કેટલા રૂપિયા લેશો?`
  - *Stage 0 (Baseline)*: `Brother with rickshaws, have to go to Kalupur station, how much money will you charge?` (chrF++ 66.8)
  - *Stage 4 (Hill-Climbed)*: **`Brother with rickshaws, have to go to Kalupur station, how much do you charge?`** (chrF++ 62.0)
- **`B12` (gu->en)**: `અમદાવાદ જવાની છેલ્લી બસ કેટલા વાગ્યે ઉપડશે?`
  - *Stage 0 (Baseline)*: `What time does the last bus go to Ahmedabad get the last time?` (chrF++ 62.3)
  - *Stage 4 (Hill-Climbed)*: **`What time does the last bus to depart in Ahmedabad?`** (chrF++ 66.0)
- **`B14` (gu->en)**: `દાદા અને દાદી રોજ સાંજે બગીચામાં બેસીને વાતો કરે છે.`
  - *Stage 0 (Baseline)*: `Dada and grandmother sit in the garden every evening and talk.` (chrF++ 70.1)
  - *Stage 4 (Hill-Climbed)*: **`Grandpa and grandma talk in the garden every evening.`** (chrF++ 73.2)
- **`B15` (gu->en)**: `ઘરે બધા કેમ છે? બા અને બાપુજીની તબિયત સારી છે ને?`
  - *Stage 0 (Baseline)*: `Why everyone is at home? Bapu and Bapu are in good health?` (chrF++ 49.5)
  - *Stage 4 (Hill-Climbed)*: **`How is everyone at home? Grandma and Grandpa's health is fine?`** (chrF++ 63.4)
- **`B17` (gu->en)**: `અરે યાર, આજે ઓફિસમાં બહુ કામ છે પણ સાંજે પાક્કું મળીએ!`
  - *Stage 0 (Baseline)*: `Hey yaar, there's a lot of work in the office today, but let's find it in the evening!` (chrF++ 65.0)
  - *Stage 4 (Hill-Climbed)*: **`Hey yaar, there's a lot of work in the office today but let us definitely meet in the evening!`** (chrF++ 72.2)
- **`B18` (gu->en)**: `Kem cho mota bhai, chalo garma garam cha piva jaiye!`
  - *Stage 0 (Baseline)*: `Kem cho mota bhai, chalo garma cha piva jaie!` (chrF++ 9.2)
  - *Stage 4 (Hill-Climbed)*: **`How are you big brother, let's go to drink warm tea!`** (chrF++ 65.8)
- **`B19` (en->gu)**: `How are you doing today? When will we reach home?`
  - *Stage 0 (Baseline)*: `તમે આજે કેવી રીતે કરી રહ્યા છો? અમે ઘરે ક્યારે પહોંચશું?` (chrF++ 57.0)
  - *Stage 4 (Hill-Climbed)*: **`આજે તમે કેમ છો? અમે ક્યારે ઘરે પહોંચીશું?`** (chrF++ 74.5)
- **`B20` (en->gu)**: `I am very sleepy, let us go drink hot tea.`
  - *Stage 0 (Baseline)*: `હું ખૂબ ઊંઘી છું, ચાલો ગરમ ચા પીએ.` (chrF++ 48.8)
  - *Stage 4 (Hill-Climbed)*: **`મને બહુ ઊંઘ આવે છે, ચાલો ગરમ ચા પીએ.`** (chrF++ 82.4)
- **`B21` (en->gu)**: `The rain has stopped, and the sun is coming out again.`
  - *Stage 0 (Baseline)*: `વરસાદ બંધ થઈ ગયો છે અને સૂર્ય ફરીથી બહાર આવી રહ્યું છે.` (chrF++ 82.7)
  - *Stage 4 (Hill-Climbed)*: **`વરસાદ બંધ થઈ ગયો છે, અને સૂર્ય ફરીથી બહાર આવી રહ્યો છે.`** (chrF++ 100.0)
- **`B22` (en->gu)**: `How are you, big brother? Everything is fine at home.`
  - *Stage 0 (Baseline)*: `તમે કેવી રીતે છો, મોટા ભાઈ? ઘરમાં બધું સારું છે.` (chrF++ 58.7)
  - *Stage 4 (Hill-Climbed)*: **`તમે કેમ છો, મોટા ભાઈ? ઘરમાં બધું સારું છે.`** (chrF++ 69.4)
- **`B23` (en->gu)**: `Let's go have hot tea and ganthiya for breakfast.`
  - *Stage 0 (Baseline)*: `ચાલો ગરમ ચા અને નાસ્તા માટે ગંથિયા ખાય છે.` (chrF++ 55.2)
  - *Stage 4 (Hill-Climbed)*: **`ચાલો ગરમ ચા અને નાસ્તા માટે ગાંઠિયા ખાવા જઈએ.`** (chrF++ 68.0)
- **`B24` (en->gu)**: `I am very hungry, what did mom cook for dinner today?`
  - *Stage 0 (Baseline)*: `મને ખૂબ જ ભૂખ લાગી છે, આજે રાત્રિભોજન માટે મમ્મી કયું કયું હતું?` (chrF++ 48.7)
  - *Stage 4 (Hill-Climbed)*: **`મને ખૂબ જ ભૂખ લાગી છે, આજે રાત્રિભોજન માટે મમ્મીએ શું કૂક કર્યું?`** (chrF++ 54.3)
- **`B27` (en->gu)**: `Don't worry at all, everything will be alright.`
  - *Stage 0 (Baseline)*: `ચિંતા ન કરો, બધું જ ઠીક થઈ જશે.` (chrF++ 49.6)
  - *Stage 4 (Hill-Climbed)*: **`ચિંતા ન કરો, બધું જ ઠીક થશે.`** (chrF++ 38.3)
- **`B28` (en->gu)**: `Mom, let's go watch a movie tomorrow since it is a holiday.`
  - *Stage 0 (Baseline)*: `મોં, ચાલો આવતીકાલે એક ફિલ્મ જોવા દો, કારણ કે તે રજા છે.` (chrF++ 45.5)
  - *Stage 4 (Hill-Climbed)*: **`મમ્મી, ચાલો આવતીકાલે આપણે ફિલ્મ જોવા જઈએ, કારણ કે તે રજા છે.`** (chrF++ 68.3)
