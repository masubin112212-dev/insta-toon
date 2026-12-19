"""인스타그램이 가져갈 수 있도록 게시할 이미지를 공개 URL 에 올린다."""
from __future__ import annotations

import base64
import os
from pathlib import Path

import requests


def upload_public(path: Path, key: str, provider: str) -> str:
    if provider == "fal":
        from . import images
        return images.upload(path)
    if provider == "repo":  # 이 저장소가 공개일 때: 커밋된 파일의 raw URL 을 그대로 사용
        repo, sha = os.environ["GITHUB_REPOSITORY"], os.environ.get("GITHUB_SHA", "main")
        return f"https://raw.githubusercontent.com/{repo}/{sha}/episodes/{key}"
    if provider == "github":
        return _github(path, key)
    raise SystemExit(f"알 수 없는 hosting: {provider}")


def _github(path: Path, key: str) -> str:
    """공개 저장소(IMAGES_REPO)에 파일을 커밋하고 raw URL 을 돌려준다.
    이 저장소에는 게시 직전의 슬라이드만 올라가므로 공개돼도 괜찮은 이미지뿐이다."""
    repo, token = os.environ["IMAGES_REPO"], os.environ["IMAGES_REPO_TOKEN"]
    api = f"https://api.github.com/repos/{repo}/contents/{key}"
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    body = {"message": f"add {key}", "content": base64.b64encode(path.read_bytes()).decode()}
    existing = requests.get(api, headers=h, timeout=30)
    if existing.status_code == 200:
        body["sha"] = existing.json()["sha"]
    r = requests.put(api, headers=h, json=body, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"이미지 저장소 업로드 실패 {r.status_code}: {r.text[:300]}")
    return f"https://raw.githubusercontent.com/{repo}/main/{key}"
