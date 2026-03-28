from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from ...db.session import get_db
from ...models.friend import Friendship
from ...models.post import Post, PostReply
from ...models.user import User
from ...schemas.posts import PostCreate, PostPublic, ReplyCreate
from ...services.points import on_post_created, on_reply_created
from ...services.security import get_current_user
from ...services.timeline import fanout_post_to_users, get_feed_ids
from ...utils.proto_http import wants_proto, is_proto_content, resp_proto, parse_request_proto, try_import
from ...utils.proto_mapping import to_post, visibility_enum_to_str

pb_posts = try_import("app.pb.goodmeal.v1.posts_pb2")


router = APIRouter()


@router.post("/", response_model=PostPublic)
async def create_post(request: Request, payload: PostCreate | None = None, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 创建帖子，提交事务后将 postId 写扩散到好友的 Redis 时间线
    if is_proto_content(request) and pb_posts:
        req = await parse_request_proto(request, pb_posts.CreatePostRequest)
        visibility = visibility_enum_to_str(int(req.visibility))
        p = Post(user_id=current.id, image_url=req.image_url, quick_phrase=req.quick_phrase, visibility=visibility, target_group_id=(req.target_group_id or None))
    else:
        assert payload is not None
        p = Post(user_id=current.id, image_url=payload.image_url, quick_phrase=payload.quick_phrase, visibility=payload.visibility, target_group_id=payload.target_group_id)
    db.add(p)
    on_post_created(db, current)
    db.commit()
    db.refresh(p)
    # fan-out to friends
    rels = db.query(Friendship).filter(
        ((Friendship.user_id_1 == current.id) | (Friendship.user_id_2 == current.id)) & (Friendship.status == "accepted")
    ).all()
    friend_ids = [r.user_id_1 if r.user_id_2 == current.id else r.user_id_2 for r in rels]
    if friend_ids:
        fanout_post_to_users(p.id, friend_ids)
    if wants_proto(request) and pb_posts:
        return resp_proto(pb_posts.CreatePostResponse(post=to_post(p)))
    return p


@router.get("/feed", response_model=list[PostPublic])
def feed(request: Request, db: Session = Depends(get_db), current: User = Depends(get_current_user), offset: int = 0, limit: int = 20):
    # 先从 Redis 获取 ID，再通过 SQL IN 一次性水合
    # Redis timeline ids -> hydrate via IN query
    ids = get_feed_ids(current.id, offset=offset, limit=limit)
    if not ids:
        if wants_proto(request) and pb_posts:
            return resp_proto(pb_posts.FeedResponse())
        return []
    posts = db.query(Post).filter(Post.id.in_(ids)).all()
    # keep client order by ids sequence
    pmap = {p.id: p for p in posts}
    if wants_proto(request) and pb_posts:
        return resp_proto(pb_posts.FeedResponse(posts=[to_post(pmap[i]) for i in ids if i in pmap]))
    return [pmap[i] for i in ids if i in pmap]


@router.get("/{post_id}", response_model=PostPublic)
def get_post(post_id: int, request: Request, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="not_found")
    if wants_proto(request) and pb_posts:
        return resp_proto(pb_posts.GetPostResponse(post=to_post(p)))
    return p


@router.post("/{post_id}/reply")
async def reply_post(post_id: int, request: Request, payload: ReplyCreate | None = None, db: Session = Depends(get_db), current: User = Depends(get_current_user)):
    # 创建快捷回复并进行积分处理
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="post_not_found")
    if is_proto_content(request) and pb_posts:
        req = await parse_request_proto(request, pb_posts.ReplyPostRequest)
        quick_reply = req.quick_reply
    else:
        assert payload is not None
        quick_reply = payload.quick_reply
    r = PostReply(post_id=post_id, user_id=current.id, quick_reply=quick_reply)
    db.add(r)
    on_reply_created(db, current)
    db.commit()
    if wants_proto(request) and pb_posts:
        return resp_proto(pb_posts.ReplyPostResponse(message="ok"))
    return {"message": "ok"}
