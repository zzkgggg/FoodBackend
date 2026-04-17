from __future__ import annotations

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, DateTime, ForeignKey, Integer, BigInteger, String, Index
from sqlalchemy.orm import Mapped, mapped_column
from ..db.base import Base


class PointsLog(Base):
    # 积分流水：记录每一次增减，支持审计与回溯
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    points_change: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(50), index=True)
    related_entity_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_pointslog_user_reason", "user_id", "reason"),
    )


class DailyActivity(Base):
    # 每日活动计数：用于每日首次发帖加分与快捷回复封顶
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    day_key: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    posts_count: Mapped[int] = mapped_column(Integer, default=0)
    replies_count: Mapped[int] = mapped_column(Integer, default=0)
