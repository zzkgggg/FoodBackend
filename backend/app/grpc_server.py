# gRPC server: exposes business via Protobuf for clients.
# Run generation first:  python backend/scripts/gen_protos.py
# Start (from backend dir):  python -m app.grpc_server
from __future__ import annotations

from concurrent import futures
from typing import Optional

import grpc
import jwt
from sqlalchemy.orm import Session

from .core.config import settings
from .db.session import SessionLocal
from .models.user import User
from .models.friend import Friendship
from .models.post import Post, PostReply
from .services.points import on_post_created, on_reply_created
from .services.timeline import fanout_post_to_users, get_feed_ids
from .utils.proto_mapping import (
    to_user, to_user_summary, to_post,
)

# generated modules (need scripts/gen_protos.py)
from .pb.goodmeal.v1 import (
    auth_pb2, auth_pb2_grpc,
    users_pb2, users_pb2_grpc,
    friends_pb2, friends_pb2_grpc,
    posts_pb2, posts_pb2_grpc,
    points_pb2, points_pb2_grpc,
    health_pb2, health_pb2_grpc,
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
            u = User(
                phone_number=request.phone or None,
                email=request.email or None,
                nickname=request.nickname or (request.phone or request.email),
            )
            db.add(u)
            db.commit()
            db.refresh(u)
        token = jwt.encode({"sub": str(u.id)}, settings.secret_key, algorithm="HS256")
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    def Login(self, request, context):
        with _DBCtx() as db:
            q = db.query(User)
            if request.phone:
                q = q.filter(User.phone_number == request.phone)
            else:
                q = q.filter(User.email == request.email)
            u = q.first()
            if not u:
                context.abort(grpc.StatusCode.NOT_FOUND, "not_found")
        token = jwt.encode({"sub": str(u.id)}, settings.secret_key, algorithm="HS256")
        return auth_pb2.TokenResponse(access_token=token, token_type="bearer")

    def Logout(self, request, context):
        return auth_pb2.LogoutResponse(message="ok")


class UsersService(users_pb2_grpc.UsersServiceServicer):
    def GetUser(self, request, context):
        with _DBCtx() as db:
            u = db.query(User).filter(User.id == request.id).first()
            if not u:
                context.abort(grpc.StatusCode.NOT_FOUND, "user_not_found")
            return users_pb2.GetUserResponse(user=to_user(u))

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
            return friends_pb2.ListFriendsResponse(friends=[to_user_summary(u) for u in users])

    def AddFriend(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            target_id = request.user_id
            if current.id == target_id:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "cannot_add_self")
            uid1, uid2 = sorted([current.id, target_id])
            exists = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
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
            rel = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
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
            rel = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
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
            p = Post(
                user_id=current.id,
                image_url=request.image_url,
                quick_phrase=request.quick_phrase
            )
            db.add(p)
            on_post_created(db, current)
            db.commit()
            db.refresh(p)
            rels = db.query(Friendship).filter(
                ((Friendship.user_id_1 == current.id) | (Friendship.user_id_2 == current.id))
                & (Friendship.status == "accepted")
            ).all()
            friend_ids = [r.user_id_1 if r.user_id_2 == current.id else r.user_id_2 for r in rels]
            if friend_ids:
                fanout_post_to_users(p.id, friend_ids)
            return posts_pb2.CreatePostResponse(post=to_post(p))

    def Feed(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            ids = get_feed_ids(current.id, offset=request.offset, limit=request.limit or 20)
            if not ids:
                return posts_pb2.FeedResponse()
            posts = db.query(Post).filter(Post.id.in_(ids)).all()
            pmap = {p.id: p for p in posts}
            return posts_pb2.FeedResponse(posts=[to_post(pmap[i]) for i in ids if i in pmap])

    def GetPost(self, request, context):
        with _DBCtx() as db:
            p = db.query(Post).filter(Post.id == request.post_id).first()
            if not p:
                context.abort(grpc.StatusCode.NOT_FOUND, "not_found")
            return posts_pb2.GetPostResponse(post=to_post(p))

    def ReplyPost(self, request, context):
        with _DBCtx() as db:
            current = _current_user(db, context)
            if not current:
                context.abort(grpc.StatusCode.UNAUTHENTICATED, "not_authenticated")
            p = db.query(Post).filter(Post.id == request.post_id).first()
            if not p:
                context.abort(grpc.StatusCode.NOT_FOUND, "post_not_found")
            r = PostReply(post_id=request.post_id, user_id=current.id, quick_reply=request.quick_reply)
            db.add(r)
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



class HealthService(health_pb2_grpc.HealthServiceServicer):
    # Health check for readiness/liveness
    def Check(self, request, context):
        return health_pb2.HealthCheckResponse(status="SERVING")
def serve(host: str = "0.0.0.0", port: int = 50051):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    auth_pb2_grpc.add_AuthServiceServicer_to_server(AuthService(), server)
    users_pb2_grpc.add_UsersServiceServicer_to_server(UsersService(), server)
    friends_pb2_grpc.add_FriendsServiceServicer_to_server(FriendsService(), server)
    posts_pb2_grpc.add_PostsServiceServicer_to_server(PostsService(), server)
    points_pb2_grpc.add_PointsServiceServicer_to_server(PointsService(), server)
    server.add_insecure_port(f"{host}:{port}")
    server.start()
    print(f"gRPC server listening on {host}:{port}")
    server.wait_for_termination()


if __name__ == "__main__":
    serve()











