from datetime import datetime
from sqlalchemy import Column, DateTime, String, Integer, BigInteger
from sqlalchemy.orm import relationship
from ..db.base import Base


class User(Base):
    # 用户表：存储账户与展示信息（与文档 RDBMS 设计保持一致）
    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    nickname = Column(String(50), nullable=True)
    avatar_url = Column(String(255), nullable=True)
    phone_number = Column(String(20), unique=True, index=True, nullable=True)  # 手机号或邮箱至少一个非空
    email = Column(String(100), unique=True, index=True, nullable=True)
    password_hash = Column(String(255), nullable=True)
    total_points = Column(Integer, default=0, nullable=False)  # 冗余合计积分，便于快速读取
    donations_count = Column(Integer, default=0, nullable=False)  # 冗余爱心餐次数
    status = Column(String(20), default="active", index=True, nullable=False)  # 账户状态
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    posts = relationship("Post", back_populates="author", cascade="all,delete-orphan")  # 关联用户发布的帖子
