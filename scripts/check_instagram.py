"""토큰과 사용자 ID 가 맞는지 게시 없이 확인한다."""
import _common  # noqa: F401

from toon import instagram

me = instagram._call("GET", "me", fields="user_id,username,account_type")
print(f"연결된 계정: @{me.get('username')} ({me.get('account_type')}), user_id={me.get('user_id')}")
quota = instagram.publishing_quota()
print(f"게시 한도: {quota}")
