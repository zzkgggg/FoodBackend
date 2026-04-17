# 架构概览

本文档描述当前仓库中已经落地的实际架构，以代码实现为准。

## 项目形态

当前项目是一个 Monorepo，主要包含以下部分：

- `backend/`
  - Python gRPC 后端服务
  - 使用 SQLAlchemy 操作 MySQL
  - 使用 Redis 维护好友动态时间线
- `frontend/`
  - iOS SwiftUI 客户端原型
  - 当前以页面与本地 Mock 数据为主
- `proto/`
  - gRPC 接口协议定义
  - 作为前后端通信契约的单一事实来源
- `docs/`
  - 项目文档与 API 说明

## 当前实际对外接口

后端当前仅通过 gRPC 对外提供服务。

- gRPC 服务入口：`backend/app/grpc_server.py`
- 默认监听地址：`0.0.0.0:50051`
- 协议定义目录：`proto/goodmeal/v1/`

注意：

- `backend/app/main.py` 中虽然保留了 FastAPI 应用对象，但目前仅作为占位，不注册任何 HTTP 路由
- 当前代码实现应视为 “gRPC-only backend”

## 后端分层

后端整体采用较轻量的分层方式，核心结构如下：

### 1. 接口层

文件：

- `backend/app/grpc_server.py`

职责：

- 注册并启动 gRPC Server
- 实现各个 gRPC Service
- 从 metadata 中解析 `Bearer JWT`
- 调用数据库与业务服务完成请求处理

当前已实现的服务包括：

- `AuthService`
- `UsersService`
- `FriendsService`
- `PostsService`
- `PointsService`
- `HealthService`

### 2. 协议层

文件：

- `proto/goodmeal/v1/*.proto`
- `backend/scripts/gen_protos.py`
- `backend/app/utils/proto_mapping.py`

职责：

- 使用 `.proto` 文件定义接口、请求结构、响应结构
- 通过脚本生成 Python gRPC stub
- 在 ORM 模型与 protobuf 消息之间做映射转换

说明：

- `proto/` 是接口契约源头
- `backend/app/pb/` 为生成产物目录

### 3. 配置层

文件：

- `backend/app/core/config.py`

职责：

- 统一管理应用配置
- 通过环境变量读取数据库、Redis、JWT、积分规则等参数

当前配置项包括：

- 应用基础配置
- MySQL 连接配置
- Redis 连接配置
- JWT 密钥配置
- 积分与爱心餐兑换阈值配置
- 预留的 COS 对象存储配置

### 4. 数据访问层

文件：

- `backend/app/db/base.py`
- `backend/app/db/session.py`

职责：

- 定义 SQLAlchemy Base
- 创建数据库 engine 与 session
- 为每次请求提供独立数据库会话

说明：

- 当前数据库使用 MySQL
- 驱动为 `PyMySQL`
- 连接字符集使用 `utf8mb4`

### 5. 模型层

目录：

- `backend/app/models/`

核心模型包括：

- `User`
  - 用户基础信息
  - 总积分
  - 爱心餐累计次数
- `Friendship`
  - 好友关系
  - 好友请求状态
- `Post`
  - 用户发帖
- `PostReply`
  - 帖子快捷回复
- `PointsLog`
  - 积分流水
- `DailyActivity`
  - 每日发帖/回复统计
- `Donation`
  - 爱心餐兑换记录

这些模型共同构成当前业务主数据。

### 6. 业务服务层

目录：

- `backend/app/services/`

当前主要服务包括：

- `points.py`
  - 处理首次发帖积分
  - 处理回复积分
  - 处理每日封顶
  - 达到阈值时自动兑换爱心餐
- `timeline.py`
  - 将新帖写入好友时间线
  - 从 Redis 中读取 Feed 帖子 ID
- `redis_client.py`
  - 提供 Redis 客户端连接

## 当前核心业务模块

### 认证模块

服务：

- `AuthService`

能力：

- 获取验证码占位接口 `GetCode`
- 注册 `Register`
- 登录 `Login`
- 登出 `Logout`

当前实现特点：

- 使用 JWT 作为登录态凭证
- gRPC 认证通过 metadata 中的 `authorization: Bearer <token>` 传递
- 当前代码中未真正校验短信/邮箱验证码，也未启用完整密码校验流程，属于精简实现

### 用户模块

服务：

- `UsersService`

能力：

- 查询用户 `GetUser`
- 更新当前用户资料 `UpdateMe`

### 好友模块

服务：

- `FriendsService`

能力：

- 好友列表 `ListFriends`
- 发起好友申请 `AddFriend`
- 接受好友申请 `AcceptFriend`
- 删除好友 `DeleteFriend`

当前数据建模特点：

- 好友关系为对称关系
- 存储时强制 `user_id_1 < user_id_2`
- 通过唯一索引避免重复关系

### 动态模块

服务：

- `PostsService`

能力：

- 发帖 `CreatePost`
- 获取 Feed `Feed`
- 查询单帖 `GetPost`
- 快捷回复 `ReplyPost`

当前实现特点：

- 发帖成功后写入 MySQL
- 同时为用户加积分
- 然后将帖子 ID fanout 到好友的 Redis 时间线
- Feed 查询先从 Redis 取帖子 ID，再到 MySQL 中回查帖子详情

### 积分模块

服务：

- `PointsService`

能力：

- 查询我的积分 `GetMyPoints`

积分规则当前由配置项控制，主要包括：

- 每日首次发帖加分
- 每次回复加分
- 回复每日封顶
- 达到阈值自动兑换爱心餐

## 数据流

当前后端核心数据流如下：

### 1. 登录与鉴权

1. 客户端调用 `Register` 或 `Login`
2. 服务端生成 JWT 并返回
3. 客户端后续请求通过 gRPC metadata 传递 `Bearer token`
4. 服务端在 `grpc_server.py` 中解析 token 并加载当前用户

### 2. 发帖流程

1. 客户端调用 `PostsService.CreatePost`
2. 服务端校验当前用户身份
3. 将帖子写入 MySQL
4. 调用积分服务处理首次发帖奖励
5. 查询好友列表
6. 将帖子 ID 写入好友 Redis 时间线
7. 返回帖子详情

### 3. Feed 获取流程

1. 客户端调用 `PostsService.Feed`
2. 服务端从 Redis 时间线读取帖子 ID 列表
3. 再从 MySQL 查询帖子详情
4. 按时间线顺序组装后返回

### 4. 回复流程

1. 客户端调用 `PostsService.ReplyPost`
2. 服务端写入回复记录
3. 调用积分服务处理回复积分
4. 如达到兑换阈值则自动生成爱心餐记录

## 存储架构

### MySQL

MySQL 存储业务主数据，包括：

- 用户信息
- 好友关系
- 帖子与回复
- 积分流水
- 每日活跃统计
- 爱心餐兑换记录

### Redis

Redis 当前主要用于时间线缓存：

- Key 形式：`gm:timeline:{user_id}`
- 结构：Sorted Set
- Member：`post_id`
- Score：发帖时间戳

这种设计属于典型的“写扩散，读聚合”模式。

## 前端现状

前端位于 `frontend/FoodDiscovery/`，为 iOS SwiftUI 应用。

当前结构大致分为：

- App 入口层
  - `FoodDiscoveryApp.swift`
  - `ContentView.swift`
- 页面层
  - `Views/` 下的欢迎页、登录页、动态页、好友页、个人页等
- 本地模型层
  - `Models/FoodSharingModels.swift`
- 内核管理层
  - `FDKernel/` 下的用户、登录、KV、DB 等管理器

当前前端实现特点：

- 以 UI 展示与交互原型为主
- 大量数据仍使用本地 Mock
- 尚未看到完整的 gRPC 联调代码闭环

因此，当前仓库的“后端完成度”高于“前端接入完成度”。

## 初始化与运行链路

后端本地运行步骤如下：

1. 配置环境变量
   - 参考 `backend/.env.example`
2. 安装依赖
   - `pip install -r backend/requirements.txt`
3. 初始化数据库
   - `python backend/scripts/init_db.py`
4. 生成 protobuf 代码
   - `python backend/scripts/gen_protos.py`
5. 启动 gRPC 服务
   - 在 `backend/` 目录执行 `python -m app.grpc_server`

## 测试现状

当前后端测试位于 `backend/tests/`，主要覆盖：

- gRPC 基础服务可用性
- Health Check 服务

代表文件：

- `backend/tests/test_grpc_basic.py`
- `backend/tests/test_health.py`

## 当前边界与未落地项

以下内容在仓库中仍属于占位、规划或未完整实现状态：

- FastAPI HTTP 接口
- watchOS 客户端
- 完整验证码校验链路
- 图片上传与对象存储正式接入
- 推送/APNs
- 风控体系
- 群组相关完整业务落地

## 总结

当前项目的实际架构可以概括为：

- 一个以 gRPC 为唯一对外接口的 Python 后端
- 使用 MySQL 保存主业务数据
- 使用 Redis 维护好友动态 Feed
- 使用 Proto 统一接口契约
- 配套一个仍处于原型阶段的 iOS SwiftUI 客户端

这是一个“协议优先、后端先行、前端逐步接入”的项目结构。
