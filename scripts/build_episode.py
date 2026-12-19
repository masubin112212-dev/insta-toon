"""대본 JSON 으로 코드 그림 썰툰 슬라이드를 만든다 (외부 API 없음).

사용법: python scripts/build_episode.py episode.json
결과: episodes/<날짜>-<시리즈>-<회차>/slide_XX.jpg, caption.txt, meta.yaml, script.json
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import _common  # noqa: F401
from PIL import Image

from toon import config, drawn, layout


def validate(ep: dict, series_ids: set[str]) -> None:
    assert ep["series_id"] in series_ids, f"없는 시리즈: {ep['series_id']}"
    assert 4 <= len(ep["panels"]) <= 8, "컷은 4~8개"
    for i, p in enumerate(ep["panels"], 1):
        assert p.get("background", "plain") in drawn.BACKGROUNDS, f"{i}컷 배경 오류: {p.get('background')}"
        assert len(p.get("cast", [])) <= 2, f"{i}컷 인물은 최대 2명"
        for m in p.get("cast", []):
            assert m["id"] in drawn.CHARACTERS, f"{i}컷 없는 캐릭터: {m['id']}"
            assert m.get("expression", "neutral") in drawn.EXPRESSIONS, f"{i}컷 표정 오류: {m.get('expression')}"
            assert m.get("pose", "stand") in drawn.POSES, f"{i}컷 포즈 오류: {m.get('pose')}"
            assert m.get("view", "front") in drawn.VIEWS, f"{i}컷 시점 오류: {m.get('view')}"
        for ln in p.get("lines", []):
            assert len(ln["text"]) <= 40, f"{i}컷 대사가 너무 김: {ln['text']}"


def main() -> None:
    src = sys.argv[1]
    ep = json.loads(open(src, encoding="utf-8").read())
    ch, st = config.channel(), config.state()
    series = {s["id"]: s for s in ch["series"]}
    validate(ep, set(series))
    s = series[ep["series_id"]]
    ep_no = st.setdefault("episode_count", {}).get(s["id"], 0) + 1

    font = config.font_path()
    scenes, slides = [], []
    for p in ep["panels"]:
        scene = drawn.render_scene(p.get("background", "plain"), p.get("cast", []))
        scenes.append(scene)
        slides.append(layout.render_panel(scene, p.get("lines", []), [m["id"] for m in p.get("cast", [])], font))
    cover_scene = scenes[ep.get("cover_panel", 1) - 1]
    cover = layout.render_cover(cover_scene, s["title"], ep_no, ep["title"], ep["hook"], font,
                                ep.get("source", "original") == "original", ai_art=False)
    slides = [cover] + slides + [layout.render_outro(ch["channel"], font)]

    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y%m%d")
    out = config.EPISODES_DIR / f"{stamp}-{s['id']}-{ep_no:03d}"
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for i, im in enumerate(slides[:10], 1):
        name = f"slide_{i:02d}.jpg"
        layout.save_jpeg(im, out / name)
        files.append(name)
    # 미리보기용 한 장짜리 모음 (검수용)
    thumbs = [Image.open(out / f).resize((360, 450)) for f in files]
    cols = 5
    sheet = Image.new("RGB", (cols * 360, ((len(thumbs) + cols - 1) // cols) * 450), (255, 255, 255))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * 360, (i // cols) * 450))
    sheet.save(out / "preview.jpg", quality=85)

    label = "창작 썰입니다." if ep.get("source", "original") == "original" else "제보를 바탕으로 각색했습니다."
    caption = (f"[{s['title']} {ep_no}화] {ep['title']}\n\n{ep['caption']}\n\n"
               f"※ {label} 등장인물과 장소는 재구성했어요.\n{ch['channel']['submit_cta']}\n\n"
               + " ".join(ep["hashtags"]))
    (out / "caption.txt").write_text(caption, encoding="utf-8")
    (out / "script.json").write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")
    config.save_yaml(out / "meta.yaml", {"series_id": s["id"], "series_title": s["title"], "episode": ep_no,
                                         "title": ep["title"], "source": ep.get("source", "original"),
                                         "slides": files, "status": "검수대기"})
    st["episode_count"][s["id"]] = ep_no
    st.setdefault("titles", {}).setdefault(s["id"], []).append(ep["title"])
    st["next_series_index"] = st.get("next_series_index", 0) + 1
    config.save_state(st)
    (config.EPISODES_DIR / ".last").write_text(out.name, encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
