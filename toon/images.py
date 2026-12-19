"""FLUX.2 로 컷 이미지를 만든다. Cloudflare Workers AI(무료) 또는 fal.ai(유료)."""
from __future__ import annotations

import base64
import io
import os
from pathlib import Path

import requests
from PIL import Image

PANEL_SIZE = {"width": 1088, "height": 1360}  # 4:5, 16의 배수. 조판 때 1080x1350 으로 줄인다.
_upload_cache: dict[str, str] = {}


def upload(path: Path) -> str:
    """로컬 파일을 fal 스토리지에 올리고 공개 URL을 돌려준다."""
    import fal_client
    key = str(path.resolve())
    if key not in _upload_cache:
        _upload_cache[key] = fal_client.upload_file(path)
    return _upload_cache[key]


def _download(url: str) -> Image.Image:
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def generate(prompt: str, ref_paths: list[Path], models: dict, seed: int | None = None,
             size: dict | None = None) -> Image.Image:
    size = size or PANEL_SIZE
    if models.get("image_provider", "cloudflare") == "cloudflare":
        return _cloudflare(prompt, ref_paths, models, seed, size)
    return _fal(prompt, ref_paths, models, seed, size)


def _small_png(path: Path, max_side: int = 496) -> bytes:
    """Workers AI 는 입력 이미지가 512x512 보다 작아야 한다."""
    im = Image.open(path).convert("RGB")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def _cloudflare(prompt, ref_paths, models, seed, size) -> Image.Image:
    account, token = os.environ["CF_ACCOUNT_ID"], os.environ["CF_API_TOKEN"]
    model = models.get("cloudflare_image", "@cf/black-forest-labs/flux-2-klein-4b")
    fields = {"prompt": (None, prompt), "width": (None, str(size["width"])),
              "height": (None, str(size["height"]))}
    if seed is not None:
        fields["seed"] = (None, str(seed))
    for i, p in enumerate(ref_paths[:4]):
        fields[f"input_image_{i}"] = (f"ref{i}.png", _small_png(p), "image/png")
    r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}",
                      headers={"Authorization": f"Bearer {token}"}, files=fields, timeout=180)
    if r.headers.get("content-type", "").startswith("image/"):
        return Image.open(io.BytesIO(r.content)).convert("RGB")
    data = r.json()
    if r.status_code >= 400 or not data.get("success", True):
        raise RuntimeError(f"Workers AI 오류 {r.status_code}: {data.get('errors') or data}")
    b64 = (data.get("result") or data).get("image")
    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")


def _fal(prompt, ref_paths, models, seed, size) -> Image.Image:
    import fal_client
    args = {"prompt": prompt, "image_size": size, "output_format": "jpeg"}
    if seed is not None:
        args["seed"] = seed
    if ref_paths:
        args["image_urls"] = [upload(p) for p in ref_paths]
        app = models["image_edit"]
    else:
        app = models["image_t2i"]
    result = fal_client.subscribe(app, arguments=args)
    return _download(result["images"][0]["url"])


def panel_prompt(style: str, scene: str, cast: list[tuple[str, dict]]) -> str:
    if cast:
        who = "; ".join(
            f"character {i + 1} is exactly the person in image {i} ({c['look']})"
            for i, (_, c) in enumerate(cast)
        )
        keep = "Keep each character's face, hairstyle, outfit and colors identical to the references."
    else:
        who, keep = "", ""
    return f"{style} Scene: {scene}. {who}. {keep} Single panel, no text."


def reference_sheet_prompt(style: str, char: dict) -> str:
    return (
        f"{style} Character reference sheet of one character: {char['look']}. "
        "Full body front view standing in a neutral pose, centered, plain white background, "
        "no other characters, no text."
    )
