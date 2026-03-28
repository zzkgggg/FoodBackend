from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ...db.session import get_db
from ...models.user import User
from ...schemas.auth import GetCodeRequest, RegisterRequest, LoginRequest, TokenResponse
from ...services.security import create_access_token, get_password_hash, verify_password
from ...utils.proto_http import wants_proto, is_proto_content, resp_proto, parse_request_proto, try_import

# 动态导入 protobuf 定义（未生成时返回 None，将回退到 JSON）
pb_auth = try_import("app.pb.goodmeal.v1.auth_pb2")

router = APIRouter()


@router.post("/get-code")
def get_code(request: Request, payload: GetCodeRequest | None = None):
    # 占位：真实环境接入短信/邮件网关 + 频率限制 + 验证码存储
    if not (is_proto_content(request) and pb_auth):
        if payload is None or (not payload.phone and not payload.email):
            raise HTTPException(status_code=400, detail="phone or email required")
    if wants_proto(request) and pb_auth:
        return resp_proto(pb_auth.GetCodeResponse(message="code_sent"))
    return {"message": "code_sent"}


@router.post("/register", response_model=TokenResponse)
async def register(request: Request, payload: RegisterRequest | None = None, db: Session = Depends(get_db)):
    # 占位：跳过验证码校验，生产需校验并防刷
    if is_proto_content(request) and pb_auth:
        req = await parse_request_proto(request, pb_auth.RegisterRequest)
        phone = req.phone or None
        email = req.email or None
        password = req.password or None
        nickname = req.nickname or None
    else:
        if payload is None or (not payload.phone and not payload.email):
            raise HTTPException(status_code=400, detail="phone or email required")
        phone = payload.phone
        email = payload.email
        password = payload.password
        nickname = payload.nickname
    exists = None
    if phone:
        exists = db.query(User).filter(User.phone_number == phone).first()
    if email and not exists:
        exists = db.query(User).filter(User.email == email).first()
    if exists:
        raise HTTPException(status_code=400, detail="user_exists")
    u = User(
        phone_number=phone,
        email=email,
        password_hash=get_password_hash(password) if password else None,
        nickname=nickname or (phone or email),
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    token = create_access_token(str(u.id))
    if wants_proto(request) and pb_auth:
        return resp_proto(pb_auth.TokenResponse(access_token=token, token_type="bearer"))
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
async def login(request: Request, payload: LoginRequest | None = None, db: Session = Depends(get_db)):
    if is_proto_content(request) and pb_auth:
        req = await parse_request_proto(request, pb_auth.LoginRequest)
        phone = req.phone or None
        email = req.email or None
        password = req.password or None
    else:
        if payload is None or (not payload.phone and not payload.email):
            raise HTTPException(status_code=400, detail="phone or email required")
        phone = payload.phone
        email = payload.email
        password = payload.password
    q = db.query(User)
    if phone:
        q = q.filter(User.phone_number == phone)
    else:
        q = q.filter(User.email == email)
    u = q.first()
    if not u:
        raise HTTPException(status_code=400, detail="not_found")
    if password:
        if not verify_password(password, u.password_hash):
            raise HTTPException(status_code=400, detail="invalid_credentials")
    token = create_access_token(str(u.id))
    if wants_proto(request) and pb_auth:
        return resp_proto(pb_auth.TokenResponse(access_token=token, token_type="bearer"))
    return TokenResponse(access_token=token)


@router.post("/logout")
def logout(request: Request):
    # 前端删除token，或在服务端加入黑名单机制
    if wants_proto(request) and pb_auth:
        return resp_proto(pb_auth.LogoutResponse(message="ok"))
    return {"message": "ok"}
