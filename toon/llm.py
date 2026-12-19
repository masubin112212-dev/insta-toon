"""텍스트·비전 모델 공통 래퍼. 무료(Gemini) / 유료(Claude) 를 설정으로 고른다."""
from __future__ import annotations

import base64
import io
from typing import TypeVar

from PIL import Image
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def _jpeg(img: Image.Image, max_side: int = 768) -> bytes:
    im = img.convert("RGB").copy()
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return buf.getvalue()


class LLM:
    def __init__(self, models: dict):
        self.provider = models.get("llm_provider", "gemini")
        if self.provider == "gemini":
            from google import genai
            self.client = genai.Client()  # GEMINI_API_KEY 환경 변수 사용
            self.model = models.get("gemini", "gemini-2.5-flash")
        elif self.provider == "claude":
            import anthropic
            self.client = anthropic.Anthropic()
            self.model = models.get("claude", "claude-opus-5-5")
        else:
            raise SystemExit(f"알 수 없는 llm_provider: {self.provider}")

    def parse(self, system: str, parts: list, schema: type[T], effort: str = "medium") -> T:
        """parts: 문자열과 PIL 이미지를 순서대로 섞은 리스트."""
        if self.provider == "gemini":
            return self._gemini(system, parts, schema)
        return self._claude(system, parts, schema, effort)

    def _gemini(self, system: str, parts: list, schema: type[T]) -> T:
        from google.genai import types
        contents = [types.Part.from_bytes(data=_jpeg(p), mime_type="image/jpeg")
                    if isinstance(p, Image.Image) else p for p in parts]
        resp = self.client.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system or None,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
        if resp.parsed is not None:
            return resp.parsed
        return schema.model_validate_json(resp.text)

    def _claude(self, system: str, parts: list, schema: type[T], effort: str) -> T:
        content = []
        for p in parts:
            if isinstance(p, Image.Image):
                content.append({"type": "image", "source": {
                    "type": "base64", "media_type": "image/jpeg",
                    "data": base64.b64encode(_jpeg(p)).decode()}})
            else:
                content.append({"type": "text", "text": p})
        response = self.client.beta.messages.parse(
            model=self.model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": effort},
            system=system,
            messages=[{"role": "user", "content": content}],
            output_format=schema,
        )
        if response.stop_reason == "refusal":
            raise RuntimeError("Claude 가 요청을 거절했습니다. 제보 내용을 확인하세요.")
        if response.parsed_output is None:
            raise RuntimeError(f"응답 파싱 실패 (stop_reason={response.stop_reason})")
        return response.parsed_output
