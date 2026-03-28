from pydantic import BaseModel


class UserPublic(BaseModel):
    id: int
    nickname: str | None = None
    avatar_url: str | None = None
    total_points: int
    donations_count: int

    class Config:
        from_attributes = True


class UserUpdateMe(BaseModel):
    nickname: str | None = None
    avatar_url: str | None = None
