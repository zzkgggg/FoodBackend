from pydantic import BaseModel


class PostCreate(BaseModel):
    image_url: str
    quick_phrase: str
    visibility: str = "friends"  # 'friends' | 'group'
    target_group_id: int | None = None


class PostPublic(BaseModel):
    id: int
    user_id: int
    image_url: str
    quick_phrase: str
    visibility: str
    target_group_id: int | None = None

    class Config:
        from_attributes = True


class ReplyCreate(BaseModel):
    quick_reply: str
