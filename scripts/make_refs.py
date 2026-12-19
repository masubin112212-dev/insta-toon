"""캐릭터 레퍼런스 후보 이미지를 만들고, (--open-issue) 고르는 이슈를 연다."""
from __future__ import annotations

import argparse
import os

import _common  # noqa: F401

from toon import config, github, images, layout


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", default="", help="쉼표로 구분한 캐릭터 id. 비우면 ref 없는 캐릭터 전부")
    ap.add_argument("-n", type=int, default=4, help="캐릭터당 후보 수")
    ap.add_argument("--open-issue", action="store_true")
    args = ap.parse_args()

    ch, chars = config.channel(), config.characters()
    targets = [c.strip() for c in args.chars.split(",") if c.strip()] or \
              [cid for cid, c in chars.items() if not c.get("ref")]
    listing = config.REFS_DIR / ".last_batch"

    if args.open_issue:
        targets = listing.read_text(encoding="utf-8").split()
        sha = os.environ["GITHUB_SHA_AFTER"]
        parts = []
        for cid in targets:
            files = sorted((config.REFS_DIR / cid).glob("cand_*.jpg"))
            imgs = " ".join(f"<img src=\"{github.image_url(f'refs/{cid}/{f.name}', sha)}\" width=\"200\" alt=\"{f.stem}\">"
                            for f in files)
            parts.append(f"### `{cid}` {chars[cid]['name']}\n{imgs}\n후보 번호: " +
                         ", ".join(f.stem.split('_')[1] for f in files))
        body = ("캐릭터마다 마음에 드는 후보를 골라 이 이슈에 댓글로 남겨주세요. 한 줄에 하나씩:\n\n"
                "```\n/pick seoa 2\n/pick seoa_mom 1\n```\n\n전부 별로면 `/redo seoa` 라고 쓰면 다시 만듭니다.\n\n"
                + "\n\n".join(parts))
        github.ensure_labels()
        n = github.create_issue("[레퍼런스] 캐릭터 얼굴 고르기", body, ["레퍼런스"])
        print(f"레퍼런스 이슈 #{n}")
        return

    for cid in targets:
        folder = config.REFS_DIR / cid
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("cand_*.jpg"):
            old.unlink()
        prompt = images.reference_sheet_prompt(ch["style"].replace(
            "Leave the top 25% of the frame as plain empty background.", ""), chars[cid])
        for i in range(1, args.n + 1):
            img = images.generate(prompt, [], ch["models"], size={"width": 768, "height": 1024})
            layout.save_jpeg(img, folder / f"cand_{i}.jpg")
            print(f"{cid} 후보 {i}")
    listing.write_text("\n".join(targets), encoding="utf-8")


if __name__ == "__main__":
    main()
