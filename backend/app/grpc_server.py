# gRPC server: exposes business via Protobuf for clients.
# Run generation first:  python backend/scripts/gen_protos.py
# Start (from backend dir):  python -m app.grpc_server
from __future__ import annotations

from concurrent import futures
from typing import Optional

import grpc
import jwt
from sqlalchemy import func
from sqlalchemy.orm import Session

from .core.config import settings
from .db.session import SessionLocal
from .models.friend import Friendship
from .models.post import Post, PostReply
from .models.user import User
from .services.media import save_image
from .services.points import on_post_created, on_reply_created
from .services.timeline import fanout_post_to_users, get_feed_ids
from .utils.proto_mapping import (
    to_post,
    to_post_reply,
    to_user,
    to_user_profile,
    to_user_summary_with_stats,
)

# generated modules (need scripts/gen_protos.py)
from .pb.goodmeal.v1 import (
    auth_pb2,
    auth_pb2_grpc,
    friends_pb2,
    friends_pb2_grpc,
    health_pb2,
    health_pb2_grpc,
    media_pb2,
    media_pb2_grpc,
    points_pb2,
    points_pb2_grpc,
    posts_pb2,
    posts_pb2_grpc,
    users_pb2,
    users_pb2_grpc,
)


class _DBCtx:
    def __enter__(self) -> Session:
        self.db = SessionLocal()
        return self.db

    def __exit__(self, exc_type, exc, tb):
        self.db.close()


def _current_user(db: Session, context: grpc.ServicerContext) -> Optional[User]:
    """Parse Bearer token from gRPC metadata and fetch user."""
    auth = None
    for k, v in context.invocation_metadata():
        if k.lower() == "authorization":
            auth = v
            break
    if not auth:
        return None
    token = auth[7:] if auth.lower().startswith("bearer ") else auth
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])  # type: ignore[arg-type]
        uid = int(payload.get("sub"))
    except Exception:
        return None
    user = db.query(User).filter(User.id == uid).first()
    if not user or user.status != "active":
        return None
    return user


def _get_posts_count_map(db: Session, user_ids: list[int]) -> dict[int, int]:
    """批量统计用户发帖数，避免在列表接口中出现 N+1 查询。"""
    if not user_ids:
        return {}
    rows = (
        db.query(Post.user_id, func.count(Post.id))
        .filter(Post.user_id.in_(user_ids))
        .group_by(Post.user_id)
        .all()
    )
    return {int(user_id): int(count) for user_id, count in rows}


def _get_last_active_map(db: Session, user_ids: list[int]) -> dict[int, object]:
    """优先使用最后发帖时间表示活跃时间，没有帖子时回退到用户更新时间。"""
    if not user_ids:
        return {}

    rows = (
        db.query(Post.user_id, func.max(Post.created_at))
        .filter(Post.user_id.in_(user_ids))
        .group_by(Post.user_id)
        .all()
    )
    last_post_map = {int(user_id): created_at for user_id, created_at in rows if created_at is not None}

    users = db.query(User).filter(User.id.in_(user_ids)).all()
    result = {}
    for user in users:
        result[user.id] = last_post_map.get(user.id) or user.updated_at or user.created_at
    return result


def _build_user_summary_map(db: Session, user_ids: list[int]) -> dict[int, object]:
    """批量构造扩展版用户摘要，供 Feed、好友列表、回复列表复用。"""
    if not user_ids:
        return {}

    users = db.query(User).filter(User.id.in_(user_ids)).all()
    posts_count_map = _get_posts_count_map(db, user_ids)
    last_active_map = _get_last_active_map(db, user_ids)
    return {
        user.id: to_user_summary_with_stats(
            user,
            posts_count=posts_count_map.get(user.id, 0),
            last_active_at=last_active_map.get(user.id),
        )
        for user in users
    }


def _build_post_message_map(db: Session, posts: list[Post]) -> dict[int, object]:
    """批量补齐帖子作者摘要与回复数，避免前端二次查询作者信息。"""
    if not posts:
        return {}

    user_ids = sorted({post.user_id for post in posts})
    post_ids = [post.id for post in posts]
    user_summary_map = _build_user_summary_map(db, user_ids)
    reply_rows = (
        db.query(PostReply.post_id, func.count(PostReply.id))
        .filter(PostReply.post_id.in_(post_ids))
        .group_by(PostReply.post_id)
        .all()
    )
    replies_count_map = {int(post_id): int(count) for post_id, count in reply_rows}

    return {
        post.id: to_post(
            post,
            author=user_summary_map.get(post.user_id),
            replies_count=replies_count_map.get(post.id, 0),
        )
        for post in posts
    }


class AuthService(auth_pb2_grpc.AuthServiceServicer):
    def GetCode(self, request, context):
        return auth_pb2.GetCodeResponse(message="code_sent")

    def Register(self, request, context):
        with _DBCtx() as db:
            exists = None
            if request.phone:
                exists = db.query(User).filter(User.phone_number == request.phone).first()
            if request.email and not exists:
                exists = db.query(User).filter(User.email == request.email).first()
            if exists:
                context.abort(grpc.StatusCode.ALREADY_EXISTS, "user_exists")
            user = User(
                phone_number=request.phone or None,
                email=request.email or None,
                nickname=request.nickname or (request.phone or request.email),
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        token = jwt.encode({"sub": str(user.id)}, settings.secret_key, algorithm="HS256")
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    def Login(self, request, context):
        with _DBCtx() as db:
            query = db.query(User)
            if request.phone:
                query = query.filter(User.phone_number == request.phone)
            else:
                query = query.filter(User.email == request.email)
            user = query.first()
            if not user:
                context.abort(grpc.StatusCode.NOT_FOUND, "not_found")
        token = jwt.encode({"sub": str(user.id)}, settings.secret_key, algorithm="HS256")
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    def Logout(self, request, context):
        return auth_pb2.LogoutResponse(message="ok")


class UsersService(users_pb2_grpc.UsersServiceServicer):
    def GetUser(self, request, context):
        with _DBCtx() as db:
            user = db.query(User).filter(User.id == request.id).first()
            if not user:
                context.abort(grpc.StatusCode.NOT_FOUND, "user_not_found")
            return users_pb2.GetUserResponse(user=to_user(user))

    def UpdateMe(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            if request.nickname:
                current.nickname = request.nickname
            if request.avatar_url:
                current.avatar_url = request.avatar_url
            db.add(current)
            db.commit()
            db.refresh(current)
            return users_pb2.UpdateMeResponse(user=to_user(current))

    def GetMyProfile(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            posts_count = db.query(func.count(Post.id)).filter(Post.user_id == current.id).scalar() or 0
            return users_pb2.GetMyProfileResponse(
                profile=to_user_profile(current, posts_count=int(posts_count))
            )


class FriendsService(friends_pb2_grpc.FriendsServiceServicer):
    def ListFriends(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            rels = db.query(Friendship).filter(
                ((Friendship.user_id_1 == current.id) | (Friendship.user_id_2 == current.id))
                & (Friendship.status == "accepted")
            ).all()
            ids = [r.user_id_1 if r.user_id_2 == current.id else r.user_id_2 for r in rels]
            users = db.query(User).filter(User.id.in_(ids)).all() if ids else []
            user_summary_map = _build_user_summary_map(db, ids)
            return friends_pb2.ListFriendsResponse(
                friends=[user_summary_map[user.id] for user in users if user.id in user_summary_map]
            )

    def AddFriend(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            target_id = request.user_id
            if current.id == target_id:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "cannot_add_self")
            uid1, uid2 = sorted([current.id, target_id])
            exists = db.query(Friendship).filter(
                Friendship.user_id_1 == uid1,
                Friendship.user_id_2 == uid2,
            ).first()
            if exists:
                context.abort(grpc.StatusCode.ALREADY_EXISTS, "already_related")
            rel = Friendship(user_id_1=uid1, user_id_2=uid2, status="pending")
            db.add(rel)
            db.commit()
            return friends_pb2.AddFriendResponse(message="request_sent")

    def AcceptFriend(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            uid1, uid2 = sorted([current.id, request.requester_id])
            rel = db.query(Friendship).filter(
                Friendship.user_id_1 == uid1,
                Friendship.user_id_2 == uid2,
            ).first()
            if not rel or rel.status != "pending":
                context.abort(grpc.StatusCode.NOT_FOUND, "request_not_found")
            rel.status = "accepted"
            db.add(rel)
            db.commit()
            return friends_pb2.AcceptFriendResponse(message="accepted")

    def DeleteFriend(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            uid1, uid2 = sorted([current.id, request.user_id])
            rel = db.query(Friendship).filter(
                Friendship.user_id_1 == uid1,
                Friendship.user_id_2 == uid2,
            ).first()
            if not rel:
                context.abort(grpc.StatusCode.NOT_FOUND, "relation_not_found")
            db.delete(rel)
            db.commit()
            return friends_pb2.DeleteFriendResponse(message="deleted")


class PostsService(posts_pb2_grpc.PostsServiceServicer):
    def CreatePost(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            post = Post(
                user_id=current.id,
                image_url=request.image_url,
                quick_phrase=request.quick_phrase,
            )
            db.add(post)
            on_post_created(db, current)
            db.commit()
            db.refresh(post)

            rels = db.query(Friendship).filter(
                ((Friendship.user_id_1 == current.id) | (Friendship.user_id_2 == current.id))
                & (Friendship.status == "accepted")
            ).all()
            friend_ids = [r.user_id_1 if r.user_id_2 == current.id else r.user_id_2 for r in rels]
            if friend_ids:
                fanout_post_to_users(post.id, friend_ids)

            post_msg = _build_post_message_map(db, [post]).get(post.id) or to_post(post)
            return posts_pb2.CreatePostResponse(post=post_msg)

    def Feed(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            ids = get_feed_ids(current.id, offset=request.offset, limit=request.limit or 20)
            if not ids:
                return posts_pb2.FeedResponse()
            posts = db.query(Post).filter(Post.id.in_(ids)).all()
            post_map = _build_post_message_map(db, posts)
            return posts_pb2.FeedResponse(posts=[post_map[post_id] for post_id in ids if post_id in post_map])

    def GetPost(self, request, context):
        with _DBCtx() as db:
            post = db.query(Post).filter(Post.id == request.post_id).first()
            if not post:
                context.abort(grpc.StatusCode.NOT_FOUND, "not_found")
            post_msg = _build_post_message_map(db, [post]).get(post.id) or to_post(post)
            return posts_pb2.GetPostResponse(post=post_msg)

    def ListReplies(self, request, context):
        with _DBCtx() as db:
            post_exists = db.query(Post.id).filter(Post.id == request.post_id).first()
            if not post_exists:
                context.abort(grpc.StatusCode.NOT_FOUND, "post_not_found")
            limit = request.limit or 20
            replies = (
                db.query(PostReply)
                .filter(PostReply.post_id == request.post_id)
                .order_by(PostReply.created_at.desc(), PostReply.id.desc())
                .offset(request.offset)
                .limit(limit)
                .all()
            )
            user_ids = sorted({reply.user_id for reply in replies})
            user_summary_map = _build_user_summary_map(db, user_ids)
            return posts_pb2.ListRepliesResponse(
                replies=[
                    to_post_reply(reply, author=user_summary_map.get(reply.user_id))
                    for reply in replies
                ]
            )

    def ReplyPost(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            post = db.query(Post).filter(Post.id == request.post_id).first()
            if not post:
                context.abort(grpc.StatusCode.NOT_FOUND, "post_not_found")
            reply = PostReply(post_id=request.post_id, user_id=current.id, quick_reply=request.quick_reply)
            db.add(reply)
            on_reply_created(db, current)
            db.commit()
            return posts_pb2.ReplyPostResponse(message="ok")


class PointsService(points_pb2_grpc.PointsServiceServicer):
    def GetMyPoints(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            return points_pb2.GetMyPointsResponse(
                total_points=current.total_points,
                donations_count=current.donations_count,
            )


class MediaService(media_pb2_grpc.MediaServiceServicer):
    def UploadImage(self, request, context):
        try:
            image_url, storage_key, local_path = save_image(
                request.content,
                filename=request.filename,
                content_type=request.content_type,
            )
        except ValueError as exc:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, str(exc))

        return media_pb2.UploadImageResponse(
            image_url=image_url,
            storage_key=storage_key,
            local_path=local_path,
        )


class HealthService(health_pb2_grpc.HealthServiceServicer):
    # Health check for readiness/liveness
    def Check(self, request, context):
        return health_pb2.HealthCheckResponse(status="SERVING")


def _server_options() -> list[tuple[str, int]]:
    """统一管理 gRPC 消息体上限，避免图片上传撞默认 4 MiB 限制。"""
    return [
        ("grpc.max_receive_message_length", settings.grpc_max_message_bytes),
        ("grpc.max_send_message_length", settings.grpc_max_message_bytes),
    ]


def serve(host: str = "0.0.0.0", port: int = 50051):
    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        options=_server_options(),
    )
    auth_pb2_grpc.add_AuthServiceServicer_to_server(AuthService(), server)
    users_pb2_grpc.add_UsersServiceServicer_to_server(UsersService(), server)
    friends_pb2_grpc.add_FriendsServiceServicer_to_server(FriendsService(), server)
    posts_pb2_grpc.add_PostsServiceServicer_to_server(PostsService(), server)
    points_pb2_grpc.add_PointsServiceServicer_to_server(PointsService(), server)
    media_pb2_grpc.add_MediaServiceServicer_to_server(MediaService(), server)
    health_pb2_grpc.add_HealthServiceServicer_to_server(HealthService(), server)
    server.add_insecure_port(f"{host}:{port}")
    server.start()
    print(f"gRPC server listening on {host}:{port}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
