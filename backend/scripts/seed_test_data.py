from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import inspect

# 允许通过 `python scripts/seed_test_data.py` 直接执行。
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import donation, friend, points_log, post, user  # noqa: F401
from app.testing.seed_data import seed_frontend_demo_data


def main() -> None:
    """
    向当前后端数据库灌入前端联调所需的最小测试数据。

    使用方式：
    1. 先确保 backend/.env 已正确配置 MySQL / Redis
    2. 在 backend 目录执行：python scripts/seed_test_data.py
    """

    inspector = inspect(engine)
    if not inspector.has_table("user"):
        print("检测到数据库未初始化，先创建表结构。")
        Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        summary = seed_frontend_demo_data(db)

    print("测试数据已准备完成：")
    print(f"- 用户数: {summary.users_count}")
    print(f"- 好友关系数: {summary.friendships_count}")
    print(f"- 帖子数: {summary.posts_count}")
    print(f"- 回复数: {summary.replies_count}")
    print(f"- 时间线同步: {'成功' if summary.timeline_synced else '失败（请检查 Redis）'}")
    print("推荐登录账号：13800000000，验证码可使用前端本地直通值 000000。")


if __name__ == "__main__":
    main()
