"""Instagram 장기 토큰(60일)을 갱신하고 GitHub Secret 을 업데이트한다."""
from __future__ import annotations

import os
import subprocess

import _common  # noqa: F401

from toon import instagram


def main() -> None:
    data = instagram.refresh_token(os.environ["IG_ACCESS_TOKEN"])
    days = int(data.get("expires_in", 0)) // 86400
    if os.environ.get("GH_TOKEN"):
        subprocess.run(["gh", "secret", "set", "IG_ACCESS_TOKEN", "--body", data["access_token"],
                        "--repo", os.environ["GITHUB_REPOSITORY"]], check=True)
        print(f"토큰 갱신 및 Secret 저장 완료 (유효 {days}일)")
    else:
        print(f"토큰 갱신 완료 (유효 {days}일). SECRETS_PAT 가 없어 Secret 은 그대로입니다.")


if __name__ == "__main__":
    main()
