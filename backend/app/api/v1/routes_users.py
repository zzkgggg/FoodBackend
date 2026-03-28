from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ...db.session import get_db
from ...models.user import User
from ...schemas.users import UserPublic, UserUpdateMe
from ...services.security import get_current_user
from ...utils.proto_http import wants_proto, is_proto_content, resp_proto, parse_request_proto, try_import
from ...utils.proto_mapping import to_user

# 动态导入 protobuf 定义
pb_users = try_import("app.pb.goodmeal.v1.users_pb2")


router = APIRouter()


@router.get("/{id}", response_model=UserPublic)
def get_user(id: int, request: Request, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == id).first()
    if not u:
        raise HTTPException(status_code=404, detail="user_not_found")
    if wants_proto(request) and pb_users:
        return resp_proto(pb_users.GetUserResponse(user=to_user(u)))
    return u


@router.put("/me", response_model=UserPublic)
async def update_me(
    request: Request,
    payload: UserUpdateMe | None = None,
    db: Session = Depends(get_db),
    current: User = Depends(get_current_user),
):
    if is_proto_content(request) and pb_users:
        req = await parse_request_proto(request, pb_users.UpdateMeRequest)
        if req.nickname:
            current.nickname = req.nickname
        if req.avatar_url:
            current.avatar_url = req.avatar_url
    else:
        if payload is not None:
            if payload.nickname is not None:
                current.nickname = payload.nickname
            if payload.avatar_url is not None:
                current.avatar_url = payload.avatar_url
    db.add(current)
    db.commit()
    db.refresh(current)
    if wants_proto(request) and pb_users:
        return resp_proto(pb_users.UpdateMeResponse(user=to_user(current)))
    return current
