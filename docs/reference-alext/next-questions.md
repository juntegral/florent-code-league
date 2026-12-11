# 알렉스에게 다음에 물을 것 (보내지 않음)

사용자 2026-12-11: "어떻게 큰 방향전환을 ai가 하게 했나. 우리 경험상으로는 그게 잘 안됐으니까." + "과적합 방지 관련해서도 조금 물어보면 좋긴 할듯."
cambc-autumn을 읽고 직접 해 본 뒤 답장할 때 같이 보낸다. 가볍게, 코드·설정은 묻지 않는다.

## 초안

```
hey, finally went through cambc-autumn and tried a few of the ideas, learned a ton. two things i'm still curious about:
1. how did you get agents to actually make big direction changes? in my runs they mostly kept polishing whatever was already there, even when i told them to go big.
2. on overfitting, did generated maps hold up on their own, or did you need other things on top (like more opponent variety or maps the agents never saw)?
```

번역: 드디어 cambc-autumn 다 읽고 아이디어 몇 개 직접 해 봤어, 엄청 배웠어. 아직 궁금한 게 두 가지 있어.
1. 에이전트가 실제로 큰 방향 전환을 하게 어떻게 만들었어? 내 경우엔 크게 가라고 해도 대부분 이미 있는 걸 다듬기만 했어.
2. 과적합은 생성 지도만으로 버텼어, 아니면 다른 것도 더 필요했어(상대를 더 다양하게, 에이전트가 못 본 지도 같은)?

## 메모
- 2번은 cambc 레포에서 답의 일부가 이미 보인다(생성 지도만으로는 못 막았고 상대 모형을 고침, `cambc-deep-read.md`). 그래서 FCL에서는 어땠는지를 듣는 질문이다.
- 1번은 레포에 직접 답이 없다(레인 브리프의 "large refactors / avoid local maxima" 문구와 관점 단락이 단서).
