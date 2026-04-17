import tempfile
import unittest
from pathlib import Path

import grpc
import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

try:
    from app.core.config import settings
    from app.db.base import Base
    from app.grpc_server import (
        FriendsService,
        MediaService,
        PostsService,
        SessionLocal,
        UsersService,
        _server_options,
    )
    import app.grpc_server as grpc_server
    from app.models.friend import Friendship
    from app.models.post import Post, PostReply
    from app.models.user import User
    from app.pb.goodmeal.v1 import friends_pb2, media_pb2, posts_pb2, users_pb2
except Exception:  # pragma: no cover
    FriendsService = None
    MediaService = None
    PostsService = None
    UsersService = None


class _FakeContext:
    """最小可用的 gRPC Context，用于直接调用 service 方法。"""

    def __init__(self, metadata=None):
        self._metadata = metadata or []

    def invocation_metadata(self):
        return self._metadata

    def abort(self, code, details):
        raise grpc.RpcError(f"{code.name}:{details}")


@unittest.skipIf(PostsService is None, "protobuf stubs not generated; run scripts/gen_protos.py")
class TestGrpcExtended(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test.sqlite3"
        engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(engine)
        self.testing_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        self.original_session_local = grpc_server.SessionLocal
        self.original_get_feed_ids = grpc_server.get_feed_ids
        self.original_media_local_dir = settings.media_local_dir
        self.original_media_public_base = settings.media_public_base

        grpc_server.SessionLocal = self.testing_session
        grpc_server.get_feed_ids = lambda user_id, offset=0, limit=20: [101]
        settings.media_local_dir = str(Path(self.temp_dir.name) / "uploads")
        settings.media_public_base = None

        self._seed_data()

    def tearDown(self):
        grpc_server.SessionLocal = self.original_session_local
        grpc_server.get_feed_ids = self.original_get_feed_ids
        settings.media_local_dir = self.original_media_local_dir
        settings.media_public_base = self.original_media_public_base
        self.temp_dir.cleanup()

    def _seed_data(self):
        # 手工指定主键，避免 SQLite 下 BIGINT 主键自增行为与 MySQL 不一致。
        with self.testing_session() as db:
            me = User(
                id=1,
                nickname="我",
                avatar_url="https://example.com/me.png",
                total_points=120,
                donations_count=1,
                status="active",
            )
            friend = User(
                id=2,
                nickname="小红",
                avatar_url="https://example.com/friend.png",
                total_points=360,
                donations_count=0,
                status="active",
            )
            replier = User(
                id=3,
                nickname="小刚",
                avatar_url="https://example.com/replier.png",
                total_points=88,
                donations_count=0,
                status="active",
            )
            db.add_all([me, friend, replier])
            db.add(Friendship(id=11, user_id_1=1, user_id_2=2, status="accepted"))
            db.add_all(
                [
                    Post(
                        id=101,
                        user_id=2,
                        image_url="https://example.com/post.png",
                        quick_phrase="🍜 开吃啦！",
                    ),
                    Post(
                        id=102,
                        user_id=1,
                        image_url="https://example.com/my-post.png",
                        quick_phrase="✨ 今日份快乐",
                    ),
                ]
            )
            db.add_all(
                [
                    PostReply(id=201, post_id=101, user_id=3, quick_reply="看起来真好吃"),
                    PostReply(id=202, post_id=101, user_id=1, quick_reply="多吃点"),
                ]
            )
            db.commit()

    def _auth_context(self, user_id: int) -> _FakeContext:
        token = jwt.encode({"sub": str(user_id)}, settings.secret_key, algorithm="HS256")
        return _FakeContext(metadata=[("authorization", f"Bearer {token}")])

    def test_feed_contains_author_summary_and_reply_count(self):
        service = PostsService()
        resp = service.Feed(posts_pb2.FeedRequest(offset=0, limit=20), self._auth_context(1))

        self.assertEqual(len(resp.posts), 1)
        post = resp.posts[0]
        self.assertEqual(post.id, 101)
        self.assertEqual(post.author.nickname, "小红")
        self.assertEqual(post.author.avatar_url, "https://example.com/friend.png")
        self.assertEqual(post.replies_count, 2)

    def test_list_friends_contains_extended_fields(self):
        service = FriendsService()
        resp = service.ListFriends(friends_pb2.ListFriendsRequest(), self._auth_context(1))

        self.assertEqual(len(resp.friends), 1)
        friend = resp.friends[0]
        self.assertEqual(friend.nickname, "小红")
        self.assertEqual(friend.total_points, 360)
        self.assertEqual(friend.posts_count, 1)
        self.assertTrue(friend.HasField("last_active_at"))

    def test_get_my_profile_contains_posts_count(self):
        service = UsersService()
        resp = service.GetMyProfile(users_pb2.GetMyProfileRequest(), self._auth_context(1))

        self.assertEqual(resp.profile.user.id, 1)
        self.assertEqual(resp.profile.user.total_points, 120)
        self.assertEqual(resp.profile.posts_count, 1)

    def test_list_replies_contains_reply_author_summary(self):
        service = PostsService()
        resp = service.ListReplies(
            posts_pb2.ListRepliesRequest(post_id=101, offset=0, limit=20),
            self._auth_context(1),
        )

        self.assertEqual(len(resp.replies), 2)
        reply = resp.replies[0]
        self.assertEqual(reply.author.nickname, "我")
        self.assertEqual(reply.quick_reply, "多吃点")

    def test_upload_image_returns_storage_info(self):
        service = MediaService()
        resp = service.UploadImage(
            media_pb2.UploadImageRequest(
                content=b"fake-image-bytes",
                filename="lunch.png",
                content_type="image/png",
            ),
            _FakeContext(),
        )

        self.assertTrue(resp.storage_key.startswith("posts/"))
        self.assertEqual(resp.image_url[:8], "local://")
        self.assertTrue(Path(resp.local_path).exists())

    def test_server_options_use_configured_message_limit(self):
        option_map = dict(_server_options())

        self.assertEqual(
            option_map["grpc.max_receive_message_length"],
            settings.grpc_max_message_bytes,
        )
        self.assertEqual(
            option_map["grpc.max_send_message_length"],
            settings.grpc_max_message_bytes,
        )


if __name__ == "__main__":
    unittest.main()
