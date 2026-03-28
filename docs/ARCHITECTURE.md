# 架构概览

组件
- iOS App（SwiftUI）
  - 模块：登录/注册、好友动态、发布分享、个人主页
  - 本地存储：SQLite 简单缓存（可选）
  - 推送：占位，未来可接入 APNs + 通知扩展展示动画/音效
- watchOS App（WatchKit/SwiftUI）
  - 核心：快速发布、快捷回复、展示通知
  - 与 iOS 通信：WCSession（占位）
- 后端（FastAPI + MySQL）
  - 模块：认证、用户/好友、群组、分享、积分
  - 扩展点：图片存储、验证码网关、推送服务、风控

数据流
- iOS/Watch -> Backend：REST API（Bearer JWT）
- Backend -> iOS/Watch：通知/推送由第三方（APNs）承载（此处为占位）

数据库要点（MySQL）
- user：基本信息与积分、爱心餐计数
- friend_relation：好友请求与状态
- group/group_member：群组与成员
- post/post_reply：分享与快捷回复
- points_ledger/daily_activity：积分流水与日统计

积分规则（可配置）
- 每日首次发帖 +50 分
- 每次快捷回复 +5 分（每日封顶 20 分）
- 每满 500 分自动转化一份爱心餐并扣减积分

