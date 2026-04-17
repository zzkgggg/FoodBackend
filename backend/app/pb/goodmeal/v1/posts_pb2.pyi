from goodmeal.v1 import common_pb2 as _common_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CreatePostRequest(_message.Message):
    __slots__ = ("image_url", "quick_phrase")
    IMAGE_URL_FIELD_NUMBER: _ClassVar[int]
    QUICK_PHRASE_FIELD_NUMBER: _ClassVar[int]
    image_url: str
    quick_phrase: str
    def __init__(self, image_url: _Optional[str] = ..., quick_phrase: _Optional[str] = ...) -> None: ...

class CreatePostResponse(_message.Message):
    __slots__ = ("post",)
    POST_FIELD_NUMBER: _ClassVar[int]
    post: _common_pb2.Post
    def __init__(self, post: _Optional[_Union[_common_pb2.Post, _Mapping]] = ...) -> None: ...

class FeedRequest(_message.Message):
    __slots__ = ("offset", "limit")
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    offset: int
    limit: int
    def __init__(self, offset: _Optional[int] = ..., limit: _Optional[int] = ...) -> None: ...

class FeedResponse(_message.Message):
    __slots__ = ("posts",)
    POSTS_FIELD_NUMBER: _ClassVar[int]
    posts: _containers.RepeatedCompositeFieldContainer[_common_pb2.Post]
    def __init__(self, posts: _Optional[_Iterable[_Union[_common_pb2.Post, _Mapping]]] = ...) -> None: ...

class GetPostRequest(_message.Message):
    __slots__ = ("post_id",)
    POST_ID_FIELD_NUMBER: _ClassVar[int]
    post_id: int
    def __init__(self, post_id: _Optional[int] = ...) -> None: ...

class GetPostResponse(_message.Message):
    __slots__ = ("post",)
    POST_FIELD_NUMBER: _ClassVar[int]
    post: _common_pb2.Post
    def __init__(self, post: _Optional[_Union[_common_pb2.Post, _Mapping]] = ...) -> None: ...

class ListRepliesRequest(_message.Message):
    __slots__ = ("post_id", "offset", "limit")
    POST_ID_FIELD_NUMBER: _ClassVar[int]
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    post_id: int
    offset: int
    limit: int
    def __init__(self, post_id: _Optional[int] = ..., offset: _Optional[int] = ..., limit: _Optional[int] = ...) -> None: ...

class ListRepliesResponse(_message.Message):
    __slots__ = ("replies",)
    REPLIES_FIELD_NUMBER: _ClassVar[int]
    replies: _containers.RepeatedCompositeFieldContainer[_common_pb2.PostReply]
    def __init__(self, replies: _Optional[_Iterable[_Union[_common_pb2.PostReply, _Mapping]]] = ...) -> None: ...

class ReplyPostRequest(_message.Message):
    __slots__ = ("post_id", "quick_reply")
    POST_ID_FIELD_NUMBER: _ClassVar[int]
    QUICK_REPLY_FIELD_NUMBER: _ClassVar[int]
    post_id: int
    quick_reply: str
    def __init__(self, post_id: _Optional[int] = ..., quick_reply: _Optional[str] = ...) -> None: ...

class ReplyPostResponse(_message.Message):
    __slots__ = ("message",)
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    message: str
    def __init__(self, message: _Optional[str] = ...) -> None: ...
