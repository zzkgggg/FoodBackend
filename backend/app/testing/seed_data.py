from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from redis import Redis
from sqlalchemy.orm import Session

from ..models.friend import Friendship
from ..models.post import Post, PostReply
from ..models.user import User
from ..services.timeline import fanout_post_to_users


@dataclass(frozen=True)
class SeedSummary:
    """种子数据执行结果，便于脚本输出和测试断言。"""

    users_count: int
    friendships_count: int
    posts_count: int
    replies_count: int
    timeline_synced: bool


def seed_frontend_demo_data(
    db: Session,
    redis_client: Redis | None = None,
) -> SeedSummary:
    """
    生成前端联调所需的最小演示数据。

    数据特点：
    - 一个主登录用户
    - 三个已接受好友
    - 多条好友帖子与回复
    - 尝试同步 Redis 时间线，保证 Feed 接口可直接读到数据
    """

    # 这里使用固定手机号/邮箱做幂等锚点，重复执行不会无限插入脏数据。
    now = datetime.utcnow()
    me = _upsert_user(
        db,
        phone_number="13800000000",
        defaults={
            "id": 10001,
            "email": "tester@goodmeal.local",
            "nickname": "前端测试员",
            "avatar_url": "https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?w=400",
            "total_points": 1250,
            "donations_count": 2,
            "status": "active",
            "updated_at": now,
        },
    )
    friend_red = _upsert_user(
        db,
        email="xiaohong@goodmeal.local",
        defaults={
            "id": 10002,
            "phone_number": "13800000001",
            "nickname": "小红",
            "avatar_url": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=400",
            "total_points": 980,
            "donations_count": 1,
            "status": "active",
            "updated_at": now - timedelta(minutes=10),
        },
    )
    friend_gang = _upsert_user(
        db,
        email="xiaogang@goodmeal.local",
        defaults={
            "id": 10003,
            "phone_number": "13800000002",
            "nickname": "小刚",
            "avatar_url": "https://images.unsplash.com/photo-1599566150163-29194dcaad36?w=400",
            "total_points": 1450,
            "donations_count": 3,
            "status": "active",
            "updated_at": now - timedelta(hours=6),
        },
    )
    friend_mei = _upsert_user(
        db,
        email="xiaomei@goodmeal.local",
        defaults={
            "id": 10004,
            "phone_number": "13800000003",
            "nickname": "小美",
            "avatar_url": "https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=400",
            "total_points": 760,
            "donations_count": 0,
            "status": "active",
            "updated_at": now - timedelta(days=1),
        },
    )

    _ensure_friendship(db, friendship_id=20001, user_a_id=me.id, user_b_id=friend_red.id)
    _ensure_friendship(db, friendship_id=20002, user_a_id=me.id, user_b_id=friend_gang.id)
    _ensure_friendship(db, friendship_id=20003, user_a_id=me.id, user_b_id=friend_mei.id)

    friend_posts = [
        _ensure_post(
            db,
            post_id=30001,
            user_id=friend_red.id,
            image_url="https://images.unsplash.com/photo-1646299501330-c46c84c0c936?w=800",
            quick_phrase="🍜 开吃啦！今天的拉面真的超级好吃！",
            created_at=now - timedelta(hours=2),
        ),
        _ensure_post(
            db,
            post_id=30002,
            user_id=friend_gang.id,
            image_url="https://images.unsplash.com/photo-1645292821217-fb77e7fa7269?w=800",
            quick_phrase="✨ 今日份快乐，周末的早午餐时光",
            created_at=now - timedelta(hours=4),
        ),
        _ensure_post(
            db,
            post_id=30003,
            user_id=friend_mei.id,
            image_url="https://images.unsplash.com/photo-1734770205674-d117e4ba7926?w=800",
            quick_phrase="😋 美味时刻，和闺蜜的下午茶",
            created_at=now - timedelta(days=1, hours=3),
        ),
    ]
    my_post = _ensure_post(
        db,
        post_id=30004,
        user_id=me.id,
        image_url="https://images.unsplash.com/photo-1565299624946-b28f40a0ae38?w=800",
        quick_phrase="💖 原型联调用测试餐，验证码 000000 也能顺手测。",
        created_at=now - timedelta(minutes=30),
    )

    _ensure_reply(db, reply_id=40001, post_id=friend_posts[0].id, user_id=me.id, quick_reply="看起来真好吃", created_at=now - timedelta(hours=1, minutes=45))
    _ensure_reply(db, reply_id=40002, post_id=friend_posts[0].id, user_id=friend_gang.id, quick_reply="多吃点", created_at=now - timedelta(hours=1, minutes=30))
    _ensure_reply(db, reply_id=40003, post_id=friend_posts[1].id, user_id=me.id, quick_reply="酸了", created_at=now - timedelta(hours=3, minutes=30))
    _ensure_reply(db, reply_id=40004, post_id=my_post.id, user_id=friend_red.id, quick_reply="干得好", created_at=now - timedelta(minutes=20))

    db.commit()

    timeline_synced = _sync_timelines(
        me_id=me.id,
        my_post_id=my_post.id,
        friend_posts=friend_posts,
        friend_ids=[friend_red.id, friend_gang.id, friend_mei.id],
        redis_client=redis_client,
    )

    return SeedSummary(
        users_count=4,
        friendships_count=3,
        posts_count=4,
        replies_count=4,
        timeline_synced=timeline_synced,
    )


def _upsert_user(
    db: Session,
    *,
    phone_number: str | None = None,
    email: str | None = None,
    defaults: dict[str, Any],
) -> User:
    payload = dict(defaults)
    if phone_number is not None:
        payload["phone_number"] = phone_number
    if email is not None:
        payload["email"] = email

    user = None
    if phone_number:
        user = db.query(User).filter(User.phone_number == phone_number).first()
    if user is None and email:
        user = db.query(User).filter(User.email == email).first()

    if user is None:
        user = User(**payload)
        db.add(user)
        db.flush()
        return user

    for key, value in payload.items():
        setattr(user, key, value)
    db.add(user)
    db.flush()
    return user


def _ensure_friendship(db: Session, *, friendship_id: int, user_a_id: int, user_b_id: int) -> Friendship:
    uid1, uid2 = sorted([user_a_id, user_b_id])
    friendship = (
        db.query(Friendship)
        .filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2)
        .first()
    )
    if friendship is None:
        friendship = Friendship(id=friendship_id, user_id_1=uid1, user_id_2=uid2, status="accepted")
    else:
        friendship.status = "accepted"
    db.add(friendship)
    db.flush()
    return friendship


def _ensure_post(
    db: Session,
    *,
    post_id: int,
    user_id: int,
    image_url: str,
    quick_phrase: str,
    created_at: datetime,
) -> Post:
    post = (
        db.query(Post)
        .filter(
            Post.user_id == user_id,
            Post.image_url == image_url,
            Post.quick_phrase == quick_phrase,
        )
        .first()
    )
    if post is None:
        post = Post(
            id=post_id,
            user_id=user_id,
            image_url=image_url,
            quick_phrase=quick_phrase,
            created_at=created_at,
        )
    else:
        post.created_at = created_at
    db.add(post)
    db.flush()
    return post


def _ensure_reply(
    db: Session,
    reply_id: int,
    post_id: int,
    user_id: int,
    quick_reply: str,
    created_at: datetime,
) -> PostReply:
    reply = (
        db.query(PostReply)
        .filter(
            PostReply.post_id == post_id,
            PostReply.user_id == user_id,
            PostReply.quick_reply == quick_reply,
        )
        .first()
    )
    if reply is None:
        reply = PostReply(
            id=reply_id,
            post_id=post_id,
            user_id=user_id,
            quick_reply=quick_reply,
            created_at=created_at,
        )
    else:
        reply.created_at = created_at
    db.add(reply)
    db.flush()
    return reply


def _sync_timelines(
    *,
    me_id: int,
    my_post_id: int,
    friend_posts: list[Post],
    friend_ids: list[int],
    redis_client: Redis | None,
) -> bool:
    try:
        # 把好友帖子分发给主测试用户，确保前端 Feed 首页能读到内容。
        for post in friend_posts:
            fanout_post_to_users(post.id, [me_id], redis=redis_client)

        # 主用户帖子也分发给好友，便于后续从其他账号登录时验证时间线。
        fanout_post_to_users(my_post_id, friend_ids, redis=redis_client)
        return True
    except Exception:
        return False
