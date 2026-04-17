from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class GetMyPointsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class GetMyPointsResponse(_message.Message):
    __slots__ = ("total_points", "donations_count")
    TOTAL_POINTS_FIELD_NUMBER: _ClassVar[int]
    DONATIONS_COUNT_FIELD_NUMBER: _ClassVar[int]
    total_points: int
    donations_count: int
    def __init__(self, total_points: _Optional[int] = ..., donations_count: _Optional[int] = ...) -> None: ...
