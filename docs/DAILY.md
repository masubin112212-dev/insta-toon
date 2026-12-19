# 매일 썰툰 제작 절차 (Claude 스레드용)

매일 아침 예약 작업이 이 절차를 실행합니다. 그림은 `toon/drawn.py` 가 코드로 그리며 외부 API 를 쓰지 않습니다.

## 1. 회차 정하기
- `data/state.yaml` 의 `next_series_index` 로 `config/channel.yaml` 의 enabled 시리즈를 순서대로 돌린다.
- `submissions/<시리즈 id>/*.md` 에 제보가 있으면 가장 오래된 것을 각색하고 `source: "submission"`, 다 쓴 제보는 `submissions/used/` 로 옮긴다.
- `data/state.yaml` 의 `titles` 와 `episodes/*/script.json` 을 읽어 이전 회차와 이어지게(연재물이면 다음 화) 쓴다.

## 2. 대본 JSON 쓰기 → `drafts/<시리즈>-<회차3자리>.json`
```json
{
  "series_id": "ex_iljin", "title": "20자 이내", "hook": "25자 이내", "source": "original",
  "cover_panel": 1,
  "panels": [
    {"background": "classroom",
     "cast": [{"id": "doyun_teen", "expression": "smirk", "pose": "point", "view": "front", "x": 0.7, "flip": true}],
     "lines": [{"speaker": "narration", "text": "..."}, {"speaker": "doyun_teen", "text": "..."}]}
  ],
  "caption": "3~5문장, 마지막 줄은 저장·공유 유도", "hashtags": ["#썰툰", "..."]
}
```
- 컷 4~8개. 컷당 인물 0~2명, 대사·내레이션 0~3개, 한 줄 40자 이내(짧을수록 좋음).
- 2명일 때 x 는 0.3 / 0.7, 오른쪽 인물은 `flip: true` 로 왼쪽을 보게. 옆모습(`view: side`)은 서로 마주 볼 때.
- 확대 컷은 `"scale": 1.5`, 1명만.
- 사용 가능 값 (`toon/drawn.py`):
  - 캐릭터: doyun_teen, doyun_adult, seoa, seoa_mom, minjun_teen, minjun_adult, classmate_boy, classmate_girl, teacher, academy_kid
  - 표정: neutral, smile, smirk, angry, sad, shocked, tired, cry
  - 포즈: stand, point, shrug, arms_crossed, sit, desk, phone
  - 배경: classroom, hallway, office, academy_room, academy_night, store, home, plain
- 새 조연이 필요하면 `CHARACTERS` 에 추가해도 된다 (기존 머리 스타일: two_block, short, bob, bob_boy, wavy, buzz, ponytail).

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

## 5. 승인 후 게시
- 사용자가 승인하면 (본문을 고쳐 보내면 그 본문으로 caption.txt 교체):
  1. `episodes/<폴더>/meta.yaml` 의 status 를 `승인` 으로 바꾼다.
  2. 저장소 클론(`/home/user/insta-toon`, 없으면 다시 clone)에 그 회차 폴더와 `data/state.yaml` 을 복사해 커밋·푸시한다.
  3. 푸시되면 `publish` 워크플로가 자동으로 게시한다. 1~2분 뒤 실행 로그에서 "게시 완료: <링크>" 를 확인해 스레드에 알린다.
  4. 프로젝트 폴더의 meta.yaml 도 status `게시완료` 와 url 로 갱신한다.
- 캡션에는 창작/제보 안내 문구나 DM 제보 문구를 넣지 않는다 (사용자 요청). 형식: `[시리즈 N화] 제목` + 본문 + 해시태그.
- 수정 요청이면 고쳐서 다시 보여준다. 반려면 meta.yaml status 를 "반려" 로.
