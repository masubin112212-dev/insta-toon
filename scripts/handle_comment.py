"""이슈 댓글 명령 처리: /pick <캐릭터> <번호>, /redo <캐릭터>."""
from __future__ import annotations

import os
import re
import shutil

import _common  # noqa: F401

from toon import config, github


def main() -> None:
    body = os.environ.get("COMMENT_BODY", "")
    issue = int(os.environ["ISSUE_NUMBER"])
    chars = config.characters()
    done, redo = [], []
    for cid, num in re.findall(r"^/pick\s+(\S+)\s+(\d+)", body, re.M):
        src = config.REFS_DIR / cid / f"cand_{num}.jpg"
        if cid not in chars or not src.exists():
            github.comment(issue, f"`{cid}` 후보 {num} 을 찾지 못했어요.")
            continue
        dst = config.REFS_DIR / cid / "ref.jpg"
        shutil.copy(src, dst)
        chars[cid]["ref"] = f"refs/{cid}/ref.jpg"
        done.append(f"{cid} → {num}번")
    redo = [c for c in re.findall(r"^/redo\s+(\S+)", body, re.M) if c in chars]
    if done:
        config.save_yaml(config.CONFIG_DIR / "characters.yaml", chars)
        github.comment(issue, "레퍼런스 확정: " + ", ".join(done))
    if redo:
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"redo={','.join(redo)}\n")
        github.comment(issue, "다시 만듭니다: " + ", ".join(redo) + " (새 이슈가 열려요)")
    missing = [cid for cid, c in chars.items() if not c.get("ref")]
    if done and not missing:
        github.comment(issue, "모든 캐릭터가 준비됐어요. 내일 아침부터 자동 생성이 시작됩니다.")
        github.close(issue)


if __name__ == "__main__":
    main()
