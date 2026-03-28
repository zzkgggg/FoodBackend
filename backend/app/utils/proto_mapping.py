from __future__ import annotations

from datetime import timezone

from google.protobuf import timestamp_pb2

from ..models.user import User
from ..models.post import Post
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
    )


def to_post(p: Post):
    """ORM Post -> PB Post（不包含可见性与群组字段）。"""
    if not pb_common:
        raise RuntimeError("protobuf modules not generated")
    return pb_common.Post(  # type: ignore[attr-defined]
        id=p.id,
        user_id=p.user_id,
        image_url=p.image_url,
        quick_phrase=p.quick_phrase,
        created_at=_ts(p.created_at),
    )
