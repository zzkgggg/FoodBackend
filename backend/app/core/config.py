from __future__ import annotations

from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field
from pathlib import Path


class Settings(BaseSettings):
    # 应用基础配置
    app_name: str = Field(default="GoodMeal")
    debug: bool = Field(default=True)
    secret_key: str = Field(default="change_me")
    access_token_expire_minutes: int = Field(default=60 * 24 * 30)  # 30 days

    # MySQL 数据库配置（腾讯云 MySQL / 自建均可）
    db_host: str = Field(default="127.0.0.1")
    db_port: int = Field(default=3306)
    db_user: str = Field(default="root")
    db_password: str = Field(default="")
    db_name: str = Field(default="goodmeal")

    # 积分/爱心餐阈值配置
    points_first_post_daily: int = Field(default=50)
    points_reply: int = Field(default=5)
    points_reply_daily_cap: int = Field(default=20)
    love_meal_threshold: int = Field(default=500)

    # Redis (Tencent CVM/Redis)
    redis_host: str = Field(default="127.0.0.1")
    redis_port: int = Field(default=6379)
    redis_db: int = Field(default=0)
    redis_password: Optional[str] = None
    redis_key_prefix: str = Field(default="gm:")  # 业务 Key 前缀，便于区分环境

    # Tencent COS (object storage) - placeholders
    cos_secret_id: Optional[str] = None  # 建议实际环境使用 STS 临时密钥
    cos_secret_key: Optional[str] = None
    cos_region: Optional[str] = None
    cos_bucket: Optional[str] = None
    cos_public_base: Optional[str] = None  # 公开访问前缀，如 https://<bucket>.cos.<region>.myqcloud.com

    # 媒体上传配置
    media_local_dir: str = Field(default=str(Path(__file__).resolve().parents[2] / "uploads"))
    media_public_base: Optional[str] = None  # 本地文件若经 Nginx/CDN 暴露，可配置公开前缀
    grpc_max_message_bytes: int = Field(default=10 * 1024 * 1024)  # 默认放宽到 10 MiB，供图片上传使用

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
