from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from ..core.config import settings


def _safe_suffix(filename: str, content_type: str) -> str:
    # 优先保留原文件后缀，缺失时再根据 MIME 类型兜底，避免生成无扩展名文件。
    suffix = Path(filename).suffix.lower().strip()
    if suffix:
        return suffix

    mapping = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/gif": ".gif",
    }
    return mapping.get(content_type.lower(), ".bin")


def save_image(content: bytes, filename: str = "", content_type: str = "") -> tuple[str, str, str]:
    """保存图片并返回 (image_url, storage_key, local_path)。"""
    if not content:
        raise ValueError("empty_content")

    suffix = _safe_suffix(filename, content_type)
    storage_key = f"posts/{uuid4().hex}{suffix}"

    root = Path(settings.media_local_dir)
    full_path = root / storage_key
    full_path.parent.mkdir(parents=True, exist_ok=True)
    full_path.write_bytes(content)

    # 生产环境可通过 media_public_base 或对象存储公开地址返回可访问 URL。
    if settings.media_public_base:
        image_url = f"{settings.media_public_base.rstrip('/')}/{storage_key}"
    elif settings.cos_public_base:
        image_url = f"{settings.cos_public_base.rstrip('/')}/{storage_key}"
    else:
        # 本地开发兜底返回逻辑地址，便于客户端先完成上传-发帖链路联调。
        image_url = f"local://{storage_key}"

    return image_url, storage_key, str(full_path)
