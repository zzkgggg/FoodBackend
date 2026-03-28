from pydantic_settings import BaseSettings
from pydantic import Field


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
    redis_password: str | None = None
    redis_key_prefix: str = Field(default="gm:")  # 业务 Key 前缀，便于区分环境

    # Tencent COS (object storage) - placeholders
    cos_secret_id: str | None = None  # 建议实际环境使用 STS 临时密钥
    cos_secret_key: str | None = None
    cos_region: str | None = None
    cos_bucket: str | None = None
    cos_public_base: str | None = None  # 公开访问前缀，如 https://<bucket>.cos.<region>.myqcloud.com

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
