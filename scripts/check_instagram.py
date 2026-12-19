"""토큰과 사용자 ID 가 맞는지 게시 없이 확인한다."""
import _common  # noqa: F401

from toon import instagram
from toon.config import env

tok = env("IG_ACCESS_TOKEN")
uid = env("IG_USER_ID")
print(f"토큰 형식: {tok[:4]}... ({len(tok)}자), 사용자 ID: {len(uid)}자리 숫자={uid.isdigit()}")

if tok.startswith("EAA"):
    print("Facebook 로그인 방식 토큰입니다 (graph.facebook.com 사용).")
    me = instagram._call("GET", uid, fields="username,name")
    print(f"연결된 계정: @{me.get('username')}")
else:
    me = instagram._call("GET", "me", fields="user_id,username,account_type")
    print(f"연결된 계정: @{me.get('username')} ({me.get('account_type')}), user_id={me.get('user_id')}")
quota = instagram.publishing_quota()
print(f"게시 한도: {quota}")
