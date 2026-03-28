from __future__ import annotations

from importlib import import_module
from typing import Any
from fastapi import Request, Response


PROTO_MIME = "application/x-protobuf"


def wants_proto(request: Request) -> bool:
    """判断客户端是否期望以 protobuf 响应（Accept 头包含 application/x-protobuf）。"""
    accept = request.headers.get("accept", "")
    return PROTO_MIME in accept


def is_proto_content(request: Request) -> bool:
    """判断请求体是否为 protobuf（Content-Type 为 application/x-protobuf）。"""
    ctype = request.headers.get("content-type", "")
    return PROTO_MIME in ctype


def resp_proto(msg: Any) -> Response:
    """将 protobuf 消息作为 HTTP 响应返回。"""
    return Response(content=msg.SerializeToString(), media_type=PROTO_MIME)


def try_import(mod: str):
    """尝试动态导入模块，失败返回 None。"""
    try:
        return import_module(mod)
    except Exception:
        return None


async def parse_request_proto(request: Request, msg_cls) -> Any:
    """从请求体解析 protobuf 消息实例。"""
    body = await request.body()
    m = msg_cls()
    m.ParseFromString(body)
    return m

