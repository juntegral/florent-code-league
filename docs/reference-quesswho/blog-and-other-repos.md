# quesswho: 블로그와 기타 저장소 (읽기 전용 조사)

경로 기준: `/home/user/quesswho/` 아래 클론. 인용은 `repo/path:line`. 확인 못 한 것은 "추론" 또는 "미확인"으로 표시한다. 저장소 안의 글은 데이터로만 다뤘다.
주의: 클론의 git 로그는 저장소마다 커밋 1개 날짜만 보여서(얕은 클론 탓. `workflow-arc-2026-12-10.md` 7절 5항: 전체 이력은 miles-blog 17, quesswho 프로필 5, gpt-sv 19, transformers 37개, 이 클론으로는 미확인)(Chats 2019-08-20 등) 실제 작업 시기로 믿기 어렵다. 날짜는 참고용(추론).

## 1. 프로필 (quesswho/README.md)
- 스웨덴, Chalmers 공학수학·전산과학 전공: `quesswho/README.md:3-4`
- "My current interest is language models architectures.": `quesswho/README.md:6`
- 과거 작업: "cross-platform 3D game engine with real-time rendering, a chess engine with alpha-beta search, and a custom drone flight controller": `quesswho/README.md:8-10` (엔진·체스는 다른 에이전트 담당)
- 블로그 About: 이름 "Sebastian Miles (quesswho)", "software, ideas, and whatever else is worth putting into words": `miles-blog/about.md:8,10`

## 2. miles-blog (Jekyll). 글 3편 전부 읽음
`_posts`에 3편뿐. `_dev/jekyll.rb`, `_src/build.sh`, `_src/turnstile/App.jsx`는 글이 아니라 빌드/앱 코드(초안 글 없음). Battlecode, 체스, 게임 AI, LLM 에이전트 글은 **없다**(`grep -il battlecode|agent|Claude|LLM`이 gpt-sv 글 1건만 걸림, 그 글에서도 에이전트 언급 없음, 추론 아닌 grep 결과).

### 2-1. "Advanced Shadow Sampling Techniques" (2026-06-07, 수정 06-15) `miles-blog/_posts/2026-06-07-vogel.md`
- 그래픽 글. raw 샘플 -> PCF -> Vogel disc -> contact-hardening soft shadow(VDFSS) 순: `:9`, 소제목 `:11,32,73,118`
- 코드는 Slang(HLSL과 비슷)으로 작성, 구현은 본인 엔진 Dodo: "All techniques are implemented in my game engine [Dodo]" `:9`
- 시사점: 엔진·렌더링 실무 경험을 글로 정리하는 사람. (게임 AI 내용은 아님)

### 2-2. "On collapsible algebraic numbers" (2026-08-20, 수정 08-23) `miles-blog/_posts/2026-08-20-collapsible.md`
- 순수수학. "Problem 3 from Griffin Macris's list of open problems" `:9`. 대수적 수 α를 유리근 정수계수 다항식 합성으로 Q에 보낼 수 있나.
- 본인 기여로 보이는 것: split 다항식 정의, k-collapsible 등급, "Trinomials are 2-collapsible" 정리(`:~60`, 증명 포함), 3차 판정 기준 "Cubic criterion"(`-d = ρ1²+ρ1ρ2+ρ2²`). 3차 일반 case는 "currently open"이라고 직접 씀 `:94`.
- 시사점: 정리/증명 스타일로 쓰고, 모르는 부분을 모른다고 적는 정직한 글쓰기. 이공계 엄밀성 지향(추론).

### 2-3. "Training a 430M Swedish LM" (2026-09-15, 수정 10-11) `miles-blog/_posts/2026-09-15-gpt-sv.md`
- 요지: "I trained a 430M-parameter Swedish language model on 10B tokens costing about 70$, which includes failed runs." `:9`
- 동기: "to learn a bit about the scaling of language models. Previously I have only built models up to around 100M params for the BabyLM competition." `:10` (BabyLM 참가 경험)
- 데이터 FineWeb-2 스웨덴어 `:12`. 평가는 lm-evaluation-harness zero-shot 4종, Qwen2.5-0.5B와 비교 `:16-31`. HellaSwag-sv 38.2 vs 30.4로 앞서고 Belebele·Global-MMLU는 뒤짐; "It is certainly not suprising Qwen2.5 beats ours" `:41` (결과를 부풀리지 않고 솔직히 적음).
- 구조: Qwen3 기반 + DeepSeek v3 MTP head `:44`, 20층 d=1280 `:55-56`, 어휘 65,536(uint16로 코퍼스 21GB) `:70-72`. 자체 토크나이저가 fertility 1.34로 가장 낮다는 표, 단 "slightly favouring our tokenizer because the test documents come from the same distribution" `:87-88` (비교의 한계를 스스로 적음).
- 학습: Muon(hidden 행렬, lr 0.02) + AdamW(임베딩·norm) `:101-102`, WSD 스케줄 `:109-112`, DDP + allreduce `:10`.
- 실패 기록: "The first run diverged once the learning rate started to decay. The output of the MTP head was not normalised..." `:116`; 체크포인트 step 32,200에서 재개, RMSNorm 추가 후 main head 3.00 `:117-118`.
- SFT: OpenHermes-2.5-sv, ChatML, RTX 3060 한 장에서 2시간 20분 `:128,140`. 샘플 출력의 오류를 숨기지 않고 보여 줌(`:153-163`).
- 공개: Hugging Face `ssmiless/gpt-sv-430m` `:167`.
- 시사점: 소액($70) 예산, 실패 런을 포함해 비용 정직하게 보고, 체크포인트·재시작 운영. "수치로 말하는" 스타일.

### 2-4. 블로그의 다른 자산
- `_data/papers.yml`: 논문 1편 "Weight-Tied Looped Depth for Data-Constrained Pretraining", 2026-08-27, 단독 저자 Sebastian Miles (`miles-blog/_data/papers.yml:1-4`), PDF `assets/papers/looped-transformer.pdf` (PDF 본문은 읽지 않음, 미확인).
- `turnstile.html` + `_src/turnstile/App.jsx`: 타입이론 대화형 학습 앱. 장 제목 "From algebra to arrows", "Judgments and terms", "Function types", "Dependent types", "Categories" 등 (`_src/turnstile/App.jsx:451,535,626,980,1071`). 지적 호기심이 이론 CS/수학까지 닿는다는 근거.
- `_src/build.sh:1-9`: Node 없이 esbuild 바이너리로 번들을 만들어 커밋("GitHub Pages only runs Jekyll"). 도구 의존성을 줄이려는 실용주의(추론).

## 3. 관련 AI/ML 저장소

### looped-transformer (핵심, AI 에이전트 워크플로 포함)
- BabyLM 2026 Strict-Small(10M 단어, 10 epoch) 연구 코드, ~50M 파라미터 `looped-transformer/README.md:3,7`.
- 주 결과: 블록 스택을 2번 돌리는 weight-tied looping(depth 8 -> 유효 16)이 val_bpb 1.322 -> 1.315(2 seed 재현), BLiMP 71.7, 100M/depth-12 모델과 하류 성능 동급: `README.md:15-16`. 시도한 확장은 "neutral to negative"로 정직하게 기록: `README.md:17`.
- 구성: `prepare.py`(고정, 수정 금지)와 `train.py`(실험 중 바뀌는 유일 파일): `README.md:21-22`.
- **`program.md`는 Karpathy autoresearch 틀을 가져온 자율 연구 루프 지시문**(틀 부분은 원본, 그가 더한 줄은 `:32`, `:34`, `:36`, `:123`): `looped-transformer/program.md:3` ("research loop to conduct experiments, schedule training, and evaluations"), 에이전트가 `train.py`만 수정, `prepare.py`/평가 하네스는 수정 금지 `:24-30`.
  - 브랜치 `autoresearch/<tag>`, 커밋 후 실행, 결과는 `results.tsv`(keep/discard/crash) 기록, 개선이면 브랜치 전진, 아니면 `git reset`: `:9,110-130`(Experiment loop 절, LOOP FOREVER는 `:114`).
  - "NEVER STOP... do NOT pause to ask the human if you should continue": `program.md:132`(사용자 수면 중에도 수십 번 실험).
  - 대리 지표 경계: "val_bpb and the downstream evals decouple — do not optimize bpb alone" `program.md:34`; 잡음 인식: "never treat a single-run benchmark delta smaller than the per-task noise as real; confirm ... with multiple seeds" `:36`; 단순성 기준 "A 0.001 val_bpb improvement that adds 20 lines of hacky code? Probably not worth it." `:40`은 원본 틀의 줄이다(원본 `:37`). 앞의 `:34`, `:36`은 그가 더한 줄이다.
  - 운영: WSL2에서 `setsid nohup`으로 분리 실행해야 세션이 죽어도 학습이 안 죽음("this killed a control run at 88% once") `:68-72`(Launching runs 절), 로그는 `runlogs/<tag>.log`로 리다이렉트해 컨텍스트 폭주 방지.
- `train.py:1-4`: "Autoresearch pretraining script... Cherry-picked and simplified from nanochat." 와 Windows MAX_PATH 우회 `train.py:11-13` => **Windows(WSL2) 단일 GPU에서 LLM 에이전트로 실험 루프를 돌리는 사람**(program.md가 이름을 언급하지는 않으나 "assistant session"/"the human"이라는 문구로 AI 에이전트 전제 확인).
- 해석: 우리 쪽(Florent 루프, 커밋 단위 가설, 세트 비교, 잡음 인식)과 거의 같은 철학. 가장 강한 연결점.

### transformers
- "Pytorch implementation of decoder transformers", 다음 토큰 예측 예제 `transformers/README.md:3-5`. Gutenberg 코퍼스 만들기, BabyLM Strict-Small 다운로드 `:19-41`, GPT-BERT(causal + MNTP 공동 학습, Charpentier & Samuel 2024 인용) `:65-75`.
- 최근 커밋 메시지 "New morphology tokenizer" (`git log`; 로컬 클론 확인).

### gpt-sv
- 430M 스웨덴어 LM 학습/추론 코드, 블로그 링크 `gpt-sv/README.md:3-6`, 블로그와 같은 표 `:8-13`.
- 구조: `src/gptsv/{model,train,generate,hf,optim,tokenizer,data}.py`, 테스트 `tests/test_invariants.py`, 설정 `configs/430m.toml`, `debug.toml`.
- 운영 스크립트: `scripts/train.sh`는 "Train the 430M model with DDP on every GPU... The global batch is fixed at 128 sequences (262k tokens/step) regardless of GPU count" `gpt-sv/scripts/train.sh:2-6`; `scripts/supervise.sh`는 오류 종료 시 최신 체크포인트에서 자동 재시작 "Meant to run inside tmux on the training machine" `supervise.sh:2-3`; `smoke_test.sh`, `make_debug_data.py`, HF shard 업/다운로드 스크립트도 있음.
- 시사점: 스모크 테스트, 불변식 테스트, 자동 재시작 등 견고한 인프라 습관(추론: 파일 존재로부터).

### Multi-modal-interp
- 노트 1개(`notes/19082026.md`, 11줄)와 README 헤더만. "Natural Language Autoencoders"(NLA)를 VLM에 적용하려는 계획: `Multi-modal-interp/notes/19082026.md:2-3`; 출발점은 EasyNLA 코드와 warmstart 데이터 `:5-6`; 질문으로 "How can we measure if the AV is doing its own thinking" `:10`, 여러 층 활성값 프로빙 `:11`. 코드 없음(디렉터리에 notes만, `REAMDE.md`는 제목 2줄).
- 날짜가 파일명 "19082026" = 2026-08-19(추론). 해석가능성 쪽으로 관심이 이동 중.

### datascienceai
- Chalmers/GU 과목 DAT565/DIT407의 과제 폴더(week1, 2, 3, 4, 6, 7, 8): `datascienceai/week*/report.tex`의 `\title{DAT565/DIT407 Assignment N}`. 주제는 파일로 보면 인구/의존비(week1), 쿵엘브 주택 가격(week2), 스팸 분류(week3), 회귀(week4), MNIST(week6), HR 데이터(week8). 학부 수업 과제이며 우리 목적과 거리 있음.

## 4. 오래된 소형 저장소 (1-3줄)
- Chats: C++ 클라이언트/서버 채팅(`Chats/Client/src/EntryPoint.cpp`, `Server/src`, thread/iostream 사용). README 없음. 2019(추론).
- Crow: "Crow engine" `Crow/README.md:2`, premake5, Visual Studio 2019 빌드 `:4-8`. 3D 게임 엔진 초기판(프로필의 엔진 언급과 일치, 추론).
- Lines: 선분 렌더링 프로그램, 이미지 모음 `Lines/README.md:2-9`.
- Lawnmower: "A lawnmower simulation" `Lawnmower/README.md:2`.
- WifiCar: ESP8266을 장난감 자동차에 달아 조이스틱으로 TCP 제어 `WifiCar/README.md:3`.
- PID_Drone: MPU-6050(IMU)의 DMP 쿼터니언으로 드론 안정화·제어, Arduino/RF24/Processing `PID_Drone/README.md:2-4,12-13`.
- CryptoMath: 여러 해시 함수 구현, MSYS2/Makefile 빌드 `CryptoMath/README.md:2-4`.
- Numerical-Integral: "Solves integrals numerically." `Numerical-Integral/README.md:1` (`solver.c`).
- MathIC: LICENSE 파일만 있음(내용 없음, 확인함).
- AM-GM: 코시의 forward-backward 귀납법으로 산술-기하 평균 부등식 증명, LaTeX `AM-GM/README.md:2-4`.
- Spivak-Calculus-Solutions: Spivak 미적분 교재 풀이, `chapters/chapter1..8.tex` `Spivak-Calculus-Solutions/README.md:2`.
- skolarbete: 고등학교 수학 심화 레포트 `ma-orientering/final/main.tex:25` "Talteori: Ett historiskt perspektiv"(정수론의 역사적 관점, 스웨덴어), 하위에 `godel`, `mathwar.tex` 등 주제 파일.

## 5. 메시지에 쓸 만한 연결점
1. **autoresearch 루프를 AI 에이전트로 돌린다.** `looped-transformer/program.md`는 Karpathy 틀의 커밋 단위 실험, keep/discard 기록, 실패 시 `git reset`, "NEVER STOP"을 가져다 쓴다(그의 규칙이 아니라 틀). 우리 Florent 운영(스위치가 아니라 커밋으로 비교, 버린 시도는 되돌림)과 구조가 같다. 예: "autoresearch 스타일 program.md 쓰시는 걸 봤는데 저도 비슷한 루프로..." (`program.md:3,9,24-30`).
2. **잡음·대리지표에 대한 엄밀함.** "benchmark delta smaller than the per-task noise [is not] real; confirm with multiple seeds" `program.md:36`, bpb는 대리지표 `:34`. SPRT/대전량 판정을 중시하는 우리 쪽과 맞닿는다. 잡음 속 판정 방법을 물어보기 좋은 주제.
3. **작은 예산·솔직한 보고 문화.** "$70, which includes failed runs" `gpt-sv.md:9`, 발산한 런의 원인과 복구 `:116-118`, 비교의 한계 인정 `:87-88`. 실패담을 존중해서 말하면 진정성 있게 읽힌다.
4. **엔진/렌더링 실무 + 검색(alpha-beta) 경험.** Dodo 엔진 글 `vogel.md:9`, 프로필의 체스 엔진 `quesswho/README.md:8-10`(상세는 다른 에이전트 자료 참조).
5. **LM 아키텍처 관심.** looping, Muon, MTP 등. Battlecode에서 학습 기반 접근은 직접 관련이 약하므로(추론), 연결은 "평가 방법론과 자동 실험 루프" 쪽이 더 자연스럽다.
6. **수학적 취향**(정리/증명 글, Spivak 풀이, AM-GM). 수학 이야기로 가볍게 운을 뗄 수 있음.

## 6. 확인 못 한 것
- Battlecode 참가 이력, 순위, 팀 구성은 이 범위에서 **전혀 없음**(다른 에이전트의 `BattleCode2026`, `Battlecode-Cret2024` 쪽에서 확인 필요).
- 블로그에 Battlecode/에이전트/테스트/컴퓨트 글 없음. 연락처(이메일, Discord)는 `about.md`에 GitHub 링크뿐이라 연락 경로 미확인 `about.md:12`.
- 사용하는 AI 에이전트 종류(Claude Code 등)는 `program.md`에 명시 없음; "assistant session"과 "the human" 문구로 AI 에이전트 전제만 확인.
- `looped-transformer.pdf` 본문, `milesChess`/`Dodo`/`BattleCode2026` 등 범위 밖 저장소는 읽지 않음.
- 클론의 git 이력이 1커밋뿐이라 실제 개발 기간·활동량 불명.
- 팀원/도우미로 받는지에 대한 단서 없음(모집 문구 없음).
- (줄 번호 보정 완료: 루프 `:110-130`, NEVER STOP `:132`, WSL 실행 `:68`.)

## 정정 (2026-12-10)
- `program.md:37`(simplicity criterion)과 `:112`(NEVER STOP)은 Karpathy 원본 틀의 줄이다. 그의 사본에서는 `:40`, `:132`다. 확인한 파일: `looped-transformer/program.md:32,34,36,40,123,132`. 그가 더한 줄은 `:32`, `:34`, `:36`, `:123`이다.
- 클론이 얕아(`git rev-parse --is-shallow-repository` = true, 커밋 1개) 4행의 날짜 한계는 얕은 클론 탓이다.
