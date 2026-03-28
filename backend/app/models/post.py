from datetime import datetime
from sqlalchemy import Column, DateTime, ForeignKey, String, BigInteger
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..db.base import Base


class Post(Base):
    # Post: default visible to friends; no visibility/group fields
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(String(255), nullable=False)
    quick_phrase: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    author = relationship("User", back_populates="posts", foreign_keys=[user_id])


class PostReply(Base):
    # Quick reply on a post
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("post.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    quick_reply: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
