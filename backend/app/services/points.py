from __future__ import annotations

from datetime import date
from sqlalchemy.orm import Session
from ..core.config import settings
from ..models.points_log import DailyActivity, PointsLog
from ..models.donation import Donation
from ..models.user import User


def _day_key() -> str:
    # 以 YYYY-MM-DD 作为每日唯一键，便于统计与封顶
    return date.today().strftime("%Y-%m-%d")


def _get_or_create_daily(db: Session, user_id: int) -> DailyActivity:
    d = db.query(DailyActivity).filter(DailyActivity.user_id == user_id, DailyActivity.day_key == _day_key()).first()
    if not d:
        d = DailyActivity(user_id=user_id, day_key=_day_key())
        db.add(d)
        db.flush()
    return d


def _log_points(db: Session, user: User, change: int, reason: str, related_id: int | None = None) -> None:
    # 记录积分流水并更新冗余合计
    db.add(PointsLog(user_id=user.id, points_change=change, reason=reason, related_entity_id=related_id))
    user.total_points += change


def _maybe_convert_to_donation(db: Session, user: User) -> None:
    # 到达阈值则自动扣减积分并新增捐赠记录，可拓展为 MQ 异步处理
    threshold = settings.love_meal_threshold
    while user.total_points >= threshold:
        user.total_points -= threshold
        donation = Donation(user_id=user.id, points_deducted=threshold)
        db.add(donation)
        db.flush()
        _log_points(db, user, -threshold, "donation_deduct", related_id=donation.id)
        user.donations_count += 1


def on_post_created(db: Session, user: User) -> None:
    daily = _get_or_create_daily(db, user.id)
    if daily.posts_count == 0:
        _log_points(db, user, settings.points_first_post_daily, "daily_checkin")
        _maybe_convert_to_donation(db, user)
    daily.posts_count += 1


def on_reply_created(db: Session, user: User) -> None:
    daily = _get_or_create_daily(db, user.id)
    if daily.replies_count < settings.points_reply_daily_cap:
        _log_points(db, user, settings.points_reply, "reply")
        _maybe_convert_to_donation(db, user)
    daily.replies_count += 1
