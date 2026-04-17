from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class User(_message.Message):
    __slots__ = ("id", "nickname", "avatar_url", "total_points", "donations_count", "status", "created_at", "updated_at")
    ID_FIELD_NUMBER: _ClassVar[int]
    NICKNAME_FIELD_NUMBER: _ClassVar[int]
    AVATAR_URL_FIELD_NUMBER: _ClassVar[int]
    TOTAL_POINTS_FIELD_NUMBER: _ClassVar[int]
    DONATIONS_COUNT_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    id: int
    nickname: str
    avatar_url: str
    total_points: int
    donations_count: int
    status: str
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    def __init__(self, id: _Optional[int] = ..., nickname: _Optional[str] = ..., avatar_url: _Optional[str] = ..., total_points: _Optional[int] = ..., donations_count: _Optional[int] = ..., status: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class UserSummary(_message.Message):
    __slots__ = ("id", "nickname", "avatar_url", "total_points", "posts_count", "last_active_at")
    ID_FIELD_NUMBER: _ClassVar[int]
    NICKNAME_FIELD_NUMBER: _ClassVar[int]
    AVATAR_URL_FIELD_NUMBER: _ClassVar[int]
    TOTAL_POINTS_FIELD_NUMBER: _ClassVar[int]
    POSTS_COUNT_FIELD_NUMBER: _ClassVar[int]
    LAST_ACTIVE_AT_FIELD_NUMBER: _ClassVar[int]
    id: int
    nickname: str
    avatar_url: str
    total_points: int
    posts_count: int
    last_active_at: _timestamp_pb2.Timestamp
    def __init__(self, id: _Optional[int] = ..., nickname: _Optional[str] = ..., avatar_url: _Optional[str] = ..., total_points: _Optional[int] = ..., posts_count: _Optional[int] = ..., last_active_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class UserProfile(_message.Message):
    __slots__ = ("user", "posts_count")
    USER_FIELD_NUMBER: _ClassVar[int]
    POSTS_COUNT_FIELD_NUMBER: _ClassVar[int]
    user: User
    posts_count: int
    def __init__(self, user: _Optional[_Union[User, _Mapping]] = ..., posts_count: _Optional[int] = ...) -> None: ...

class Post(_message.Message):
    __slots__ = ("id", "user_id", "image_url", "quick_phrase", "created_at", "author", "replies_count")
    ID_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    IMAGE_URL_FIELD_NUMBER: _ClassVar[int]
    QUICK_PHRASE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_FIELD_NUMBER: _ClassVar[int]
    REPLIES_COUNT_FIELD_NUMBER: _ClassVar[int]
    id: int
    user_id: int
    image_url: str
    quick_phrase: str
    created_at: _timestamp_pb2.Timestamp
    author: UserSummary
    replies_count: int
    def __init__(self, id: _Optional[int] = ..., user_id: _Optional[int] = ..., image_url: _Optional[str] = ..., quick_phrase: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., author: _Optional[_Union[UserSummary, _Mapping]] = ..., replies_count: _Optional[int] = ...) -> None: ...

class PostReply(_message.Message):
    __slots__ = ("id", "post_id", "user_id", "quick_reply", "created_at", "author")
    ID_FIELD_NUMBER: _ClassVar[int]
    POST_ID_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    QUICK_REPLY_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    AUTHOR_FIELD_NUMBER: _ClassVar[int]
    id: int
    post_id: int
    user_id: int
    quick_reply: str
    created_at: _timestamp_pb2.Timestamp
    author: UserSummary
    def __init__(self, id: _Optional[int] = ..., post_id: _Optional[int] = ..., user_id: _Optional[int] = ..., quick_reply: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., author: _Optional[_Union[UserSummary, _Mapping]] = ...) -> None: ...
