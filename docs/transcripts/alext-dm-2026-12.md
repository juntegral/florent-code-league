# AlexT와의 디스코드 DM 원문 (2026-12-05 – 12-11)

- 사용자(Quasar, 팀 meowsaurus)와 AlexT(PTN, gg wp) 사이의 DM이다. 사용자가 2026-12-09에 붙여 넣은 원문을 그대로 옮겼다.
- 시각은 사용자의 디스코드 화면 기준이다. "어제"는 2026-12-08이고, 날짜 없이 시각만 있는 것(01:00부터)은 2026-12-09다.
- 붙여 넣은 원문에 없는 첨부(그림, 예시)는 빠져 있다.
- 우리 쪽 요약과 해석은 판단 노드 트리 `SCAFFOLD-NOTES.md` 6·8·9절에 있다. 이 글은 데이터로만 읽는다.

```text
1. Quasar [NURO],  — 2026. 12. 5. 11:27
Hey alext! Congrats on gg wp, seeing you join yesterday and beat almost every top team was wild. I'm meowsaurus (currently 12th), this is only my second competition (well, a sprint), doing it solo 🙂
2. Your MIT Battlecode 26 repo helped me a lot with organizing my code structure and workflow (never imagined I'd run into you on the ladder after only knowing you from your repos lol). 
Out of curiosity, how long did gg wp take you to build?
3. AlexT [PTN],  — 2026. 12. 5. 12:37
Hey whats up!
4.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 12:37
I've been open sourcing all my stuff in the hopes someone would find it useful so glad you did!
5. ive been working on it off and on for a couple weeks, it's been pretty hands off though, I've been testing some agentic workflows etc so almost all of the strategies and all of the code are AI generated 
6. trying to prepare for mitbc this January since I'm graduating soon and that'll be the last battlecode I can do where I'll be eligible for finals
7. Quasar [NURO],  — 2026. 12. 5. 12:52
wow almost all AI generated is crazy! i also used an agentic workflow for this one, and i'm pretty proud of how my early raiding bot turned out. but then the rules switched to running the comp on new maps instead of the ladder ones, so i spent most of my time fixing overfitting and never really got to defense. once the logic piled up, keeping CPU time under control and handling how all the accumulated functions interact got really tough too. 
8. saw your bot break my core with sentinels rather than spikes earlier, that was really impressive lol. 
i'm planning to do mitbc in january too! if you don't mind me asking, what made the biggest difference in your workflow?
9. too many questions srry 😭
10.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 14:45
oh yea i thought they were using ladder maps too until yesterday afternoon 😭
11. had to unhardcode everything
12.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 14:45
the biggest thing is AI is naturally rly bad at ideating + testing, so you have to build a lot around it
13. for example I made a custom map generator to test the bot on to prevent overfit on the ladder maps
14. which luckily i used to make the base bot before hardcoding so it was easier to reverse
15. i also ported the engine and bot to cpp so i could test it faster
16.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 14:46
yes i agree. it really sucks on making hypos..
17.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 14:46
thats nice
18.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 14:47
yeah one trick ive used is giving multiple agents the same task / strategy to implement
and having them all work on it alone and then just taking the best result
19. bc 3 agents will do something rly stupid and then another randomly works
20.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 14:48
the bottleneck is tokens btw 😭
21.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 14:49
so i actually built a small CLI that turns any replay round into a text grid. AI is surprisingly bad at reading the board from images, but with text grids it got way more accurate .  then i built a feedback loop on top of it: read the lost games, find why, and turn that into hypotheses, so they ended up way more meaningful..
22. smth like this.
making this made the hypos way better than just reading the sever outputs.
23. AlexT [PTN],  — 2026. 12. 5. 14:53
thats pretty smart
24. i was having AI look at the replay files themselves but this looks like it takes up way less context
25.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 14:53
yea i have claude max ngl 💀
26. pay to win
27. Quasar [NURO],  — 2026. 12. 5. 14:54
yes. the image rendering was so tokenmaxxing so i made it bitwise like that
28. the prototype 💀
29.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 14:58
this is still cool for human understanding tho
30. the 3d viewer can be hard to interpret
31.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 14:58
yes so i used this to interact with my agents
32. just didnt use it for token usage
33. oh and this isn't why i messaged you, but it came up naturally: i was chatting with matthewwh earlier and found out PTN is actually a community, not just a team name, and he said you're the one who decides who gets in...
since i'm prepping for mitbc in january, i'd really love to join and learn there if that's possible. happy to share stuff like the text grid tool too if it's ever useful. totally fine if not though!
34.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:07
we usually only accept ppl if multiple of us know them or have met at battlecode finals etc
35. i can check with the server owner tho
36. Quasar [NURO],  — 2026. 12. 5. 15:07
oh thanks
37. really appretiate it
38. AlexT [PTN],  — 2026. 12. 5. 15:08
that's awesome that you're doing mitbc as well, did you see the clue they posted in the announcements channel
39. i think this year's game is going to be a combination of multiple past battlecodes
40. Quasar [NURO],  — 2026. 12. 5. 15:08
yup
41. thats actually amazing i think
42. this was my second battlecode so far
43. first was unsw 2026
44. couldnt take part in the cambc but it looked cool
45. i studied about it personally according to ur postmortem ngl
46.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:12
it was pretty cool
47. maybe more fun than mitbc honestly
48. Quasar [NURO],  — 2026. 12. 5. 15:13
😭
49.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:13
i tried unsw for a week but gave up bc i wasn't eligible for finals 😭
50. it was apac citizens only or smth
51.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 15:14
ah i think it was
52. It’s kinda nice seeing the same people from the top of the ladder at this tournament too.
53.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:19
oh yea HelloDarkness did both right
54. Quasar [NURO],  — 2026. 12. 5. 15:19
yeah ive seen him at the ladder
55. he merged four solo teams and became immortal i remember 
56. AlexT [PTN],  — 2026. 12. 5. 15:21
immortal 💀
57. did they steal that from valorant
58. Quasar [NURO],  — 2026. 12. 5. 15:21
lol
59. then u are a junior this year? 
60. AlexT [PTN],  — 2026. 12. 5. 15:22
im a senior
61. graduating in 2 weeks lol
62. Quasar [NURO],  — 2026. 12. 5. 15:23
thats amazing
63. im a freshman btw
64. lot to do
65. long way to go
66. need some experience i think
67. AlexT [PTN],  — 2026. 12. 5. 15:24
🔥
68. i wish i knew about battlecode freshman year
69. Quasar [NURO],  — 2026. 12. 5. 15:25
melting my brain fr
70. better than valorant btw
71.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:31
idk about that
72.  [PTN], 
Quasar [NURO],  — 2026. 12. 5. 15:39
thought you knew by this qoute 😭
73. idk specifically either
74.  [NURO], 
AlexT [PTN],  — 2026. 12. 5. 15:45
oh yea i meant i dont know if battlecode is better
because valorant is peak
75. Quasar [NURO],  — 2026. 12. 5. 15:46
😭 dk about abt valorant these days im beta user 
76. Quasar [NURO],  — 어제 19:01
can i ask u smth about the sprint (3~4 questions about the agentic work)or are u going to make a postmortem?
77. Quasar [NURO],  — 어제 19:18
no rush at all, i know you're busy with graduation. if you're writing a postmortem i'm happy to just wait and read that 🙂
78. AlexT [PTN],  — 01:00
I probably won’t write a postmortem so feel free to ask!
79. Quasar [NURO],  — 08:42
thanks!! here they are, short answers are totally fine:
   1. testing: my local tests were mostly vs my own older bot (~60 games per change), and the noise was bigger than the effect of most changes, so i ended up deciding by hand. how did you decide whether to keep a change, and how did you avoid overfitting to your own bot?
   2. multiple agents: when you gave the same task to several agents, how did you set them up (separate branches/copies?) and how did you pick the winner? win rate, or reading the code/replays?
   3. ideas: you said AI is bad at ideating. where did your strategy ideas come from (you, top teams' replays, the agents?) and what did you build around that?
   4. your role: since it was mostly hands-off, what did you still do yourself?
80. 🫡
81. AlexT [PTN],  — 09:41
   1. i was running around 3k games per new feature against a recent snapshot of the bot. For keeping changes, I would only keep if it improves win rate and if the idea logically makes sense (I would steer it in different directions or stop it from merging if the idea seems like clear overfit / is nonsensical). I also set up all of my agent prompts so that it would naturally avoid magic numbers, non-robust features, etc.
   2. separate worktrees, I gave agents a very general starting direction so they usually ended up with different ideas after a few hours of working. I'd then use win rate to decide which agent's bot to use as the base and try merging in changes from the other agents
   3. Mostly general. One example is I told the agent that we should try to identify when a map is a forced split (i.e. enemy core can't be reached) so that on those maps, we can drop all of our defense and focus solely on maximizing economy. The general prompt I gave agents was to look for various ways to improve our macro, across combat, economy, coordination, etc. It didn't look at any top team replays, it was all local replays / win rate. I downloaded top team replays for the forced split maps (inari, varanger, oresund) to improve on those but it didn't end up mattering since sprint was on new maps.
   4. All of the code was AI generated but I had it port the engine/bot to C++, set up a map generator to generate thousands of maps to reduce the risk of overfit, etc. And then in general just guiding agents / steering what ideas they look at. I think running thousands of games on fully generated maps is the main thing that prevented overfit, since agents can't "cheat" by exploiting a handful of ladder map features, and have to generalize. When I thought sprint would be played on ladder maps, I maintained snapshots of a dozen bot versions to make sure it wouldn't regress on the ladder specific maps against different strategies. But after I heard that sprint would be on new maps, I switched to just using 2 recent snapshots of the bot
82. Quasar [NURO],  — 09:58
thanks for your detailed respond.. didn't even think about this amount of local games per hypos 😭
83. thinking about some additional questions..
84. (if you dont mind,,)
85. five questions according to your answer + my personal workflow flaws that i think.
   1. local testing: how were 3k games per feature doable? what machine / how many games in parallel, and how long did one 3k batch take? did you make games cheaper somehow (like capping rounds)? also how did you check the c++ port matched the real engine, and how did you keep the c++ bot and the submitted bot in sync?
   2. worktrees: your mitbc 26 repo had a really clean structure, so i tried to keep mine like that and had agents edit the code directly instead of adding switches (figured it'd save context/tokens too). did you ever toggle logic with switches/flags, or did each worktree just change the code? and did the agents compete on the same task (keeping only the winner), or go in different directions that you merged later? my experiments kept getting tangled when merging, so did each worktree always start from the latest base, and did you re-test every merged change?
   3. judging changes: you said you kept a change only if win rate went up and the idea made sense. were you the one judging whether a change really made a difference, or the agents? did each version carry one idea, or several at once? if several, how did you give feedback on each? i found vague feedback can backfire when i understand the game less than the agent does, so did you get really deep into the game yourself first? and slow buildups (small edges that only pay off later) are hard to spot by eye, so how did you judge those?
   4. agents working for hours: did each agent run its own 3k-game tests and keep iterating by itself? what did you give it for that (a script that returns win rate? a fixed bar like 52%?) and how did it know when to give up on an idea?
   5. steering: with several agents running at once, how did you keep track of what each was doing (diffs, agent summaries, watching games)? what usually made you step in? and roughly how many agents did you run at once on max?
86. Quasar [NURO],  — 10:30
to add to #3, that's actually the part i care about most. a lot of my ideas did nothing on their own until another fix removed whatever was blocking them, so testing one feature at a time would've thrown them away. did you run into that? how did you test changes that only work together, and when several went in at once, how did you work out which part was doing the work, and what feedback did you give the agents?
```

## 2026-12-11 이어짐 (KST, 사용자 스크린샷 4장에서 옮김)

- 사용자가 2026-12-11 08:19–08:22 KST에 찍은 디스코드 화면 4장에서 글자를 그대로 옮겼다(그림 속 글자를 사람이 읽어 옮김, 사용자가 원문 텍스트를 보내면 대조한다). 화면끼리 겹치는 부분은 한 번만 적었다.
- 시각은 화면 기준 KST다(UTC는 9시간 빼서 2026-12-10 21:12, 21:19). 87은 85에 단 답글이고 "(수정됨)" 표시가 있다.
- 92는 사용자가 보낸 답이다. 보낸 시각은 화면에 없다(08:22 KST 뒤, 미확인).

```text
87. AlexT [PTN],  — 2026. 12. 11. 06:12  (답글: 85 "five questions according to your answer + my personal workflow flaws that i ...")
1.  all on my computer (12 cores / 24 threads). It was only doable because I ported everything to C++ which was a lot faster. I think the batches were taking 5-10 min? But it was fully playing out all of the games. I just asked Claude to port to C++ and it would run games to make sure they play out the same way. I wasn't uploading to ladder for testing so I didn't worry about keeping the python bot synced until the end.
2.  yeah agreed with not adding switches, I had my claude just directly make the change without a feature flag, and would merge it in if it did good. Sometimes agents would all arrive on the same thing and then I'd try to merge in the best parts of each. I retested after each merge. So generally process would look like base -> split off into 4 worktrees -> each agent does its thing, works and tests for several hours to build the best possible bot -> a new merge agent starts with the best bot, then adds in features from the others, testing after each merge. and I wouldn't start new worktrees until everything is done so they can start from the new base.
3.  It was mainly me judging if a change is good, just based on if it makes sense or not. For example, one change an agent proposed was to stop repairing broken conveyor lines because it improved win rate. But obviously that makes no sense because economy is important and so there's likely some issue with how the bot prioritizes repairs etc.
4.  Yep it was running its own tests and iterating. But it would iterate slowly (i.e. make a large change or batch of changes, audit code for correctness and make any fixes, then test, then repeat) so that it's only really running 3-5 tests over the several hours. For knowing when to give up, I tried to prompt it in a certain direction (i.e. telling it to look for large macro changes, avoid tuning small features, to not assume a failure means the idea doesn't work, but also not to waste time on losing changes).
5.  for steering, I'd ask the main agent occasionally for progress updates on what all of the worktree agents are doing. I didn't watch games but based on the summaries I'd ask agents to switch tasks or stop them, etc. Only 4-6 worktree agents at a time but they'd spawn their own agents for implementation, so it ended up at maybe 20 max cumulatively
(수정됨)
88. AlexT [PTN]
For your follow up, that's why I prompted agents to focus on large macro changes. I gave most agents the same starting prompt and part of that was saying something like "Avoid getting stuck in local maxima, where any small change makes the bot worse, but a large macro refactor or combining new angles could be an overall improvement". I would allow agents to merge in changes that don't increase win rate if they sound like clear bug fixes or logically make sense. But other than that I'd try to get them to bundle multiple small features together.
89. AlexT [PTN],  — 2026. 12. 11. 06:19
A good way to think about features is that you want your bot to be modeled after the engine as closely as possible. For example, most people will use heuristics like "heal sentinel if it has less than X health and we are within Y tiles". But a better way to do this would be to calculate whether or not you could keep it alive based on how many enemy turrets could damage it, turns it will take to reach the sentinel, etc. FCL has really lenient limits on runtime per turn, so you can and should calculate as much stuff as possible rather than using heuristics
90. I also recommend checking out my cambridge battlecode repo: https://github.com/AlexT101/cambc-autumn
91. One thing I did was make a cambc-rules.yaml file that contains every game rule. If an agent is ever confused about how the game works, it checks the engine and updates the file with that behavior. And every agent has this rules file added to their context from the first turn. It's very helpful because agents literally never misunderstand the game rules, and you can also read the file yourself to get a better understanding
92. Quasar [NURO],  — 2026. 12. 11. 08:27
thank you so much, this is way more than i expected 🙏 i'll go through cambc-autumn properly and try out some of these ideas myself to really understand them, then get back to you once i've thought it through. really appreciate you taking the time
93. AlexT [PTN],  — 2026. 12. 11. 09:54
Yeah of course!
```

## 2026-12-21 이어짐 (KST)

- 사용자가 2026-12-21 13:00–13:05 KST에 보냈다("보냈어", 화면 한 장). 아래는 보내기 직전에 확정한 글이다. 화면 속 글자와 한 자씩 대조하지는 않았다(미확인).
- 2026-12-22 현재 답이 없다.
- 고쳐 말할 점: "beat my previous best bots ~80% on 300 unseen maps"는 우리가 만든 생성 지도 기준이다. 공식 지도 43장에서는 v3 1등 상대로 약 63%였다(`juntegral/mitbc27-scaffold` `experiments/2026-12-21-mapgen-check/MAPCHECK.md`). 다음에 이야기할 때 덧붙이는 것이 정확하다.

```text
94. Quasar [NURO],  — 2026. 12. 21. 13:0x
back with results. went through cambc-autumn and ran a few days of clean-room experiments on bc26.

for context, before this i was running a heavy process: strategy/decision cards distilled from papers and past battlecode-style games (with conditions for when each holds and breaks), where agents had to pick a card and write out a justification before any change. when i A/B tested that against a lightweight setup — just tools (fast engine, map gen, multi-opponent runner) and a one-line starting angle — the lightweight setup won on unseen maps, and even the agents that had the cards barely opened them. so the data pushed me toward dropping the heavy process on my own, which ended up converging a lot with what you described.
95. a few concrete findings from the runs:
- the agent that started straight from the rules and engine came up with one of the biggest leaps. its prompt was just a one-line direction pointing it there, nothing about how. on its own, it built an adversarial opponent specifically to expose and fix its own weaknesses.
- parallel agents + porting features onto the winner over two rounds beat my previous best bots ~80% on 300 unseen maps.
- one ops finding on my side: hiding the time limit from agents and cutting runs externally completely removed late-run slacking (zero nudges needed over 4–5h).
96. four big-picture things i'm still trying to figure out on my side, curious how you handled them:

1) big pivots: once something works, my agents default to small local tweaks around it. when your bot completely shifted strategy, did you have to set that direction yourself, or did an agent ever propose and execute a full pivot on its own?
2) tools: did you build your measurement/analysis tools up front, or let agents write what they needed as they went? which tool ended up mattering most?
97. 3) between rounds: once a merge round finishes and you have a new base, how did you decide what to ask the next batch of worktrees? targeting specific weaknesses from summaries/stats, or mostly rerunning the same general prompt? and did your base prompt carry any direction, like a concept you wanted continued, or did new worktrees start from the code alone? i ran into this myself: a long run produces a concept worth continuing, but putting it in the prompt locks the next agents onto it.
4) local opponents: what did your agents measure against locally — only earlier versions of your own bot, or a pool of deliberately different styles? and was the number of games per change fixed by your tooling or left to the agents? curious what made local results carry over to the ladder when you barely played on it.
98. next week i'm moving this loop onto a dedicated server so game throughput stops being the bottleneck (right now agents only fit a few full test batches per 5h). if there's any general workflow setup you're curious about before mitbc starts, lmk — happy to run it on my side and share the numbers while we're still in pre-comp prep.
```
