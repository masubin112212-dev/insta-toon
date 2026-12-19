"""Claude 로 에피소드 대본(JSON)을 만든다."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Line(BaseModel):
    speaker: str = Field(description="캐릭터 id. 내레이션이면 'narration'")
    text: str = Field(description="말풍선 대사. 한 줄 30자 이내, 최대 2줄")


class Panel(BaseModel):
    scene_en: str = Field(description="이미지 모델용 영어 장면 묘사. 인물 외형은 쓰지 말고 행동·표정·배경·구도만")
    characters: list[str] = Field(description="이 컷에 나오는 캐릭터 id 목록 (0~2명)")
    lines: list[Line] = Field(description="이 컷의 대사/내레이션, 0~3개")


class Episode(BaseModel):
    title: str = Field(description="표지에 들어갈 회차 제목, 20자 이내, 궁금증을 유발")
    hook: str = Field(description="표지 부제 한 줄, 25자 이내")
    panels: list[Panel]
    caption: str = Field(description="인스타 캡션 본문. 3~5문장, 마지막에 저장/공유를 부르는 한 줄")
    hashtags: list[str] = Field(description="해시태그 8~12개, # 포함")
    source: Literal["submission", "original"]


SYSTEM = """너는 인스타그램 '썰툰' 채널의 메인 작가다.
제보받은 남의 인생 이야기를 6~8컷의 캐러셀 웹툰으로 각색한다.

원칙:
- 첫 컷에서 바로 상황에 몰입시키고, 마지막 컷은 반전·여운·웃픈 한마디로 끝낸다.
- 대사는 짧고 구어체로. 한 컷 대사 합계 60자 이내.
- 실존 인물·학교·학원·회사·지역 상호명, 연락처 등 누군지 특정할 수 있는 정보는 절대 쓰지 않는다.
- 폭력, 괴롭힘, 자해, 성적인 내용은 미화하거나 자세히 묘사하지 않는다. 미성년자는 일상적인 장면으로만 그린다.
- scene_en 에는 캐릭터의 외형(머리, 옷)을 쓰지 않는다. 외형은 레퍼런스 이미지가 정한다.
- 캐릭터는 주어진 id 만 사용한다. 엑스트라가 필요하면 characters 에 넣지 말고 scene_en 에 'a classmate' 처럼 묘사한다.
"""


def write_episode(llm, series: dict, chars: dict,
                  submission: str | None, past_titles: list[str], n_min: int, n_max: int) -> Episode:
    cast = "\n".join(
        f"- id `{cid}`: {chars[cid]['name']} / 성격: {chars[cid].get('personality', '')}"
        for cid in series["characters"]
    )
    if submission:
        source_block = f"<제보>\n{submission}\n</제보>\n이 제보를 바탕으로 각색하라. source 는 submission."
    else:
        source_block = "이번 회차는 제보가 없다. 시리즈 설정에 맞는 그럴듯한 에피소드를 창작하라. source 는 original."
    past = "\n".join(f"- {t}" for t in past_titles[-30:]) or "(없음)"

    prompt = f"""시리즈: {series['title']}
설정: {series['pitch']}
시리즈 규칙: {series.get('rules', '')}

등장 캐릭터:
{cast}

지난 회차 제목 (겹치지 않게):
{past}

{source_block}

컷 수: {n_min}~{n_max}컷."""

    episode = llm.parse(SYSTEM, [prompt], Episode, effort="medium")
    valid = set(series["characters"])
    for p in episode.panels:
        p.characters = [c for c in p.characters if c in valid][:2]
    return episode
