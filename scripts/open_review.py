"""방금 만든 에피소드로 검수 이슈를 연다. (커밋·푸시 후 실행)"""
from __future__ import annotations

import os

import _common  # noqa: F401

from toon import config, github


def main() -> None:
    name = (config.EPISODES_DIR / ".last").read_text(encoding="utf-8").strip()
    folder = config.EPISODES_DIR / name
    meta = config.load_yaml(folder / "meta.yaml")
    caption = (folder / "caption.txt").read_text(encoding="utf-8")
    sha = os.environ.get("GITHUB_SHA_AFTER") or os.environ["GITHUB_SHA"]
    imgs = "\n".join(f"![{s}]({github.image_url(f'episodes/{name}/{s}', sha)})" for s in meta["slides"])
    qa_lines = "\n".join(f"- {q}" for q in meta.get("qa", []))
    body = f"""<!-- episode: {name} -->
## {meta['series_title']} {meta['episode']}화: {meta['title']}

**검수 방법**
- 괜찮으면 라벨 `승인` 을 붙이세요. 오늘 저녁 8시(KST)에 자동 게시됩니다.
- 지금 바로 올리려면 라벨 `바로게시` 를 붙이세요.
- 마음에 안 들면 이슈를 닫으면 됩니다. (게시되지 않음)

### 슬라이드
{imgs}

### 캡션
```
{caption}
```

### 자동 품질 점수
{qa_lines}
"""
    github.ensure_labels()
    n = github.create_issue(f"[검수] {meta['series_title']} {meta['episode']}화 - {meta['title']}", body, ["검수대기"])
    print(f"검수 이슈 #{n} 생성")


if __name__ == "__main__":
    main()
