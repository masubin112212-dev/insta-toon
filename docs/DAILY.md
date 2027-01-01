# 매일 썰툰 제작 절차 (Claude 스레드용)

매일 아침 예약 작업이 이 절차를 실행합니다. 그림은 코드로 그리며 외부 API 를 쓰지 않습니다: 인물 `toon/figure.py`, 배경 `toon/scenes.py`, 조판 `toon/comic.py`, 캐릭터 목록 `toon/drawn.py`.

## 0. 매일 레퍼런스 피드백 (당분간 매일)
- 웹 검색으로 인기 인스타툰·썰툰을 1~2개 새로 조사한다. 이미 본 계정은 `docs/REFERENCE_LOG.md` 에서 확인하고 겹치지 않게 고른다.
- 연출, 구성, 대사, 그림 중 오늘 회차에 바로 쓸 개선점 1~2개를 정한다. 코드(`toon/comic.py`, `toon/drawn.py`)나 대본 원칙에 반영한다. 그림과 캐릭터를 베끼지 말고 원칙만 가져온다.
- `docs/REFERENCE_LOG.md` 에 날짜, 레퍼런스, 배운 점, 반영한 점을 적는다. 바뀐 코드는 저장소에도 커밋한다.
- 검수 요청 메시지에 "오늘의 레퍼런스 피드백"을 2~3줄로 함께 보고한다.

## 1. 회차 정하기
- `data/state.yaml` 의 `next_series_index` 로 `config/channel.yaml` 의 enabled 시리즈를 순서대로 돌린다 (전직 일진, 대치동 키즈, 막장 연애, 회사 빌런). 소재는 매번 달라지게 한다.
- `submissions/<시리즈 id>/*.md` 에 제보가 있으면 가장 오래된 것을 각색하고 `source: "submission"`, 다 쓴 제보는 `submissions/used/` 로 옮긴다.
- `data/state.yaml` 의 `titles` 와 `episodes/*/script.json` 을 읽어 이전 회차와 이어지게(연재물이면 다음 화) 쓴다.

## 2. 대본 JSON 쓰기 (v2 형식) → `drafts/<시리즈>-<회차3자리>.json`
레퍼런스 원칙은 `docs/REFERENCES.md` 를 따른다. 예시는 `drafts/daechi_kids-002.json`.
```json
{
  "series_id": "daechi_kids", "title": "20자 이내, 궁금증 유발", "hook": "25자 이내",
  "source": "original", "cover": [2, 1], "teaser": "다음 화: ...",
  "pages": [
    {"panels": [
      {"narration": "1인칭 반말 썰 (컷 위에 적힘, 45자 이내)",
       "background": "home", "shot": "wide|medium|close", "fx": "none|focus|gloom|flash|sparkle|tint|fire",
       "cast": [{"id": "seoa", "expression": "shocked", "pose": "desk", "mark": "sweat", "flip": false}],
       "lines": [{"speaker": "seoa", "text": "(괄호는 속마음 풍선) / 끝이 !! 면 외침 풍선"}],
       "sfx": {"text": "두둥", "x": 0.8, "y": 0.3, "rot": 10}}
    ]}
  ],
  "caption": "...", "hashtags": ["..."]
}
```
- 그림체(2026-12-28 개편): 어른은 약 5등신, 어린이는 몸만 작다. 배경은 원근이 있는 방이라 wide 컷에서 가장 잘 보인다. 책상 자세는 배경에 따라 노트북, 컵, 책이 놓인다.
- 새 캐릭터는 `drawn.CHARACTERS` 에 추가한다. hair_style 은 two_block, short, bob, wavy, bob_boy, buzz, ponytail. 선택 항목: bangs("part"), hair_len(긴 머리 길이), build("heavy"), age("old"), female.
- 표지 제목은 자동으로 두 줄로 나뉘고 둘째 줄이 빨간색이 된다. 가장 자극적인 말이 뒤쪽에 오게 짓는다 (예: "남친 폰에 내 / 절친 이름이 떴다").
- 표지는 감정이 가장 센 컷(cover)과 핵심 대사 한 줄(cover_line)로 만든다. 캡션 첫 줄은 기대를 뒤집는 문장, 마지막 줄은 독자에게 던지는 질문.
- 제보 느낌을 살릴 때는 첫 컷을 사연 DM 카드로 시작한다: `{"card": {"sender": "제보자 OO 님 (28)", "text": "...", "time": "오전 2:14"}, "weight": 0.8}`.
- 제목·표지 글씨(Black Han Sans)에는 ♡ 같은 특수기호가 없으니 쓰지 않는다.
- 시리즈는 가장 오래 안 올린 시리즈부터 고르고, 만든 뒤 state 의 next_series_index 를 다음 시리즈 위치로 맞춘다.
- 이어지는 회차는 첫 장에 `"recap": "지난 이야기 한 줄"` 을 넣는다.
- 새 인물이 처음 나오는 컷에는 cast 에 `"tag": "새 본부장 강태호"` 같은 이름표를 붙인다.
- 메신저 컷: `{"chat": {"title": "...", "messages": [{"from": "them|me", "name": "단톡방 이름", "text": "...", "time": "14:00", "read": true}]}}`.
- 회사 빌런 도감은 빌런마다 도감 카드로 소개한다: `{"dex": {"no": 2, "id": "park_villain", "name": "읽씹 장인", "sub": "옆 팀 박 대리", "stats": [["읽는 속도", 100]], "weak": "..."}}`.
- 그림일기 컷(대치동 키즈용): `{"diary": {"day": "방학 1일째", "weather": "모름", "doodle": "academy|snow_outside|snowman", "text": "...", "note": "빨간 펜 한 줄(선택)"}}`. 새 그림은 comic.py 의 `_doodle` 에 추가한다.
- 회상 컷은 `"tone": "memory"` 로 색을 뺀다. 괴롭힘은 장면으로 그리지 말고 흔적으로 보여준다: `"still": "bread_desk"` (cast 없이, 새 정물은 comic.py 의 `_still` 에 추가).
- 전화 컷: 걸려 온 전화 `{"call": {"name": "지은", "time": "오후 11:59"}}`, 통화 중 `{"call": {"name": "지은", "timer": "00:03", "say": "상대의 한마디"}}`. 연재물의 마지막 컷은 설명을 덧붙이지 말고 가장 궁금한 순간에 자른다.
- 회의실 화면 컷: `{"screen": {"title": "하반기 매출 분석", "by": "발표: 오 과장"}}` 또는 `{"screen": {"title": "파일 정보", "rows": [["만든 사람", "수진"]], "mark": 0}}`.
- 회사 빌런 도감은 지난 빌런을 조연으로 다시 등장시킨다. 이름표에 "빌런 2호 박 대리"처럼 번호를 적는다.
- 생활계획표 컷: `{"plan": {"title": "...", "hours": [["잠", 7], ...], "note": "...", "hot": "떡볶이 30분", "hand": true}}`. hours 는 0시부터 합이 24, 1시간짜리 칸 이름은 두 글자까지. hot 이 1시간 미만이면 바깥으로 줄을 그어 이름을 적는다.
- 두 사람이 말하는 컷은 왼쪽부터 읽히므로 먼저 말하는 인물을 cast 첫 번째(왼쪽)에 둔다.
- `"ask": "유죄? 무죄?\n댓글로 판결해주세요"` 를 넣으면 마지막 장에 독자 질문 칸이 생긴다.
- 페이지 5~6장, 장마다 컷 1~2개. 장마다 끝에 작은 웃음이나 반전을 둔다.
- 구성: 1장 훅(상황을 바로 던짐), 2~4장 전개와 고조, 5장 반전, 6장 펀치라인과 다음 화 떡밥.
- 샷을 섞는다: wide 는 상황 설명, medium 은 대화, close 는 감정. 감정 폭발 컷은 close + fx.
- mark: none, sweat, anger, surprise, question, dots, heart, sparkle.
- 대사는 32자 이내, 내레이션은 45자 이내. 짧을수록 좋다.
- 사용 가능 값은 `toon/drawn.py`(캐릭터, 표정, 포즈, 배경)와 `toon/comic.py`(샷, 효과, 기호)를 본다.
- 예전 형식(panels 목록)도 렌더링은 되지만 새 회차는 v2 로 쓴다.

## 3. 콘텐츠 원칙
- 실존 인물·학교·학원·회사·지역 상호명 금지. 제보의 개인 식별 정보는 지운다.
- 폭력·괴롭힘을 멋있게 그리지 않는다. 결과와 후회를 보여준다. 미성년자는 일상 장면만.
- 첫 컷에서 바로 상황에 몰입, 마지막 컷은 반전·여운·다음 화 떡밥.

## 4. 렌더링과 검수 요청
```
python scripts/build_episode.py drafts/<파일>.json
```
- 출력 폴더의 `preview.jpg` 를 직접 보고 말풍선 겹침, 인물 배치를 확인. 문제가 있으면 JSON 고쳐서 다시 (다시 만들 땐 state 의 episode_count 를 되돌린다).
- 스레드에 `preview.jpg` 와 각 `slide_XX.jpg`, `caption.txt` 내용을 보내고 승인 여부를 묻는다.

## 5. 게시 (2026-12-21부터 자동 업로드)
- 사용자 지시(2026-12-21): 매일 미리보기와 레퍼런스 피드백만 스레드에 올리고, 승인 없이 바로 업로드한다.
- 렌더링과 검수(겹침 확인)가 끝나면 아래 1~4를 바로 진행하고, 스레드에는 미리보기, 피드백, 게시 링크를 함께 보낸다.
- 사용자가 수정이나 삭제를 요청하면 그에 따른다.
- 사용자 승인(2026-12-28): 회차와 코드는 main 에 바로 커밋·푸시한다.

### 기존 승인 절차
- 사용자가 승인하면 (본문을 고쳐 보내면 그 본문으로 caption.txt 교체):
  1. `episodes/<폴더>/meta.yaml` 의 status 를 `승인` 으로 바꾼다.
  2. 저장소 클론(`/home/user/insta-toon`, 없으면 다시 clone)에 그 회차 폴더와 `data/state.yaml` 을 복사해 커밋·푸시한다.
  3. 푸시되면 `publish` 워크플로가 자동으로 게시한다. 1~2분 뒤 실행 로그에서 "게시 완료: <링크>" 를 확인해 스레드에 알린다.
  4. 프로젝트 폴더의 meta.yaml 도 status `게시완료` 와 url 로 갱신한다.
- 캡션에는 창작/제보 안내 문구나 DM 제보 문구를 넣지 않는다 (사용자 요청). 형식: `[시리즈 N화] 제목` + 본문 + 해시태그.
- 수정 요청이면 고쳐서 다시 보여준다. 반려면 meta.yaml status 를 "반려" 로.

## 댓글 관리 (매일)
- inbox.yml 을 입력 없이 실행 → 로그에서 새 댓글 확인 → 댓글마다 추천 답글을 스레드에 제시.
- 사용자가 승인한 답글만 inbox.yml(reply_comment, text)로 게시. 악플·스팸은 답글 없이 보고.
- DM 은 읽지 않음: 저장소가 공개라 Actions 로그도 공개되므로 비공개 대화를 남기지 않는다.
