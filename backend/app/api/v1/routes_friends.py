from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ...db.session import get_db
from ...models.friend import Friendship
from ...models.user import User
from ...schemas.friends import FriendAddRequest, FriendAcceptRequest
from ...services.security import get_current_user
from ...utils.proto_http import wants_proto, is_proto_content, resp_proto, parse_request_proto, try_import
from ...utils.proto_mapping import to_user_summary

pb_friends = try_import("app.pb.goodmeal.v1.friends_pb2")


router = APIRouter()


@router.get("/")
def list_friends(request: Request, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 查询所有已接受的好友关系，并返回好友的概要信息
    rels = db.query(Friendship).filter(
        ((Friendship.user_id_1 == current.id) | (Friendship.user_id_2 == current.id))
        & (Friendship.status == "accepted")
    ).all()
    ids = [r.user_id_1 if r.user_id_2 == current.id else r.user_id_2 for r in rels]
    if not ids:
        if wants_proto(request) and pb_friends:
            return resp_proto(pb_friends.ListFriendsResponse())
        return []
    users = db.query(User).filter(User.id.in_(ids)).all()
    if wants_proto(request) and pb_friends:
        return resp_proto(pb_friends.ListFriendsResponse(friends=[to_user_summary(u) for u in users]))
    return [{"id": u.id, "nickname": u.nickname, "avatar_url": u.avatar_url} for u in users]


@router.post("/add")
async def add_friend(request: Request, payload: FriendAddRequest | None = None, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 申请加好友：存一条对称关系记录（按大小排序）
    if is_proto_content(request) and pb_friends:
        req = await parse_request_proto(request, pb_friends.AddFriendRequest)
        target_id = req.user_id
    else:
        assert payload is not None
        target_id = payload.user_id
    if target_id == current.id:
        raise HTTPException(status_code=400, detail="cannot_add_self")
    uid1 = min(current.id, target_id)
    uid2 = max(current.id, target_id)
    exists = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
    if exists:
        raise HTTPException(status_code=400, detail="already_related")
    rel = Friendship(user_id_1=uid1, user_id_2=uid2, status="pending")
    db.add(rel)
    db.commit()
    if wants_proto(request) and pb_friends:
        return resp_proto(pb_friends.AddFriendResponse(message="request_sent"))
    return {"message": "request_sent"}


@router.post("/accept")
async def accept_friend(request: Request, payload: FriendAcceptRequest | None = None, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 接受好友请求：将 pending -> accepted
    if is_proto_content(request) and pb_friends:
        req = await parse_request_proto(request, pb_friends.AcceptFriendRequest)
        requester_id = req.requester_id
    else:
        assert payload is not None
        requester_id = payload.requester_id
    uid1 = min(current.id, requester_id)
    uid2 = max(current.id, requester_id)
    rel = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
    if not rel or rel.status != "pending":
        raise HTTPException(status_code=404, detail="request_not_found")
    rel.status = "accepted"
    db.add(rel)
    db.commit()
    if wants_proto(request) and pb_friends:
        return resp_proto(pb_friends.AcceptFriendResponse(message="accepted"))
    return {"message": "accepted"}


@router.delete("/{id}")
def delete_friend(id: int, request: Request, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 删除好友：从对称关系表中删除该对
    uid1 = min(current.id, id)
    uid2 = max(current.id, id)
    rel = db.query(Friendship).filter(Friendship.user_id_1 == uid1, Friendship.user_id_2 == uid2).first()
    if not rel:
        raise HTTPException(status_code=404, detail="relation_not_found")
    db.delete(rel)
    db.commit()
    if wants_proto(request) and pb_friends:
        return resp_proto(pb_friends.DeleteFriendResponse(message="deleted"))
    return {"message": "deleted"}
