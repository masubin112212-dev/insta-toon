"""설정 파일과 경로."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
EPISODES_DIR = ROOT / "episodes"
REFS_DIR = ROOT / "refs"
SUBMISSIONS_DIR = ROOT / "submissions"
STATE_FILE = ROOT / "data" / "state.yaml"


def load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def save_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, allow_unicode=True, sort_keys=False)


def channel() -> dict:
    return load_yaml(CONFIG_DIR / "channel.yaml")


def characters() -> dict:
    return load_yaml(CONFIG_DIR / "characters.yaml")


def state() -> dict:
    return load_yaml(STATE_FILE) if STATE_FILE.exists() else {}


def save_state(data: dict) -> None:
    save_yaml(STATE_FILE, data)


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name) or default
    if value is not None:
        value = value.strip().strip('"').strip("'")
    if not value:
        raise SystemExit(f"환경 변수 {name} 가 없습니다. GitHub Secrets 에 등록했는지 확인하세요.")
    return value


def font_path(bold: bool = True) -> str:
    candidates = [
        os.environ.get("TOON_FONT", ""),
        "/usr/share/fonts/truetype/nanum/NanumGothicExtraBold.ttf",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        str(ROOT / "fonts" / "NanumGothic-ExtraBold.ttf"),
        "/tmp/fonts/NanumGothic-ExtraBold.ttf",
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise SystemExit("한글 폰트를 찾지 못했습니다. fonts-nanum 을 설치하거나 TOON_FONT 를 지정하세요.")
