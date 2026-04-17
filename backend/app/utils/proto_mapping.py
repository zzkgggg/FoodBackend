from __future__ import annotations

from datetime import timezone

from google.protobuf import timestamp_pb2

from ..models.user import User
from ..models.post import Post, PostReply
from .proto_http import try_import


# 动态导入生成的 protobuf Python 模块
pb_common = try_import("app.pb.goodmeal.v1.common_pb2")


def _ts(dt):
    """将 Python datetime 转为 protobuf Timestamp。"""
    if not dt:
        return None
    ts = timestamp_pb2.Timestamp()
    ts.FromDatetime(dt.replace(tzinfo=timezone.utc))
    return ts


def to_user(u: User):
    """ORM User -> PB User。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    return pb_common.User(  # type: ignore[attr-defined]
        id=u.id,
        nickname=u.nickname or "",
        avatar_url=u.avatar_url or "",
        total_points=u.total_points,
        donations_count=u.donations_count,
        status=u.status,
        created_at=_ts(u.created_at),
        updated_at=_ts(u.updated_at),
    )


def to_user_summary(u: User):
    """ORM User -> PB UserSummary。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    return pb_common.UserSummary(  # type: ignore[attr-defined]
        id=u.id,
        nickname=u.nickname or "",
        avatar_url=u.avatar_url or "",
        total_points=u.total_points,
    )


def to_user_summary_with_stats(u: User, posts_count: int = 0, last_active_at=None):
    """ORM User -> 带扩展展示字段的 PB UserSummary。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    kwargs = {
        "id": u.id,
        "nickname": u.nickname or "",
        "avatar_url": u.avatar_url or "",
        "total_points": u.total_points,
        "posts_count": posts_count,
    }
    ts = _ts(last_active_at)
    if ts is not None:
        kwargs["last_active_at"] = ts
    return pb_common.UserSummary(**kwargs)  # type: ignore[attr-defined]


def to_user_profile(u: User, posts_count: int = 0):
    """ORM User -> PB UserProfile。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    return pb_common.UserProfile(  # type: ignore[attr-defined]
        user=to_user(u),
        posts_count=posts_count,
    )


def to_post(p: Post, author=None, replies_count: int = 0):
    """ORM Post -> PB Post（不包含可见性与群组字段）。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    kwargs = {
        "id": p.id,
        "user_id": p.user_id,
        "image_url": p.image_url,
        "quick_phrase": p.quick_phrase,
        "replies_count": replies_count,
    }
    ts = _ts(p.created_at)
    if ts is not None:
        kwargs["created_at"] = ts
    if author is not None:
        kwargs["author"] = author
    return pb_common.Post(**kwargs)  # type: ignore[attr-defined]


def to_post_reply(r: PostReply, author=None):
    """ORM PostReply -> PB PostReply。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    kwargs = {
        "id": r.id,
        "post_id": r.post_id,
        "user_id": r.user_id,
        "quick_reply": r.quick_reply,
    }
    ts = _ts(r.created_at)
    if ts is not None:
        kwargs["created_at"] = ts
    if author is not None:
        kwargs["author"] = author
    return pb_common.PostReply(**kwargs)  # type: ignore[attr-defined]
