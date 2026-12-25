"""승인된 에피소드를 인스타그램에 게시한다."""
from __future__ import annotations

import argparse
import re

import _common  # noqa: F401

from toon import config, github, hosting, instagram


def episode_of(issue: dict) -> str | None:
    m = re.search(r"<!-- episode: (\S+) -->", issue.get("body") or "")
    return m.group(1) if m else None


def publish_episode(name: str) -> str:
    folder = config.EPISODES_DIR / name
    meta = config.load_yaml(folder / "meta.yaml")
    caption = (folder / "caption.txt").read_text(encoding="utf-8")
    existing = instagram.find_recent_by_caption(caption, tries=1)  # 이미 올라간 회차면 다시 올리지 않는다
    if existing:
        print(f"이미 게시된 회차라 건너뜁니다: {existing}")
        link = existing
    else:
        provider = config.channel().get("hosting", "github")
        urls = [hosting.upload_public(folder / s, f"{name}/{s}", provider) for s in meta["slides"]]
        link = instagram.publish_carousel(urls, caption)
    meta["status"] = "게시완료"
    meta["url"] = link
    config.save_yaml(folder / "meta.yaml", meta)
    st = config.state()
    st.setdefault("published", []).append({"episode": name, "url": link})
    config.save_state(st)
    print(f"게시 완료: {link}")
    return link


def publish_issue(issue: dict) -> None:
    name = episode_of(issue)
    if not name:
        print(f"#{issue['number']}: 에피소드 정보 없음, 건너뜀")
        return
    folder = config.EPISODES_DIR / name
    meta = config.load_yaml(folder / "meta.yaml")
    caption = (folder / "caption.txt").read_text(encoding="utf-8")
    existing = instagram.find_recent_by_caption(caption, tries=1)  # 이미 올라간 회차면 다시 올리지 않는다
    if existing:
        print(f"이미 게시된 회차라 건너뜁니다: {existing}")
        link = existing
    else:
        provider = config.channel().get("hosting", "github")
        urls = [hosting.upload_public(folder / s, f"{name}/{s}", provider) for s in meta["slides"]]
        link = instagram.publish_carousel(urls, caption)
    github.comment(issue["number"], f"게시 완료: {link}")
    github.close(issue["number"], "게시완료")
    st = config.state()
    st.setdefault("published", []).append({"episode": name, "url": link})
    config.save_state(st)
    print(f"#{issue['number']} 게시: {link}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue", type=int, help="이 이슈를 바로 게시")
    ap.add_argument("--max", type=int, default=1, help="한 번에 게시할 최대 편수")
    ap.add_argument("--episode", help="episodes/ 아래 폴더 이름을 바로 게시")
    ap.add_argument("--approved", action="store_true", help="meta.yaml status 가 '승인'인 회차를 모두 게시")
    args = ap.parse_args()
    if args.approved:
        names = sorted(p.parent.name for p in config.EPISODES_DIR.glob("*/meta.yaml")
                       if config.load_yaml(p).get("status") == "승인")
        if not names:
            print("승인된 회차가 없습니다.")
        for n in names:
            publish_episode(n)
        return
    if args.episode:
        publish_episode(args.episode)
        return
    if args.issue:
        issue = github.get_issue(args.issue)
        labels = {l["name"] for l in issue["labels"]}
        if issue["state"] != "open" or not labels & {"승인", "바로게시"}:
            raise SystemExit("열린 이슈에 '승인' 또는 '바로게시' 라벨이 있어야 게시합니다.")
        publish_issue(issue)
        return
    approved = github.issues_with_label("승인")
    if not approved:
        print("승인된 에피소드가 없습니다.")
        return
    for issue in approved[: args.max]:
        publish_issue(issue)


if __name__ == "__main__":
    main()
