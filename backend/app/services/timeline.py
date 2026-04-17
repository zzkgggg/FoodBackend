from __future__ import annotations

from time import time
from typing import Iterable
from redis import Redis
from .redis_client import get_redis
from ..core.config import settings


def _key(user_id: int) -> str:
    # 每个用户一个时间线 Sorted Set：member=post_id, score=时间戳
    return f"{settings.redis_key_prefix}timeline:{user_id}"


def fanout_post_to_users(post_id: int, user_ids: Iterable[int], redis: Redis | None = None) -> None:
    """写扩散：将新帖分发到好友的时间线中。可改为 MQ 异步。"""
    r = redis or get_redis()
    now = int(time())
    with r.pipeline(transaction=False) as p:
        for uid in user_ids:
            p.zadd(_key(uid), {str(post_id): now})
        p.execute()


def get_feed_ids(user_id: int, offset: int = 0, limit: int = 20, redis: Redis | None = None) -> list[int]:
    """读取时间线 ID 列表，由上层通过 SQL IN 做水合。"""
    r = redis or get_redis()
    start = offset
    end = offset + limit - 1
    ids = r.zrevrange(_key(user_id), start, end)
    return [int(x) for x in ids]
