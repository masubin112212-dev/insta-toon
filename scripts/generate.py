"""에피소드 1편 생성: 대본 → 컷 이미지 → QA → 조판. 결과는 episodes/<id>/ 에 저장."""
from __future__ import annotations

import argparse
import datetime as dt
import shutil

import _common  # noqa: F401

from toon import config, images, layout, qa, story
from toon.llm import LLM


def pick_series(ch: dict, chars: dict, st: dict, wanted: str | None) -> dict:
    series = [s for s in ch["series"] if s.get("enabled", True)]
    if wanted:
        series = [s for s in series if s["id"] == wanted]
    ready = [s for s in series if all(chars[c].get("ref") for c in s["characters"])]
    if not ready:
        raise SystemExit("레퍼런스 이미지가 준비된 시리즈가 없습니다. 먼저 'make-refs' 워크플로를 실행하세요.")
    idx = st.get("next_series_index", 0) % len(ready)
    st["next_series_index"] = idx + 1
    return ready[idx]


def take_submission(series_id: str) -> tuple[str | None, str | None]:
    folder = config.SUBMISSIONS_DIR / series_id
    files = sorted(folder.glob("*.md")) if folder.exists() else []
    if not files:
        return None, None
    f = files[0]
    return f.read_text(encoding="utf-8"), str(f)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--series", help="특정 시리즈 id 만 생성")
    ap.add_argument("--dry-run", action="store_true", help="이미지 생성 없이 대본만")
    args = ap.parse_args()

    ch, chars, st = config.channel(), config.characters(), config.state()
    llm = LLM(ch["models"])
    series = pick_series(ch, chars, st, args.series)
    submission, sub_path = take_submission(series["id"])

    titles = st.setdefault("titles", {}).setdefault(series["id"], [])
    ep = story.write_episode(llm, series, chars, submission, titles,
                             ch["schedule"]["panels_min"], ch["schedule"]["panels_max"])
    ep_no = st.setdefault("episode_count", {}).get(series["id"], 0) + 1
    print(f"[대본] {series['title']} {ep_no}화: {ep.title} ({len(ep.panels)}컷, {ep.source})")

    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y%m%d-%H%M")
    out = config.EPISODES_DIR / f"{stamp}-{series['id']}-{ep_no:03d}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "script.json").write_text(ep.model_dump_json(indent=2), encoding="utf-8")
    if args.dry_run:
        print(ep.model_dump_json(indent=2))
        return

    font = config.font_path()
    n_cand = ch["schedule"]["candidates_per_panel"]
    names = {cid: chars[cid]["name"] for cid in series["characters"]}
    raw_panels, finished, qa_notes = [], [], []
    for i, p in enumerate(ep.panels, 1):
        p.characters = [c for c in p.characters if c in series["characters"]][:2]
        cast = [(cid, chars[cid]) for cid in p.characters]
        refs = [config.ROOT / chars[cid]["ref"] for cid in p.characters]
        prompt = images.panel_prompt(ch["style"], p.scene_en, cast)
        cands = [images.generate(prompt, refs, ch["models"]) for _ in range(n_cand)]
        verdict = qa.pick_best(llm, p.scene_en, refs, cands)
        best = cands[verdict.best_index]
        raw_panels.append(best)
        best.save(out / f"raw_{i:02d}.jpg", quality=90)
        qa_notes.append(f"{i}컷: {verdict.score}/10 {verdict.problems}".strip())
        print(f"[컷 {i}] 점수 {verdict.score} {verdict.problems}")
        finished.append(layout.render_panel(best, [l.model_dump() for l in p.lines],
                                            p.characters, font, names))

    slides = [layout.render_cover(raw_panels[0], series["title"], ep_no, ep.title, ep.hook,
                                  font, ep.source == "original")]
    slides += finished
    slides.append(layout.render_outro(ch["channel"], font))
    slides = slides[:10]  # 인스타 캐러셀 최대 10장
    files = []
    for i, s in enumerate(slides, 1):
        name = f"slide_{i:02d}.jpg"
        layout.save_jpeg(s, out / name)
        files.append(name)

    label = "창작 썰입니다." if ep.source == "original" else "제보를 바탕으로 각색했습니다."
    caption = (f"[{series['title']} {ep_no}화] {ep.title}\n\n{ep.caption}\n\n"
               f"※ {label} 인물·장소는 재구성했으며 AI로 그렸습니다.\n"
               f"{ch['channel']['submit_cta']}\n\n" + " ".join(ep.hashtags))
    (out / "caption.txt").write_text(caption, encoding="utf-8")
    config.save_yaml(out / "meta.yaml", {
        "series_id": series["id"], "series_title": series["title"], "episode": ep_no,
        "title": ep.title, "source": ep.source, "slides": files, "qa": qa_notes,
        "submission": sub_path,
    })

    if sub_path:
        used = config.SUBMISSIONS_DIR / "used"
        used.mkdir(exist_ok=True)
        shutil.move(sub_path, used / f"{out.name}.md")
    titles.append(ep.title)
    st["episode_count"][series["id"]] = ep_no
    config.save_state(st)
    (config.EPISODES_DIR / ".last").write_text(out.name, encoding="utf-8")
    print(f"[완료] {out}")


if __name__ == "__main__":
    main()
