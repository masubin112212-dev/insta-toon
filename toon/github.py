"""GitHub 이슈로 검수 요청을 주고받는다 (Actions 의 GITHUB_TOKEN 사용)."""
from __future__ import annotations

import requests

from .config import env

API = "https://api.github.com"


def _h() -> dict:
    return {"Authorization": f"Bearer {env('GITHUB_TOKEN')}",
            "Accept": "application/vnd.github+json"}


def _repo() -> str:
    return env("GITHUB_REPOSITORY")


def ensure_labels() -> None:
    labels = {"검수대기": "fbca04", "승인": "0e8a16", "바로게시": "d93f0b", "게시완료": "5319e7", "레퍼런스": "1d76db"}
    for name, color in labels.items():
        requests.post(f"{API}/repos/{_repo()}/labels", headers=_h(),
                      json={"name": name, "color": color}, timeout=30)  # 이미 있으면 422, 무시


def create_issue(title: str, body: str, labels: list[str]) -> int:
    r = requests.post(f"{API}/repos/{_repo()}/issues", headers=_h(),
                      json={"title": title, "body": body, "labels": labels}, timeout=30)
    r.raise_for_status()
    return r.json()["number"]


def issues_with_label(label: str) -> list[dict]:
    r = requests.get(f"{API}/repos/{_repo()}/issues", headers=_h(),
                     params={"labels": label, "state": "open", "direction": "asc", "per_page": 50}, timeout=30)
    r.raise_for_status()
    return [i for i in r.json() if "pull_request" not in i]


def get_issue(number: int) -> dict:
    r = requests.get(f"{API}/repos/{_repo()}/issues/{number}", headers=_h(), timeout=30)
    r.raise_for_status()
    return r.json()


def comment(number: int, body: str) -> None:
    requests.post(f"{API}/repos/{_repo()}/issues/{number}/comments", headers=_h(),
                  json={"body": body}, timeout=30).raise_for_status()


def close(number: int, add_label: str | None = None) -> None:
    if add_label:
        requests.post(f"{API}/repos/{_repo()}/issues/{number}/labels", headers=_h(),
                      json={"labels": [add_label]}, timeout=30)
    requests.patch(f"{API}/repos/{_repo()}/issues/{number}", headers=_h(),
                   json={"state": "closed"}, timeout=30).raise_for_status()


def image_url(path: str, sha: str) -> str:
    """비공개 저장소에서도 로그인한 본인에게 보이는 이미지 링크."""
    return f"https://github.com/{_repo()}/blob/{sha}/{path}?raw=true"
