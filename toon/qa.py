"""비전 모델로 후보 컷 중 캐릭터가 가장 일관된 것을 고른다."""
from __future__ import annotations

from pathlib import Path

from PIL import Image
from pydantic import BaseModel, Field


class Verdict(BaseModel):
    best_index: int = Field(description="가장 좋은 후보의 번호 (0부터)")
    score: int = Field(description="고른 후보의 점수 1~10. 캐릭터 일치, 손·얼굴 깨짐, 글자 유무, 장면 일치 종합")
    problems: str = Field(description="고른 후보에 남은 문제 한 줄, 없으면 빈 문자열")


def pick_best(llm, scene: str, refs: list[Path], candidates: list[Image.Image]) -> Verdict:
    if len(candidates) == 1:
        return Verdict(best_index=0, score=7, problems="")
    parts: list = []
    for i, p in enumerate(refs):
        parts += [f"레퍼런스 {i + 1}:", Image.open(p).convert("RGB")]
    for i, c in enumerate(candidates):
        parts += [f"후보 {i}:", c]
    parts.append(
        f"웹툰 컷 후보를 평가하라. 의도한 장면: {scene}\n"
        "기준: 레퍼런스 캐릭터와 얼굴·머리·옷·색이 같은가, 손가락·얼굴이 깨지지 않았는가, "
        "이미지 안에 글자가 없는가, 상단 25%가 비어 말풍선을 넣을 수 있는가."
    )
    try:
        v = llm.parse("", parts, Verdict, effort="low")
    except Exception as e:  # QA 실패로 회차 전체를 버리지 않는다
        return Verdict(best_index=0, score=5, problems=f"QA 실패: {e}"[:200])
    if not (0 <= v.best_index < len(candidates)):
        return Verdict(best_index=0, score=5, problems="QA 응답 범위 오류")
    return v
