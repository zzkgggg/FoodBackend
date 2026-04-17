from __future__ import annotations

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, DateTime, ForeignKey, Integer, BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column
from ..db.base import Base


class Donation(Base):
    # 捐赠记录：达到阈值自动扣减积分并生成记录，证书图片可异步生成
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    points_deducted: Mapped[int] = mapped_column(Integer, nullable=False)
    certificate_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    donated_at = Column(DateTime, default=datetime.utcnow)
