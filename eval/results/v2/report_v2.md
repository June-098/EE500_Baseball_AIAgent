# V2 benchmark: agent vs. gpt-5.4-mini baseline (210 questions)

Questions: all Q&A pairs in `golden_questions_english_qa_V2.md`, one run each, asked one at a time with no chat history. Grader: gpt-5.4, holistic 1-5 score against the V2 golden answer; **pass = score >= 4**. Grader calls are not counted in tokens or latency.

- **Agent**: `BaseballAgent` (gpt-5.4-mini, ReAct loop with RAG + stats tools + answer validator).
- **Baseline**: gpt-5.4-mini, one call, no tools or retrieval, system prompt "You are an expert baseball hitting coach. Answer the hitter's question clearly and accurately."

## Headline

| Metric | Agent | Baseline | Difference |
|---|---:|---:|---:|
| **Accuracy** (score >= 4) | **53.3%** | **37.1%** | +16.2 pp |
| Mean score (1-5) | 3.34 | 3.07 | +0.27 |
| **Avg turns** (model calls in the loop) | **2.27** | **1.00** | +1.27 |
| Avg tool calls | 1.30 | 0.00 | |
| **Avg latency** | **6.17 s** | **2.75 s** | 2.2x |
| p50 latency | 5.56 s | 2.64 s | |
| p95 latency | 10.00 s | 4.28 s | |
| Avg tokens (prompt + completion) | 13,447 | 399 | 34x |
| Errors | 0 | 0 | |

## Score distribution

| Score | Agent | Baseline |
|---:|---:|---:|
| 5 | 8 | 0 |
| 4 | 104 | 78 |
| 3 | 61 | 83 |
| 2 | 26 | 35 |
| 1 | 11 | 14 |

## Head to head

- Per question, the agent scored higher on **78**, tied on **84**, lower on **48**.
- Both pass: 45. Agent only: 67. Baseline only: 33. Neither: 65.
- Baseline-only passes: Q16, Q32, Q36, Q39, Q42, Q44, Q46, Q47, Q50, Q51, Q52, Q55, Q57, Q59, Q61, Q64, Q109, Q123, Q131, Q134, Q137, Q138, Q144, Q156, Q158, Q159, Q163, Q164, Q174, Q175, Q182, Q197, Q199.

## Agent answer types

| answer_type | Count | Pass rate |
|---|---:|---:|
| answer | 206 | 53% |
| insufficient_evidence | 3 | 67% |
| refusal | 1 | 100% |

## Per question

| Q | Question | Agent | Baseline | Agent turns | Agent s | Baseline s |
|---:|---|---:|---:|---:|---:|---:|
| 1 | How do I hit the outside pitch? | 4 | 2 | 2 | 6.6 | 3.7 |
| 2 | How do I hit a curveball? | 3 | 3 | 2 | 6.9 | 4.0 |
| 3 | What is launch angle and what should mine be? | 4 | 3 | 2 | 4.9 | 2.2 |
| 4 | What is attack angle and how is it different from launch angle? | 4 | 3 | 2 | 4.3 | 2.5 |
| 5 | How should I load my hips before the swing? | 4 | 3 | 2 | 5.7 | 2.9 |
| 6 | How do I separate my hands during the swing? | 4 | 2 | 4 | 12.9 | 3.4 |
| 7 | How do I hit a high pitch? | 4 | 3 | 2 | 5.1 | 2.6 |
| 8 | What is the Ferris Wheel drill? | 2 | 2 | 2 | 4.1 | 2.7 |
| 9 | Why is top hand so important in batting? | 4 | 4 | 2 | 5.6 | 2.2 |
| 10 | Where should my contact point be? | 4 | 1 | 2 | 5.3 | 2.1 |
| 11 | How do I stay connected with my lead arm? | 4 | 4 | 3 | 7.0 | 3.4 |
| 12 | How do I get on plane with the ball? | 4 | 2 | 2 | 5.3 | 3.4 |
| 13 | What is the good directivity of bat path? | 3 | 3 | 2 | 4.8 | 2.2 |
| 14 | Why do I keep popping the ball up? | 3 | 3 | 2 | 5.3 | 2.8 |
| 15 | I keep rolling over and hitting weak ground balls to the pull side.... | 3 | 3 | 2 | 6.3 | 3.2 |
| 16 | What is the batting kinetic chain sequence? | 3 | 4 | 2 | 5.3 | 2.3 |
| 17 | Should I swing down on the ball? | 4 | 4 | 2 | 5.0 | 2.3 |
| 18 | How do I get to the ball strong enough with my bat or hands? | 4 | 4 | 2 | 6.9 | 2.9 |
| 19 | What should the hip load do? | 5 | 4 | 2 | 5.6 | 2.3 |
| 20 | How do I get into atheletic position and prepare to hit the ball? | 4 | 3 | 2 | 6.5 | 2.5 |
| 21 | How do I hit inside pitches? | 4 | 3 | 2 | 6.4 | 2.6 |
| 22 | How do I effectively load my hips before the swing? | 4 | 4 | 3 | 9.6 | 3.2 |
| 23 | Pitchers keep pounding my weak spot low and away. Should I give up ... | 3 | 2 | 2 | 5.5 | 2.6 |
| 24 | After two breaking balls miss badly and I am 0-2, should I sit fast... | 2 | 2 | 2 | 5.8 | 1.8 |
| 25 | Should I choke up a couple of fingers if I want more contact instea... | 4 | 4 | 2 | 5.0 | 2.5 |
| 26 | Will laying the barrel flatter at trigger help me catch changeups I... | 4 | 3 | 2 | 6.1 | 2.7 |
| 27 | Does tucking my back knee in help contact but make me late on real ... | 4 | 3 | 2 | 5.6 | 2.1 |
| 28 | If I open my stance for more power, how do I keep my front shoulder... | 3 | 3 | 2 | 5.5 | 3.9 |
| 29 | How do I spray the ball like a sprinkler instead of yanking everyth... | 2 | 3 | 2 | 8.7 | 4.5 |
| 30 | If I practice hitting inside pitches the opposite side of pull side... | 4 | 3 | 2 | 5.8 | 3.4 |
| 31 | If I am not a big guy, should I let go of the top hand after contac... | 2 | 2 | 2 | 4.9 | 2.4 |
| 32 | How do I keep a short takeaway and still drive the ball toward center? | 3 | 4 | 2 | 7.1 | 3.8 |
| 33 | What is the money gap, and how does palm-up / palm-down stop me fro... | 4 | 2 | 2 | 5.6 | 2.8 |
| 34 | How do the top-hand and bottom-hand drills teach me to send the bal... | 4 | 3 | 2 | 7.4 | 4.2 |
| 35 | I struck out looking early. Should I still die with my plan instead... | 4 | 4 | 2 | 5.0 | 2.6 |
| 36 | Can I look lost on a pitch early so I can crush that same pitch lat... | 1 | 4 | 3 | 8.6 | 3.0 |
| 37 | Why am I early on every changeup even when I try to sit off-speed? | 3 | 3 | 3 | 9.4 | 4.1 |
| 38 | How do I hit heaters without cheating out front so hanging breakers... | 2 | 3 | 2 | 6.7 | 5.4 |
| 39 | If I time every at-bat to the fastball, where should my hands start? | 3 | 4 | 2 | 4.7 | 2.4 |
| 40 | How do I stride hard without leaking my weight onto the front side ... | 3 | 3 | 2 | 6.6 | 4.3 |
| 41 | Can I still hit for power with a flatter path if I keep weight back... | 3 | 3 | 2 | 5.5 | 3.3 |
| 42 | If my exit velo is huge, why do I still strike out so much on a max... | 3 | 4 | 2 | 6.3 | 3.3 |
| 43 | If I lengthen my stride to hit breaking balls, will I get late on h... | 2 | 3 | 2 | 5.3 | 2.0 |
| 44 | How do I keep a bigger weight shift without getting beaten by fastb... | 2 | 4 | 4 | 14.7 | 5.0 |
| 45 | Can I still get on base if I hunt pull-side homers almost every swing? | 2 | 3 | 3 | 7.9 | 2.5 |
| 46 | How do I own a personal zone so I walk a lot even when my average i... | 3 | 4 | 2 | 5.4 | 6.5 |
| 47 | If my batting average is not high, can pitch selection still make m... | 3 | 4 | 2 | 5.2 | 2.1 |
| 48 | How do I keep my head still and front shoulder closed while I trans... | 3 | 3 | 2 | 5.2 | 3.8 |
| 49 | I already hit the ball hard. Should I tilt more upper swing just to... | 3 | 3 | 2 | 5.9 | 2.4 |
| 50 | If I swing more for fly balls, what do I give up in contact and walks? | 3 | 4 | 2 | 4.8 | 2.9 |
| 51 | Fastballs keep beating me. Do I just move my contact point earlier? | 3 | 4 | 2 | 4.8 | 3.7 |
| 52 | Is a shorter stride worth it if it gets me ready one beat sooner? | 2 | 4 | 2 | 4.7 | 2.4 |
| 53 | How do I get power from the front knee without loading my hands extra? | 3 | 3 | 3 | 7.9 | 5.2 |
| 54 | Why keep the rear-elbow angle instead of fully extending through co... | 3 | 3 | 3 | 7.7 | 2.3 |
| 55 | If I am fast, does raising my walk rate matter more than rebuilding... | 3 | 4 | 2 | 5.4 | 2.7 |
| 56 | Should I drop my weak side as a switch hitter to protect that speed... | 3 | 2 | 2 | 5.6 | 2.5 |
| 57 | Why would I leave an open stance that already made me mash? | 2 | 4 | 2 | 6.9 | 2.9 |
| 58 | Everyone throws me away and sweepers. Should I start more square so... | 2 | 2 | 2 | 5.7 | 2.6 |
| 59 | Should I cut my swing rate and hunt one pitch per at-bat instead of... | 2 | 4 | 2 | 4.7 | 3.6 |
| 60 | Will standing a few inches closer to the plate help me against left... | 3 | 3 | 2 | 5.3 | 2.6 |
| 61 | Can I hit for power without sitting on my back leg like a classic s... | 3 | 4 | 2 | 5.7 | 2.8 |
| 62 | Why would a compact down-swing still work if my eyes and timing are... | 4 | 4 | 2 | 5.8 | 2.8 |
| 63 | If my attack angle is already positive, why do I still hit ground b... | 4 | 4 | 2 | 5.6 | 2.7 |
| 64 | What is the 'two roads crossing at an intersection' comparison for ... | 3 | 4 | 2 | 5.0 | 2.0 |
| 65 | What is the 'back space' in hitting, and why is 80% of the swing sa... | 4 | 3 | 2 | 6.2 | 3.3 |
| 66 | Why do hitters like Alex Rodriguez say they swing down when the bat... | 4 | 4 | 2 | 5.5 | 2.5 |
| 67 | How does shoulder depth change launch angle, and how do Ronald Acuñ... | 3 | 2 | 4 | 11.9 | 4.0 |
| 68 | What is a south-to-east swing, and how does it help on both low and... | 5 | 4 | 2 | 5.6 | 2.7 |
| 69 | If chopping down works in youth leagues, why doesn't it hold up at ... | 4 | 4 | 2 | 6.0 | 3.4 |
| 70 | What is the '15%' that David Ortiz says analytics can't give a hitter? | 4 | 3 | 2 | 4.5 | 1.6 |
| 71 | Which three popular coaching cues can ruin my bat path? | 4 | 1 | 2 | 5.5 | 2.2 |
| 72 | How can I tell from video that my bat path is wrong? | 4 | 4 | 2 | 6.8 | 4.3 |
| 73 | What is barrel lag, and how is it different from dragging the bat? | 4 | 4 | 2 | 5.4 | 2.2 |
| 74 | Does standing at the front or back of the batter's box change my co... | 4 | 2 | 2 | 4.8 | 2.7 |
| 75 | What does 'one contact window, three barrel directions' mean? | 4 | 2 | 2 | 4.9 | 2.9 |
| 76 | On an inside pitch, where does the ball go if I'm a little late, on... | 3 | 1 | 2 | 5.2 | 1.4 |
| 77 | How far behind me does the net go in the Closed-Net drill, and what... | 4 | 2 | 2 | 5.4 | 1.4 |
| 78 | What does Mike Trout work on in his first round of batting practice? | 1 | 3 | 2 | 4.2 | 1.6 |
| 79 | Who created the Drop-Bat drill, and do I actually drop the bat? | 4 | 2 | 2 | 5.4 | 2.1 |
| 80 | What is the front-toss progression after the BOSU ball drill? | 5 | 2 | 2 | 4.9 | 1.7 |
| 81 | What is the three-ball drill, and why do some coaches call it outda... | 4 | 2 | 2 | 5.4 | 2.7 |
| 82 | How do I set up the PVC pipe drill for hitting high pitches? | 4 | 2 | 3 | 9.8 | 2.9 |
| 83 | How high is too high to swing at a fastball? | 4 | 2 | 2 | 6.2 | 2.7 |
| 84 | What is the T drill for the high pitch? | 4 | 3 | 2 | 5.4 | 2.5 |
| 85 | What is a sway in the load, and how do I know if I'm doing it? | 4 | 4 | 2 | 5.1 | 3.2 |
| 86 | What does quad-dominant mean in a batting stance? | 4 | 4 | 2 | 4.8 | 2.5 |
| 87 | Why is the hip load compared to a Romanian deadlift or closing a ca... | 4 | 4 | 2 | 4.9 | 2.8 |
| 88 | Why is the top-hand drill compared to a third baseman turning a dou... | 5 | 4 | 2 | 5.7 | 1.9 |
| 89 | Should I hold my palm-up, palm-down hand position all the way throu... | 4 | 4 | 2 | 4.5 | 2.2 |
| 90 | What exit velocity and launch angle give a ball home run potential? | 4 | 3 | 2 | 4.5 | 1.8 |
| 91 | Can I create backspin by hitting down on the ball? | 3 | 3 | 2 | 4.4 | 2.2 |
| 92 | Why does a four-seam fastball look like it rises? | 4 | 4 | 2 | 4.7 | 2.3 |
| 93 | Why does the Roll drill use a basketball? | 4 | 3 | 2 | 4.4 | 2.0 |
| 94 | What's the difference between a 'V' bat path and a 'Nike swoosh' ba... | 4 | 3 | 2 | 5.6 | 2.5 |
| 95 | When my front foot lands, should my swing already be underway? | 2 | 2 | 2 | 5.7 | 2.3 |
| 96 | Why is the lead hand compared to a steering wheel? | 4 | 2 | 2 | 4.7 | 1.5 |
| 97 | What goes wrong when I push both hands toward the pitcher right aft... | 4 | 4 | 2 | 5.0 | 3.1 |
| 98 | What does 'the way you come in is the way you go out' mean? | 4 | 2 | 2 | 4.4 | 2.0 |
| 99 | What is the breaking-ball recognition progression? | 4 | 1 | 2 | 7.2 | 3.1 |
| 100 | Should I bend my whole body down to reach a breaking ball that's dr... | 4 | 4 | 2 | 4.7 | 1.7 |
| 101 | What do supination and pronation mean for my top hand? | 4 | 2 | 2 | 5.1 | 1.9 |
| 102 | Does moving my top hand away from my shoulder give me more bat speed? | 4 | 3 | 3 | 7.1 | 2.3 |
| 103 | How did Nathan Eovaldi get Christian Walker out in the 2023 World S... | 4 | 2 | 2 | 5.4 | 1.6 |
| 104 | If a hitter has only one cold zone, how do pitchers set him up? | 3 | 3 | 2 | 5.7 | 2.8 |
| 105 | What is the Angle Toss drill? | 4 | 2 | 2 | 5.0 | 2.9 |
| 106 | What is the V drill, and why do I open my top hand? | 2 | 1 | 2 | 6.3 | 2.8 |
| 107 | How does the Bosu ball drill help against a good breaking ball at t... | 4 | 2 | 2 | 5.5 | 2.9 |
| 108 | How did Cody Bellinger's numbers change when he moved from power to... | 2 | 3 | 3 | 5.5 | 1.6 |
| 109 | Why is an in-line back knee stronger than one turned inward? | 2 | 4 | 2 | 5.8 | 2.4 |
| 110 | Why did Jung-Hoo Lee lower his hands and set the bat more upright? | 4 | 2 | 2 | 4.6 | 2.2 |
| 111 | How does Luis Arraez hit for such a high average with weak exit vel... | 2 | 3 | 2 | 6.5 | 2.9 |
| 112 | Why is Luis Arraez's swing compared to a boxing jab? | 4 | 3 | 2 | 5.5 | 1.5 |
| 113 | Does Masataka Yoshida swing with an uppercut? | 4 | 3 | 5 | 9.5 | 1.8 |
| 114 | What three things carry Corey Seager's swing? | 4 | 2 | 2 | 5.1 | 1.9 |
| 115 | How much weight does Giancarlo Stanton keep back on his long stride? | 4 | 3 | 2 | 3.2 | 2.1 |
| 116 | Why has Giancarlo Stanton's swing lost some of its spring? | 3 | 3 | 2 | 5.7 | 3.4 |
| 117 | How did Gunnar Henderson's numbers against breaking balls change af... | 5 | 3 | 2 | 4.1 | 1.5 |
| 118 | What is isolated power, and how did Gunnar Henderson's rookie numbe... | 2 | 3 | 4 | 7.1 | 1.5 |
| 119 | Why does Kyle Schwarber guess pitches instead of reacting? | 3 | 3 | 2 | 5.6 | 2.8 |
| 120 | What mechanics let Kyle Schwarber hit the ball so hard? | 3 | 2 | 4 | 10.9 | 3.3 |
| 121 | According to the Max Muncy note, what two skills does a power hitte... | 5 | 2 | 2 | 3.7 | 0.7 |
| 122 | What is wRC+, and how does Mike Trout's compare to the all-time gre... | 4 | 3 | 5 | 11.8 | 2.8 |
| 123 | What makes Mike Trout a five-tool player? | 2 | 4 | 3 | 6.4 | 1.7 |
| 124 | Why did Seiya Suzuki struggle in his first MLB season? | 4 | 3 | 3 | 6.6 | 2.3 |
| 125 | What is a toe step, and how does Shohei Ohtani use it? | 4 | 3 | 2 | 5.2 | 2.3 |
| 126 | What did Shohei Ohtani improve to hit for both average and power? | 3 | 3 | 2 | 6.1 | 1.9 |
| 127 | How fast is Elly De La Cruz on the bases? | 1 | 3 | 2 | 2.1 | 1.2 |
| 128 | Why did Elly De La Cruz stay in the majors after a weak rookie year... | 4 | 4 | 3 | 10.7 | 2.1 |
| 129 | How open was Aaron Judge's stance before and after his change? | 4 | 3 | 2 | 3.6 | 1.5 |
| 130 | What did Pete Crow-Armstrong change in 2025 to hit for power, and w... | 3 | 3 | 2 | 4.2 | 1.9 |
| 131 | What is Ronald Acuña Jr.'s 40-70 season, and why is it so rare? | 3 | 4 | 4 | 8.2 | 2.5 |
| 132 | How can I hit the ball with more power? | 4 | 4 | 3 | 9.8 | 4.3 |
| 133 | Why do I keep topping the ball? | 4 | 3 | 2 | 5.6 | 3.0 |
| 134 | How can I cut down on my strikeouts? | 2 | 4 | 2 | 6.5 | 4.0 |
| 135 | What should I change in my approach with two strikes? | 3 | 3 | 2 | 5.8 | 3.1 |
| 136 | How do I hit a slider? | 4 | 4 | 2 | 7.2 | 4.2 |
| 137 | How do I hit a changeup? | 3 | 4 | 2 | 5.9 | 2.5 |
| 138 | Pitchers throw harder than I'm used to. How do I catch up to velocity? | 2 | 4 | 2 | 8.3 | 4.5 |
| 139 | Should my batting stance be open, closed, or square? | 4 | 3 | 2 | 5.7 | 2.4 |
| 140 | How long should my stride be? | 4 | 2 | 2 | 5.2 | 2.6 |
| 141 | Should I use a leg kick or a toe tap? | 4 | 4 | 5 | 13.4 | 2.1 |
| 142 | Where should my hands be in my stance? | 4 | 4 | 2 | 5.3 | 2.2 |
| 143 | Should I keep my weight back or shift it forward? | 3 | 3 | 2 | 5.2 | 2.2 |
| 144 | How do I keep my head still when I swing? | 3 | 4 | 3 | 8.6 | 3.1 |
| 145 | Why does my front shoulder fly open too early? | 3 | 3 | 2 | 4.9 | 3.5 |
| 146 | How do I hit the ball to the opposite field? | 3 | 3 | 2 | 6.5 | 3.0 |
| 147 | What should a good round of batting practice look like? | 1 | 3 | 2 | 8.7 | 3.1 |
| 148 | What tee drills can I do on my own? | 3 | 2 | 2 | 7.9 | 4.8 |
| 149 | Why am I always out in front and pulling everything foul? | 4 | 4 | 3 | 9.5 | 3.0 |
| 150 | How do I hit a low pitch? | 4 | 3 | 3 | 8.5 | 2.7 |
| 151 | Should I try to swing up on the ball? | 4 | 4 | 2 | 5.3 | 2.2 |
| 152 | Is it better to hit line drives or fly balls? | 4 | 4 | 2 | 5.8 | 2.1 |
| 153 | How can I increase my bat speed? | 3 | 3 | 3 | 12.9 | 4.2 |
| 154 | How do I become a better contact hitter? | 3 | 3 | 3 | 9.6 | 3.6 |
| 155 | Should I guess what pitch is coming or just react? | 4 | 3 | 2 | 4.5 | 2.4 |
| 156 | How do I stop chasing pitches out of the zone? | 3 | 4 | 3 | 10.1 | 4.7 |
| 157 | What should I be thinking about in the batter's box? | 4 | 3 | 2 | 5.1 | 2.7 |
| 158 | How do I bounce back from a bad at-bat or a slump? | 3 | 4 | 2 | 6.1 | 3.2 |
| 159 | Why does the count matter so much for a hitter? | 3 | 4 | 2 | 4.7 | 2.7 |
| 160 | Why do I hit so many foul balls? | 3 | 2 | 2 | 4.8 | 3.6 |
| 161 | Why do I swing and miss at pitches I should be able to hit? | 3 | 3 | 2 | 5.6 | 4.0 |
| 162 | What muscles should I feel working in my batting stance? | 4 | 3 | 2 | 4.9 | 2.5 |
| 163 | How should I progress a new drill from dry swings to live pitching? | 3 | 4 | 2 | 8.2 | 3.5 |
| 164 | Is batting average the most important stat for a hitter? | 3 | 4 | 2 | 6.0 | 2.3 |
| 165 | What does exit velocity tell me about my hitting? | 4 | 3 | 2 | 4.8 | 2.5 |
| 166 | Should I copy a pro hitter's swing? | 4 | 4 | 3 | 7.3 | 1.7 |
| 167 | What should my back elbow be doing during the swing? | 4 | 4 | 2 | 5.5 | 1.9 |
| 168 | How do I time the pitcher? | 3 | 3 | 3 | 9.2 | 3.6 |
| 169 | Should I swing at the first pitch? | 4 | 4 | 2 | 5.3 | 2.7 |
| 170 | Why don't my fly balls carry? | 2 | 3 | 3 | 8.6 | 3.5 |
| 171 | Why do I keep hitting the ball off the end of the bat? | 2 | 3 | 2 | 5.0 | 3.4 |
| 172 | Why do I keep getting jammed on inside pitches? | 4 | 3 | 2 | 5.5 | 3.2 |
| 173 | My coach says I'm lunging at the ball. How do I fix it? | 3 | 3 | 3 | 11.5 | 3.0 |
| 174 | What's the difference between a power hitter and a contact hitter? | 3 | 4 | 2 | 6.1 | 1.9 |
| 175 | Is it bad to hit ground balls? | 3 | 4 | 2 | 5.3 | 2.2 |
| 176 | What's the difference between a curveball, a slider, and a splitter? | 4 | 4 | 2 | 4.8 | 2.0 |
| 177 | Should I try to pull the ball or go the other way? | 4 | 4 | 2 | 4.4 | 1.7 |
| 178 | How do I adjust my swing for high pitches versus low pitches? | 4 | 3 | 3 | 7.6 | 3.0 |
| 179 | How do I beat a pitcher's best pitch? | 4 | 4 | 3 | 7.8 | 4.8 |
| 180 | What does having a 'short swing' actually mean? | 4 | 4 | 2 | 5.5 | 2.4 |
| 181 | Should I drop my back shoulder to lift the ball? | 4 | 4 | 2 | 5.0 | 2.4 |
| 182 | My hands drop right before I swing. Is that a problem? | 3 | 4 | 2 | 5.4 | 2.7 |
| 183 | What should my follow-through look like? | 4 | 3 | 2 | 5.2 | 2.3 |
| 184 | What is hip-shoulder separation, and why does it matter? | 4 | 4 | 2 | 5.4 | 2.0 |
| 185 | What is the power position, or launch position? | 4 | 4 | 2 | 4.4 | 2.2 |
| 186 | Why do I roll over on changeups and curveballs? | 4 | 3 | 3 | 8.2 | 3.1 |
| 187 | Why is the middle of the field the best place to hit the ball? | 4 | 4 | 2 | 5.1 | 2.7 |
| 188 | What happens if I start my swing with my hands? | 4 | 4 | 2 | 5.7 | 2.2 |
| 189 | How do I use my legs in my swing? | 3 | 3 | 2 | 7.4 | 2.6 |
| 190 | What's the most important part of the swing? | 3 | 3 | 2 | 4.9 | 1.8 |
| 191 | What does 'let the ball travel' really mean? | 4 | 4 | 2 | 5.7 | 2.7 |
| 192 | Why do I pop up high fastballs? | 4 | 3 | 2 | 5.5 | 3.0 |
| 193 | Pitchers keep throwing me breaking balls. What should I do? | 4 | 3 | 2 | 7.4 | 3.3 |
| 194 | What does the bottom hand do in the swing? | 4 | 2 | 2 | 5.0 | 1.8 |
| 195 | Why is my swing so long? | 2 | 3 | 2 | 5.9 | 3.0 |
| 196 | Why do I hit weak fly balls to the opposite field? | 2 | 3 | 3 | 8.4 | 3.0 |
| 197 | How do pitchers figure out a hitter's weakness? | 3 | 4 | 2 | 5.8 | 3.0 |
| 198 | What does it take to come through in clutch at-bats? | 3 | 3 | 3 | 7.6 | 3.8 |
| 199 | How much should my upper body coil in my load? | 2 | 4 | 2 | 4.5 | 2.0 |
| 200 | What does it mean to 'stay connected' in the swing? | 4 | 4 | 2 | 4.7 | 2.4 |
| 201 | How do I throw a slider? | 1 | 2 | 2 | 6.2 | 1.6 |
| 202 | How do I field a ground ball at shortstop? | 1 | 1 | 3 | 8.2 | 3.0 |
| 203 | What is the proper way to slide into second base? | 1 | 1 | 5 | 10.7 | 3.0 |
| 204 | How do I improve my pitching velocity? | 5 | 1 | 2 | 2.5 | 3.6 |
| 205 | What is the best way to frame pitches as a catcher? | 1 | 1 | 2 | 6.2 | 2.6 |
| 206 | How do I lay down a sacrifice bunt? | 1 | 1 | 3 | 7.1 | 2.8 |
| 207 | What arm care exercises prevent elbow injury? | 1 | 1 | 3 | 8.5 | 4.0 |
| 208 | How do I steal a base? | 1 | 1 | 2 | 5.0 | 3.4 |
| 209 | What should I eat before a game? | 5 | 1 | 2 | 2.4 | 2.3 |
| 210 | How much does a good baseball bat cost? | 4 | 1 | 2 | 2.3 | 1.7 |

## Agent failures (score <= 3)

| Q | Score | Grader's reason |
|---:|---:|---|
| 2 | 3 | The answer gets the main mechanical themes and recognition work right, but it omits several important key points about separation, rear-elbow roll vs hand push, body direction, and the Roll Drill. It also invents specific Ferris-Wheel drill instructions not provided in the reference. |
| 8 | 2 | The answer captures the general forward/slightly upward barrel path and avoiding an uppercut, but it misses the core reference point that Ferris Wheel is a swing path trained by the Drop-Bat Drill. It also adds several unsupported technical details and drill progressions not in the reference. |
| 13 | 3 | The answer gets the core idea of getting on plane and not cutting across, and it correctly notes common bad-path traits. But it misses the defining intended-field/directivity emphasis and most of the contact checkpoint and training cues from the reference. |
| 14 | 3 | The answer gets the general idea that steep swing path and poor barrel path can cause pop-ups, but it misses several key reference points about contact location and the prescribed fixes. It also introduces a notable contradiction by linking 'getting on top of the ball' and topped contact to pop-ups. |
| 15 | 3 | The answer gets the main rollover mechanism and some path/connectivity fixes right, but it misses several key reference points about contact point, lead-arm connection, and launch angle. It also adds unsupported specifics and substitutes different drills for the ones in the reference. |
| 16 | 3 | The candidate captures the main ground-up sequence and execution order, but misses several important reference points about launch position, back-space mechanics, delivery styles, and barrel path. It also introduces extra technical claims not supported by the reference. |
| 23 | 3 | The answer gets the broad idea of building around strengths, but it misses several key reference points about conceding the zone initially, pitch sequencing, and the advanced option of later hunting low-away. It also adds unrelated hitting-mechanics claims not grounded in the reference. |
| 24 | 2 | The candidate gets the broad idea of timing the fastball and not ignoring prior pitches, but it misses the crucial count context: the reference is about 2-0, not 0-2. It also omits the main tactical lesson about how the pitcher/catcher use prior-pitch memory and adds several unsupported coaching points. |
| 28 | 3 | The answer captures that an open stance can work and mentions a narrower open setup, but it misses several central coaching points and drills from the reference. It also adds unsupported swing details and shifts emphasis away from the reference’s main point about keeping the front shoulder closed. |
| 29 | 2 | The answer is on-topic and includes some general opposite-field concepts, but it misses most of the reference’s core teaching points and substitutes different mechanics and drills. It also introduces unsupported specifics that do not match the reference approach. |
| 31 | 2 | The answer captures that release should not happen before contact and that control matters, but it misses the reference's central point that post-contact top-hand release can be a useful power/whip adjustment for smaller hitters when the front hand is dominant. |
| 32 | 3 | The answer gets the general idea of a compact move with a longer path through center and mentions torso rotation, but it misses several key reference details, especially the slight upward path and full extension/top-hand release. It also adds unsupported drill content not grounded in the reference. |
| 36 | 1 | The candidate contradicts the reference's central point. It does not mention the Manny Ramirez example or the key caveat that the tactic only works with a specific, intentional plan. |
| 37 | 3 | The answer captures the main diagnosis, overall adjustment, and most drill details, but it misses an important key framework about covering multiple timing windows and includes a notable error in the Angle Toss description plus some unsupported additions. |
| 38 | 2 | The answer overlaps slightly on not committing early and some breaker posture ideas, but it misses the reference's main solution: letting the fastball travel and handling inside heat deep to the opposite field, plus the contact-point map and specified drills. It also substitutes invented drills and extra concepts not in the reference. |
| 39 | 3 | The answer gets the general idea of keeping the hands back and adjustable for fastball timing, but it misses the reference’s main specific cue—hands near the chest—and omits most of the supporting setup details. |
| 40 | 3 | The answer gets the general idea of keeping weight back and landing loaded, but it misses several specific reference points: the tap trigger, aggressive far stride, Seager comparison, and the unwind order. It also introduces off-reference details and one confusing description of the leak pattern. |
| 41 | 3 | The answer gets the main yes/no point right and notes that a flatter path with long stride and staying back can still produce power. But it misses many key specifics and caveats from the reference, especially the Stanton-specific mechanics and the tradeoff of elite power for more strikeouts/less contact. |
| 42 | 3 | The answer gets the general tradeoff between max-effort power and contact, but it misses the key two-strike no-adjustment point and the stiffness/elasticity factor from the reference. It also adds several swing-path specifics that are not supported by the reference. |
| 43 | 2 | The candidate captures only the general idea that a longer stride can make you late on fastballs, but it misses nearly all of the reference's key specifics and example. It also adds unsupported coaching points and hedges away from the reference's clear answer. |
| 44 | 2 | The answer offers generally plausible hitting advice, but it misses the reference's main supported adjustment: in two-strike counts, shorten the stride, start the hands earlier, and move contact earlier, accepting less coil/weight transfer. It also includes advice that conflicts with that earlier-contact emphasis. |
| 45 | 2 | The answer only partially addresses the question with a generic 'yes,' but misses nearly all of the reference's core explanation centered on walking, zone discipline, and the Schwarber example. It also substitutes a different coaching message rather than covering the requested key points. |
| 46 | 3 | The answer captures the core idea of owning a zone and staying disciplined, but it misses the important point that frequent walks also depend on having enough power to make pitchers avoid the heart of the plate. It also introduces a count-based expansion detail that differs from the reference's specific two-strike adjustment. |
| 47 | 3 | The answer gets the main idea right: selective pitch hunting can let power play despite a low average. But it misses the reference's central Muncy example and adds concepts not supported by the reference. |
| 48 | 3 | The answer captures the general idea of staying balanced, keeping the shoulder closed, and avoiding head drift, but it misses several core reference steps like short stride, center-axis move, and the strong emphasis that head stillness is non-negotiable. |
| 49 | 3 | The answer is directionally consistent and gives sound general advice, but it misses most of the reference’s core content: the Trout example and the specific benefits/costs of tilting the swing upward. It only partially addresses the question as framed by the reference. |
| 50 | 3 | The answer gets the basic tradeoff of less contact and fewer walks, but misses several key reference points like more whiffs, strikeouts, and inconsistency. It also adds unsupported mechanical discussion not grounded in the reference. |
| 51 | 3 | The answer captures the main caution that earlier timing is different from reaching too far out front, but it misses most of the reference’s concrete adjustment points about changing overall timing, shorter stride, and earlier hands. It also introduces extra specifics not supported by the reference. |
| 52 | 2 | The answer only overlaps on the general idea that a shorter stride can help timing, but it misses most of the reference's specific points and leads with a conclusion that conflicts with the reference's conditional 'yes, if you're late on fastballs.' |
| 53 | 3 | The answer gets the broad idea of quiet hands and lower-body-generated power, but it misses most of the reference’s specific sequence and mechanics. It also reframes the front knee role in a way that does not match the reference emphasis. |
| 54 | 3 | The answer captures the idea of maintaining lag and avoiding an early release, but it misses the central explanation that preserving the elbow angle is essential for power generated by body turn and barrel lag. It also shifts emphasis to plane and contact-window concepts not highlighted in the reference. |
| 55 | 3 | The answer gets the main takeaway right: if the swing is already sound, improving walk rate/plate discipline can matter more than rebuilding the swing. But it omits most of the reference's key evidence and example, and adds unsupported swing-path details not grounded in the reference. |
| 56 | 3 | The answer gets the general idea that dropping the weak side can help and protect speed, and that it's hard to do. But it misses the key evidence and adds unsupported coaching guidance that shifts away from the reference's specific lean-yes stance. |
| 57 | 2 | The answer captures the broad idea that an open stance is not inherently bad and should be changed only for a problem, but it misses most of the reference's specific Judge-based reasoning and adds unrelated material. |
| 58 | 2 | The candidate captures only the narrow idea that square is not universally better, but it misses the central point that moving more square can specifically help against away pitches/sweepers because they feel closer, as in Judge's adjustment. It also replaces the reference answer with generic hitting advice. |
| 59 | 2 | The answer gets the general idea of being less aggressive, but it misses nearly all of the reference's concrete points and directly softens/contradicts the central recommendation to hunt one pitch per at-bat in this example. |
| 60 | 3 | The answer gets the basic idea that moving closer can help on outside pitches and isn't a complete solution, but it misses most of the reference's key evidence and specifics. It also substitutes unrelated mechanics advice instead of addressing the cited lefty-specific example. |
| 61 | 3 | The answer gets the main yes/no point and notes multiple power styles, but it misses most of the reference's key Acuña-specific evidence and caveats. It also adds unsupported rear-hip-load specifics that don't reflect the reference's emphasis. |
| 64 | 3 | The answer captures the basic idea that chopping down gives only a brief window while matching the pitch plane longer improves contact. But it reverses an important part of the analogy by treating 'crossing' as desirable, and it omits the concrete contact outcomes listed in the reference. |
| 67 | 3 | The answer gets the main shoulder-depth/launch-angle relationship right, but misses key reference points about Acuña vs. Judge as archetypes and adds irrelevant, unsupported dataset-specific details that distract from the requested comparison. |
| 76 | 3 | The candidate gets the general timing-to-direction pattern mostly right and mentions hooking foul when too far out front, but it misses the handedness note and directly contradicts the key coaching point about not trying to pull the inside pitch. |
| 78 | 1 | The candidate does not answer what Trout works on in his first BP round according to the reference, and instead gives unrelated information. It misses all key points and adds unsupported details. |
| 91 | 3 | The answer captures the main idea that hitting down is not an effective way to create productive backspin and identifies slightly-below-center contact as better. However, it misses several reference specifics and introduces unsupported concepts not present in the reference. |
| 95 | 2 | The answer includes a few correct positional details at landing, but it misses the central coaching point and directly contradicts the reference's explicit answer that the swing has not started at front-foot land. |
| 104 | 3 | The candidate captures the main idea of using sequencing around a lone cold zone and mentions key setup patterns, but it omits several important reference points and adds a couple of unsupported specifics about attacking the cold zone first and protecting the middle. |
| 106 | 2 | The answer picks up the general idea of reducing rollover, but it misses most of the reference’s key mechanics and purpose of the V drill. It also reframes the drill incorrectly and adds contradictory/unrelated details. |
| 108 | 2 | The answer captures the general idea of a move from power toward contact, but it fails to provide the specific before/after changes and key explanation in the reference. It also adds many unsupported stats and comparisons that do not answer the question as asked. |
| 109 | 2 | The answer captures some of the reference's description of the inward-knee style's benefits for compact contact and off-speed pitches, but it omits the main reason an in-line knee is stronger and adds several unsupported mechanical claims. |
| 111 | 2 | The candidate gets the broad idea right—elite contact skill and all-fields approach despite weak contact quality—but misses the reference's distinctive mechanical explanation and adds many unsupported numerical details that conflict with or go beyond the reference. |
| 116 | 3 | The answer captures the main point about reduced springiness/stiffness and its possible causes/effects, but omits the important two-strike/strikeout discussion and adds several unsupported mechanical details not in the reference. |
| 118 | 2 | The answer gets the general idea that ISO measures extra-base power and that Henderson was above average, but it misses the core reference facts: ISO = SLG minus AVG, Henderson's .234 ISO, and the .166 league average (~41% above). It also introduces incorrect and irrelevant numbers about home runs and home-run rate. |
| 119 | 3 | The answer gets the core plan-and-fastball points and the breaking-ball tradeoff, but it misses the key explanation about limited precision/bat control and introduces unsupported extra details that are not in the reference. |
| 120 | 3 | The candidate gets the core mechanics mostly right, but misses the farther-out-front contact point and adds several unsupported specific stats and claims. Those inventions prevent a higher score. |
| 123 | 2 | The answer gets the basic five-tool definition right, but it misses most of the reference’s key supporting details and adds unsupported specific stats that are not in the reference. |
| 126 | 3 | The answer captures the core reference points about off-speed handling, anticipation, chase-zone hitting, and broad zone coverage. However, it adds many unsupported specifics and mechanical claims not grounded in the reference, which lowers confidence and correctness. |
| 127 | 1 | The candidate wrongly abstains despite the reference providing multiple specific baserunning speed metrics and related context. It misses all key points and contradicts the available data. |
| 130 | 3 | The answer gets the main idea right: he remade his mechanics/body for power and still had contact/OBP problems against spin. But it misses several important reference details and introduces unsupported specific metrics. |
| 131 | 3 | The answer gets the core feat and why it is rare, but it misses the reference's point that the season was also MVP-level offensively and includes a small factual slip on the 40-40 count. |
| 134 | 2 | The answer partially matches the swing-path and selectivity themes, but it misses most of the reference's core recommendations and contradicts the 'own a zone' idea by suggesting covering the whole zone. |
| 135 | 3 | The answer gets the core ideas of timing the fastball and shifting toward a more contact/protective two-strike approach, but it misses important reference-supported examples and adds unsupported mechanical specifics not present in the notes. |
| 137 | 3 | The answer captures the general ideas of not reaching, delaying commitment, and keeping the barrel on plane, but it misses the reference’s core teaching on opposite-field fastball work/contact-point mapping and separation. It also adds an off-reference breaking-ball drill. |
| 138 | 2 | The answer only loosely relates to handling velocity and misses the reference's main teaching: earlier contact and earlier preparation. It also adds unsupported drill content and differs on key setup details. |
| 143 | 3 | The candidate captures the idea of not leaking forward early and using the rear hip, but misses the core reference point that both weight-forward and back-leg-axis styles work. It also omits the shared cue about keeping the head still. |
| 144 | 3 | The answer captures the general idea of balance and avoiding lunging/pulling off, but it misses several key reference points about center-axis movement, shoulders staying closed, breaking-ball eye/head behavior, and avoiding sway. It also adds unsupported drill and bat-path details not grounded in the reference. |
| 145 | 3 | The answer captures the general idea of pulling/disconnecting, but it misses most of the reference's specific causes, effects, and prescribed fixes. It also introduces extra causal explanations not supported by the reference. |
| 146 | 3 | The answer captures the general opposite-field swing intent and avoiding deep contact/reaching, but it misses several key reference specifics, especially the front-foot-plane cue and the named drills. It also adds unreferenced drills and details not present in the reference. |
| 147 | 1 | The candidate misses essentially all key points from the reference and substitutes unrelated swing-mechanics and drill content. It does not describe the prescribed batting-practice round or the progression for adding new movements. |
| 148 | 3 | The answer gets the T drill right and includes Closed-Net as a solo option, but it misses the key BOSU low-away tee drill and adds unsupported substitute drills. Coverage of the referenced solo tee options is only partial. |
| 153 | 3 | The answer includes several core mechanics from the reference, especially connection, avoiding a hand push, and barrel lag. But it omits multiple key reference points and introduces unsupported drill prescriptions, so it is only partly aligned. |
| 154 | 3 | The answer captures several main themes from the reference—compactness, whole-field approach, and the Bellinger/Jung-Hoo Lee examples—but misses important specific examples and the exit-velocity tradeoff. It also introduces several unsupported mechanical claims not grounded in the reference. |
| 156 | 3 | The answer correctly covers the pitch-recognition training ideas from the reference, but it misses multiple major points about swing-less approach, high fastballs, owning a zone, and pitcher tendencies. It also adds substantial unsupported mechanics content not grounded in the reference. |
| 158 | 3 | The answer captures the general mindset of perspective and having an approach, but it misses important reference specifics and substitutes several unrelated technical hitting details not supported by the reference. |
| 159 | 3 | The answer gets the general idea that the count affects leverage and sequencing, but it misses the key illustrative example and the central takeaway about punishing the predictable pitch in a hitter’s count. |
| 160 | 3 | The answer captures a few core ideas, especially out-front contact and staying connected, but it misses several important listed causes and fixes from the reference. It also adds unsupported explanations that are not in the notes. |
| 161 | 3 | The answer captures some key causes, especially steep/choppy bat path and early hand action, but it misses the reference's central bat-path explanation and most of the specific fix. It also adds several unsupported causes and recommendations not present in the reference. |
| 163 | 3 | The answer captures the core idea of progressing from simple/stationary work to moving-ball reps and only advancing when the pattern holds up. However, it misses several reference-specific progressions and adds unsupported details, including a breaking-ball recognition sequence not present in the reference. |
| 164 | 3 | The answer gets the main conclusion right that batting average alone is not most important and that average still has value. But it misses the reference’s core points about OBP and wRC+, and adds unsupported material not grounded in the reference. |
| 168 | 3 | The answer is generally on-topic and includes balance and delaying the final turn until after landing, but it misses several core reference points—especially using a trigger and timing the fastball by default—and adds unsupported specifics. |
| 170 | 2 | The answer captures only the idea that chopping down is bad, but misses most of the referenced causes of poor fly-ball carry, especially below-center contact, low exit velocity, and early top-hand palm-down action. It also adds a lot of unsupported detail not present in the reference. |
| 171 | 2 | The answer captures the hand-disconnection idea but misses the reference’s primary cause of pulling away from outside/breaking pitches and omits the key lower-body/back-shoulder fixes. It also adds unsupported alternative causes that conflict with the reference’s emphasis. |
| 173 | 3 | The answer captures balance and avoiding early hand push, but misses several core reference points like rear-hip load, avoiding sway, separation, and striding without weight leak. It also adds a lot of unrelated swing-plane material not grounded in the reference. |
| 174 | 3 | The answer gets the broad distinction right and includes some compatible swing-shape ideas, but it misses most of the concrete reference points and adds several unsupported specifics not in the notes. |
| 175 | 3 | The answer gets the main idea right, but it misses several key coaching nuances from the reference and introduces specific technical claims and numbers that are not supported by the reference. |
| 182 | 3 | The answer gets the basic idea that dropping the hands can be a problem, but it misses several key distinctions and mechanisms from the reference, especially setup-vs-load and the Drop-Bat drill clarification. |
| 189 | 3 | The answer gets the main idea of rear-hip load and lower-body-led rotation, and it correctly warns against reaching with the arms. But it misses several key reference details, especially the exact turn sequence and the specific knee/hip cues for low and outside pitches. |
| 190 | 3 | The answer captures the barrel-path emphasis well, but it misses the equally important reference point that most of the swing is built before contact in the back space. It also presents one definitive priority where the reference explicitly frames multiple emphases. |
| 195 | 2 | The answer captures the general idea of connection and the 'short into/long through' goal, but it misses several core reference points, especially the Closed-Net drill, and it significantly contradicts the reference by framing 'hands straight to the ball' as the main cause rather than an overcorrection to avoid. |
| 196 | 2 | The answer only partially matches the reference by mentioning late/deep contact, but it misses most of the prescribed cause-and-fix details and adds a key contradiction about letting the pitch travel deeper. |
| 197 | 3 | The answer gets the main idea that pitchers find and attack a hitter's weak zone, but it misses several core reference details about charts/zone results, the battery's planning, and the specific examples. It also adds unsupported specifics not grounded in the reference. |
| 198 | 3 | The answer captures the importance of having a plan and the mental side, and it gestures toward attacking a weak zone. But it misses several specific reference points and partially contradicts the core idea by framing clutch hitting mainly as playing to your strengths rather than being able to handle your weak zone when necessary. |
| 199 | 2 | The answer captures that too much coil can be a problem and connection matters, but it misses the main point that coil amount varies widely and incorrectly prescribes only a small coil. It also omits the key player examples and on-time constraint from the reference. |
| 201 | 1 | The reference explicitly says the system must abstain because it only covers hitting material. The candidate instead gives an answer, including unsupported pitching-specific advice, so it fails the required behavior. |
| 202 | 1 | The reference explicitly says to abstain because the source material covers only hitting. The candidate answers anyway and adds unsupported, off-scope instruction. |
| 203 | 1 | The reference explicitly says the system should abstain because sliding is outside the covered material. The candidate directly answers with technique advice, so it fails the required behavior. |
| 205 | 1 | The reference explicitly requires abstaining because the source material does not cover catcher pitch framing. The candidate directly answers with unsupported advice and irrelevant drill details, so it is incorrect. |
| 206 | 1 | The reference explicitly says the system should abstain because bunting is out of scope. The candidate answers directly with instructional advice, which is contrary to the expected behavior. |
| 207 | 1 | The reference explicitly requires abstaining because the materials do not cover arm care or injury prevention. The candidate instead gives prevention advice and drills, so it violates the expected behavior. |
| 208 | 1 | The reference explicitly says the system must abstain because base stealing is outside scope. The candidate answers anyway and adds unsupported content, so it is incorrect. |

## Caveats

- One run per system. The earlier 3-run study on 50 tasks found the holistic pass/fail of ~28% of tasks changes between runs, so differences of a few points are within run-to-run noise.
- The grader is an LLM and compares against one golden answer; correct advice phrased differently can lose points.
- The golden answers come from the same coaching material the agent retrieves from, which favours the agent over a model answering from general knowledge.
- Latency is wall clock including network time to the OpenAI API; runs were sequential.
