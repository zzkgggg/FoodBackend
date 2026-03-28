from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from ..core.config import settings


def _make_url() -> str:
    # 生成 MySQL 连接串，使用 PyMySQL 驱动，UTF8MB4 保证表情/多语言
    return (
        f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
        f"@{settings.db_host}:{settings.db_port}/{settings.db_name}?charset=utf8mb4"
    )


engine = create_engine(_make_url(), pool_pre_ping=True, pool_recycle=3600)
# SessionLocal: 每次请求获取一个独立会话，避免线程间共享
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    # FastAPI 依赖注入：按请求生命周期提供 DB 会话
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
