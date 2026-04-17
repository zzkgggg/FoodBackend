# Goodmeal gRPC API (v1)

Base Address: `0.0.0.0:50051`
Package: `goodmeal.v1`

Metadata
- `authorization: Bearer <JWT>` for authenticated endpoints.

## HealthService
- `Check(HealthCheckRequest) -> HealthCheckResponse { status: "SERVING" | "NOT_SERVING" }`

## AuthService
- `GetCode(GetCodeRequest{ phone?, email? }) -> GetCodeResponse{ message }`
- `Register(RegisterRequest{ phone?, email?, code?, password?, nickname? }) -> TokenResponse{ access_token, token_type }`
- `Login(LoginRequest{ phone?, email?, code?, password? }) -> TokenResponse`
- `Logout(LogoutRequest) -> LogoutResponse{ message }`

## UsersService
- `GetUser(GetUserRequest{ id }) -> GetUserResponse{ User }`
- `UpdateMe(UpdateMeRequest{ nickname?, avatar_url? }) -> UpdateMeResponse{ User }`
- `GetMyProfile(GetMyProfileRequest) -> GetMyProfileResponse{ UserProfile }`

## FriendsService
- `ListFriends(ListFriendsRequest) -> ListFriendsResponse{ repeated UserSummary }`
- `AddFriend(AddFriendRequest{ user_id }) -> AddFriendResponse{ message }`
- `AcceptFriend(AcceptFriendRequest{ requester_id }) -> AcceptFriendResponse{ message }`
- `DeleteFriend(DeleteFriendRequest{ user_id }) -> DeleteFriendResponse{ message }`

## PostsService
- `CreatePost(CreatePostRequest{ image_url, quick_phrase }) -> CreatePostResponse{ Post }`
- `Feed(FeedRequest{ offset, limit }) -> FeedResponse{ repeated Post }`
- `GetPost(GetPostRequest{ post_id }) -> GetPostResponse{ Post }`
- `ListReplies(ListRepliesRequest{ post_id, offset, limit }) -> ListRepliesResponse{ repeated PostReply }`
- `ReplyPost(ReplyPostRequest{ post_id, quick_reply }) -> ReplyPostResponse{ message }`

## MediaService
- `UploadImage(UploadImageRequest{ content, filename, content_type }) -> UploadImageResponse{ image_url, storage_key, local_path }`

## PointsService
- `GetMyPoints(GetMyPointsRequest) -> GetMyPointsResponse{ total_points, donations_count }`

Notes
- Protos live in `proto/goodmeal/v1/*.proto`.
- Generate stubs via `python backend/scripts/gen_protos.py`.
- `Post` 现已包含作者摘要 `author` 与 `replies_count`，便于 Feed 卡片直接渲染。
- `UserSummary` 现已包含 `total_points`、`posts_count`、`last_active_at`，便于好友列表直接展示扩展信息。
- See `backend/app/utils/proto_mapping.py` for ORM -> protobuf mapping.
