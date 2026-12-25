"""Instagram Graph API (Instagram 로그인 방식) 캐러셀 게시."""
from __future__ import annotations

import time

import requests

from .config import env

BASE = "https://graph.instagram.com"


def _ver() -> str:
    return env("IG_API_VERSION", "v26.0")


def _base(token: str) -> str:
    """Instagram 로그인 토큰(IGAA...)은 graph.instagram.com,
    Facebook 로그인 토큰(EAA...)은 graph.facebook.com 을 쓴다."""
    return "https://graph.facebook.com" if token.startswith("EAA") else BASE


def _call(method: str, path: str, **params) -> dict:
    token = env("IG_ACCESS_TOKEN")
    params["access_token"] = token
    r = requests.request(method, f"{_base(token)}/{_ver()}/{path}", params=params, timeout=60)
    data = r.json()
    if r.status_code >= 400 or "error" in data:
        raise RuntimeError(f"Instagram API 오류 {r.status_code}: {data}")
    return data


def _wait_ready(container_id: str, timeout_s: int = 300) -> None:
    start = time.time()
    while time.time() - start < timeout_s:
        status = _call("GET", container_id, fields="status_code").get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"컨테이너 {container_id} 상태 {status}")
        time.sleep(5)
    raise TimeoutError(f"컨테이너 {container_id} 준비 시간 초과")


def publishing_quota() -> dict:
    ig = env("IG_USER_ID")
    return _call("GET", f"{ig}/content_publishing_limit", fields="quota_usage,config")


def publish_carousel(image_urls: list[str], caption: str) -> str:
    """이미지 2~10장 캐러셀을 게시하고 permalink 를 돌려준다."""
    if not 2 <= len(image_urls) <= 10:
        raise ValueError(f"캐러셀은 2~10장이어야 합니다 (현재 {len(image_urls)}장)")
    ig = env("IG_USER_ID")
    children = []
    for url in image_urls:
        c = _call("POST", f"{ig}/media", image_url=url, is_carousel_item="true")
        children.append(c["id"])
    for cid in children:
        _wait_ready(cid)
    carousel = _call("POST", f"{ig}/media", media_type="CAROUSEL",
                     children=",".join(children), caption=caption)
    _wait_ready(carousel["id"])
    try:
        media = _call("POST", f"{ig}/media_publish", creation_id=carousel["id"])
    except RuntimeError:
        # 2026-12-24: media_publish 가 403(code 4)을 돌려줬는데 실제로는 게시된 일이 있었다.
        # 오류를 믿고 재시도하면 중복 게시가 되므로, 최근 게시물에서 같은 캡션을 먼저 찾는다.
        found = find_recent_by_caption(caption)
        if found:
            print("media_publish 오류가 났지만 게시는 완료되어 있었습니다.")
            return found
        raise
    info = _call("GET", media["id"], fields="permalink")
    return info.get("permalink", media["id"])


def find_recent_by_caption(caption: str, limit: int = 10, tries: int = 3) -> str | None:
    """최근 게시물 중 캡션 첫 줄이 같은 게시물의 permalink. 중복 게시 방지용."""
    first = caption.strip().split("\n")[0].strip()
    ig = env("IG_USER_ID")
    for _ in range(tries):
        data = _call("GET", f"{ig}/media", fields="id,caption,permalink,timestamp", limit=limit)
        for m in data.get("data", []):
            if (m.get("caption") or "").strip().split("\n")[0].strip() == first:
                return m.get("permalink", m["id"])
        time.sleep(10)
    return None


def refresh_token(token: str) -> dict:
    r = requests.get(f"{BASE}/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": token}, timeout=60)
    data = r.json()
    if "access_token" not in data:
        raise RuntimeError(f"토큰 갱신 실패: {data}")
    return data
