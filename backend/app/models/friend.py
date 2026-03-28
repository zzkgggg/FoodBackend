from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, BigInteger, String, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from ..db.base import Base


class Friendship(Base):
    # 好友关系：对称关系，user_id_1 < user_id_2 唯一
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id_1: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    user_id_2: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(20), index=True, default="pending")  # pending/accepted
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("user_id_1", "user_id_2", name="uq_friend_pair"),  # 确保唯一一条关系
        Index("ix_friend_pair", "user_id_1", "user_id_2"),
    )
