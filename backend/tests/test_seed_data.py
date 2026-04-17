import tempfile
import unittest
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

try:
    from app.db.base import Base
    from app.models.friend import Friendship
    from app.models.post import Post, PostReply
    from app.models.user import User
    from app.services.timeline import get_feed_ids
    from app.testing.seed_data import seed_frontend_demo_data
except Exception:  # pragma: no cover
    Base = None
    seed_frontend_demo_data = None


class _FakePipeline:
    def __init__(self, redis_store):
        self.redis_store = redis_store
        self.commands = []

    def zadd(self, key, mapping):
        self.commands.append((key, mapping))
        return self

    def execute(self):
        for key, mapping in self.commands:
            bucket = self.redis_store.setdefault(key, {})
            bucket.update(mapping)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeRedis:
    """最小 Redis 替身，只实现时间线相关接口。"""

    def __init__(self):
        self.store = {}

    def pipeline(self, transaction=False):
        return _FakePipeline(self.store)

    def zrevrange(self, key, start, end):
        bucket = self.store.get(key, {})
        ordered = sorted(bucket.items(), key=lambda item: item[1], reverse=True)
        values = [member.encode("utf-8") for member, _ in ordered]
        return values[start : end + 1]


@unittest.skipIf(seed_frontend_demo_data is None, "app package not importable")
class TestSeedFrontendDemoData(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "seed_test.sqlite3"
        engine = create_engine(f"sqlite:///{db_path}")
        Base.metadata.create_all(engine)
        self.session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        self.fake_redis = _FakeRedis()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_seed_frontend_demo_data_creates_required_entities(self):
        with self.session_factory() as db:
            summary = seed_frontend_demo_data(db, redis_client=self.fake_redis)

            self.assertEqual(summary.users_count, 4)
            self.assertEqual(summary.friendships_count, 3)
            self.assertEqual(summary.posts_count, 4)
            self.assertEqual(summary.replies_count, 4)
            self.assertTrue(summary.timeline_synced)

            self.assertEqual(db.query(User).count(), 4)
            self.assertEqual(
                db.query(Friendship).filter(Friendship.status == "accepted").count(),
                3,
            )
            self.assertEqual(db.query(Post).count(), 4)
            self.assertEqual(db.query(PostReply).count(), 4)

            me = db.query(User).filter(User.phone_number == "13800000000").one()
            feed_ids = get_feed_ids(me.id, redis=self.fake_redis)
            self.assertEqual(len(feed_ids), 3)

    def test_seed_frontend_demo_data_is_idempotent(self):
        with self.session_factory() as db:
            seed_frontend_demo_data(db, redis_client=self.fake_redis)
            seed_frontend_demo_data(db, redis_client=self.fake_redis)

            self.assertEqual(db.query(User).count(), 4)
            self.assertEqual(db.query(Friendship).count(), 3)
            self.assertEqual(db.query(Post).count(), 4)
            self.assertEqual(db.query(PostReply).count(), 4)


if __name__ == "__main__":
    unittest.main()
