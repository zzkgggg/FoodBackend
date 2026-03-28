from pydantic import BaseModel


class GroupCreate(BaseModel):
    name: str


class GroupPublic(BaseModel):
    id: int
    name: str
    owner_id: int

    class Config:
        from_attributes = True


class GroupMemberAdd(BaseModel):
    user_id: int

