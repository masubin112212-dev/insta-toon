"""최근 게시물의 성과(도달, 저장, 공유, 좋아요, 댓글)를 모아 data/insights/<날짜>.json 에 저장한다."""
from __future__ import annotations

import datetime as dt
import json

import _common  # noqa: F401

from toon import config, instagram
from toon.config import env

METRICS = ["reach", "views", "saved", "shares", "likes", "comments", "total_interactions"]


def main() -> None:
    uid = env("IG_USER_ID")
    media = instagram._call("GET", f"{uid}/media", fields="id,caption,permalink,timestamp,media_type,like_count,comments_count", limit=25)
    rows = []
    for m in media.get("data", []):
        row = {"id": m["id"], "permalink": m.get("permalink"), "timestamp": m.get("timestamp"),
               "title": (m.get("caption") or "").split("\n")[0][:80],
               "like_count": m.get("like_count"), "comments_count": m.get("comments_count")}
        for metric in METRICS:  # 지원 안 되는 지표가 섞여도 나머지는 받도록 하나씩 요청
            try:
                r = instagram._call("GET", f"{m['id']}/insights", metric=metric)
                row[metric] = r["data"][0]["values"][0]["value"] if r.get("data") else None
            except Exception as e:  # noqa: BLE001
                row[metric] = None
                row.setdefault("errors", []).append(f"{metric}: {str(e)[:120]}")
        try:
            prof = instagram._call("GET", uid, fields="followers_count,media_count")
        except Exception:  # noqa: BLE001
            prof = {}
        rows.append(row)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d")
    out = config.ROOT / "data" / "insights" / f"{today}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"date": today, "profile": prof if rows else {}, "media": rows},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    for r in rows:
        print(r["title"], {k: r.get(k) for k in METRICS + ["like_count", "comments_count"]})


if __name__ == "__main__":
    main()
