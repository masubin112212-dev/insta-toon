"""게시물 댓글을 읽거나, 사용자가 승인한 답글을 단다. (댓글은 인스타에서 원래 공개된 내용)
DM 은 비공개 내용이라 공개 저장소 로그에 남기지 않도록 다루지 않는다.

  python scripts/inbox.py                                   # 댓글 읽기
  python scripts/inbox.py --reply-comment ID --text "..."   # 댓글에 답글
"""
from __future__ import annotations

import argparse

import _common  # noqa: F401

from toon import instagram
from toon.config import env


def read_comments() -> None:
    uid = env("IG_USER_ID")
    media = instagram._call("GET", f"{uid}/media", fields="id,permalink,caption,comments_count", limit=25)
    total = 0
    for m in media.get("data", []):
        title = (m.get("caption") or "").split("\n")[0][:60]
        res = instagram._call("GET", f"{m['id']}/comments",
                              fields="id,text,username,timestamp,replies{text,username}", limit=50)
        for c in res.get("data", []):
            total += 1
            replied = [r for r in (c.get("replies") or {}).get("data", []) if r.get("username") == "nameui_ssul"]
            print(f"- [{title}] {c.get('timestamp')} @{c.get('username')}: {c.get('text')}"
                  f"  (id={c['id']}{', 답글 있음' if replied else ''})")
    print(f"댓글 총 {total}개")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reply-comment")
    ap.add_argument("--text", default="")
    a = ap.parse_args()
    if a.reply_comment:
        if not a.text.strip():
            raise SystemExit("답글 내용이 비어 있어요")
        r = instagram._call("POST", f"{a.reply_comment}/replies", message=a.text)
        print("답글 완료:", r.get("id"))
    else:
        read_comments()


if __name__ == "__main__":
    main()
