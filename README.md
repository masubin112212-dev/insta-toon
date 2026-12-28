# 남의 인생 썰 — 인스타 썰툰 자동화

매일 아침 Claude 가 썰툰 한 편(대본 + 코드로 그린 그림)을 만들어 프로젝트 스레드로 보내고,
스레드에서 "승인"하면 이 저장소의 `publish` 워크플로가 인스타그램에 캐러셀로 올립니다.
그림은 코드(`toon/figure.py` 인물, `toon/scenes.py` 배경)로 그리므로 외부 그림 API 가 필요 없습니다.

## 하루 흐름

| 시간 (KST) | 무엇이 일어나나 | 내가 할 일 |
| --- | --- | --- |
| 08:47 | Claude 가 `docs/DAILY.md` 절차대로 한 편을 만들어 스레드에 미리보기·본문 전송 | 확인 |
| 아무 때나 | | "승인" 또는 수정 요청 |
| 승인 직후 | Claude 가 이 저장소에 회차를 올리고 `publish` 워크플로 실행 → 인스타 게시 | 없음 |

필요한 Secrets: `IG_ACCESS_TOKEN`, `IG_USER_ID` 두 개뿐입니다 (저장소가 공개라 이미지는 raw 주소로 게시).

아래는 처음 만든 AI 그림 모드(Gemini/Cloudflare/fal)의 설정 방법으로, 지금은 예비용입니다.

## 처음 한 번 준비하기 (약 1시간)

### 1. 새 인스타그램 계정
1. 인스타그램 웹/앱에서 프로필 → 계정 전환 → **계정 추가 → 새 계정 만들기**. 지금 계정과 다른 이메일을 쓰세요.
2. 새 계정 설정 → 계정 유형 → **프로페셔널(크리에이터) 계정으로 전환**. 카테고리는 '디지털 크리에이터'나 '아티스트'.
3. 프로필 소개에 "AI로 그리는 제보 썰툰"처럼 AI 제작임을 적어두세요.

### 2. Meta 개발자 앱 (Instagram API, Instagram 로그인 방식)
1. https://developers.facebook.com 에서 앱 만들기 → 사용 사례에서 Instagram 콘텐츠 관리(Instagram API)를 고릅니다.
2. "Instagram 로그인을 통한 API 설정" 화면에서 권한 `instagram_business_basic`, `instagram_business_content_publish` 를 추가합니다.
3. 앱 역할 → Instagram 테스터에 새 계정을 추가하고, 인스타 앱 설정 → 웹사이트 권한 → 테스터 초대에서 수락합니다.
4. 같은 화면의 "액세스 토큰 생성"으로 새 계정을 연결하면 **장기 토큰(60일)** 과 **Instagram 사용자 ID** 가 나옵니다.
   본인 계정에만 올리는 용도라 앱 검수 없이 개발 모드로 쓸 수 있습니다.

### 3. 무료 API 키 (카드 등록 없이)
- **Gemini** (대본·품질 체크): https://aistudio.google.com/apikey 에서 키 발급. 무료 등급은 입력 내용이 Google 제품 개선에 쓰일 수 있어요.
- **Cloudflare Workers AI** (그림): Cloudflare 무료 가입 → 대시보드 오른쪽의 Account ID 복사 →
  My Profile → API Tokens → Create Token → "Workers AI" 템플릿으로 토큰 생성. 하루 10,000 뉴런 무료(약 40장)이며 매일 09:00(KST) 초기화돼요.

### 4. GitHub 저장소 2개
1. 이 폴더를 **비공개** 저장소(`insta-toon`)로 올립니다.
2. 게시용 이미지를 둘 **공개** 저장소(예: `insta-toon-images`)를 하나 더 만들고 README 하나로 초기화합니다.
   인스타그램이 이미지를 가져가려면 공개 URL이 필요해서예요. 여기엔 게시 직전의 슬라이드만 올라갑니다.
3. GitHub → Settings → Developer settings → Fine-grained tokens 에서 공개 저장소 하나에만 Contents 읽기/쓰기 권한을 준 토큰을 만듭니다.
4. 비공개 저장소의 Settings → Secrets and variables → Actions 에 등록:

| 종류 | 이름 | 값 |
| --- | --- | --- |
| Secret | `GEMINI_API_KEY` | Gemini 키 |
| Secret | `CF_ACCOUNT_ID` | Cloudflare Account ID |
| Secret | `CF_API_TOKEN` | Cloudflare Workers AI 토큰 |
| Secret | `IG_ACCESS_TOKEN` | 인스타 장기 토큰 |
| Secret | `IG_USER_ID` | 인스타 사용자 ID |
| Secret | `IMAGES_REPO_TOKEN` | 3번에서 만든 토큰 |
| Variable | `IMAGES_REPO` | 공개 저장소 이름, 예: `내아이디/insta-toon-images` |
| Secret (선택) | `SECRETS_PAT` | 인스타 토큰을 매주 자동 교체하려면 |

### 나중에 유료로 올리고 싶을 때
`config/channel.yaml` 에서 `llm_provider: "claude"`, `image_provider: "fal"` 로 바꾸고 `ANTHROPIC_API_KEY`, `FAL_KEY` 를 등록하면 됩니다.
대본은 Claude Opus 5.5, 그림은 FLUX.2 [pro] 로 바뀌어 품질과 캐릭터 일관성이 올라가요 (월 약 $35~55).

### 5. 캐릭터 얼굴 정하기
1. Actions → `make-refs` → Run workflow. 캐릭터마다 후보 4장이 담긴 **[레퍼런스] 이슈**가 열립니다.
2. 댓글로 `/pick seoa 2` 처럼 고르세요. 다 별로면 `/redo seoa`.
3. 모든 캐릭터가 정해지면 다음 날 09:00부터 자동 생성이 시작됩니다. 바로 보고 싶으면 `generate` 를 수동 실행하세요.

## 제보 넣기
`submissions/<시리즈 id>/아무이름.md` 로 넣어두면 다음 회차에 우선 쓰입니다. 실명·학교·회사·동네는 지우고 넣으세요.
제보가 없으면 Claude가 창작하고, 캡션과 표지에 '창작 썰'로 표시합니다.

## 바꾸고 싶을 때
- 시리즈 추가·끄기, 그림체, 컷 수: `config/channel.yaml`
- 캐릭터 외형·성격: `config/characters.yaml` (외형을 바꾸면 `make-refs` 로 다시 고르기)
- 게시 시각: `.github/workflows/publish.yml` 의 cron (UTC 기준, `0 11 * * *` = KST 20:00)

## 비용
- 기본(무료) 구성: $0. Gemini 무료 등급, Cloudflare Workers AI 무료 한도(하루 약 40장 중 16장 사용), GitHub Actions 무료 한도, Instagram API.
- 무료 한도를 넘으면 그날 생성이 실패하고 다음 날 다시 시도돼요. 과금되지는 않습니다.
