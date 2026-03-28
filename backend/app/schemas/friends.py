from pydantic import BaseModel


class FriendAddRequest(BaseModel):
    user_id: int


class FriendAcceptRequest(BaseModel):
    requester_id: int

