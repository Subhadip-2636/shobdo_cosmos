from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import func

from database import db
from models.point_transaction import PointTransaction
from models.user import User

points_bp = Blueprint(
    "points",
    __name__,
    url_prefix="/api/points",
)


def get_current_user_id():
    identity = get_jwt_identity()

    try:
        return int(identity)
    except (TypeError, ValueError):
        return None


@points_bp.get("")
@jwt_required()
def get_points_summary():
    user_id = get_current_user_id()

    if user_id is None:
        return jsonify({
            "success": False,
            "message": "Invalid authenticated user.",
        }), 401

    balance = (
        db.session.query(
            func.coalesce(
                func.sum(PointTransaction.points),
                0,
            )
        )
        .filter(PointTransaction.user_id == user_id)
        .scalar()
    )

    total_earned = (
        db.session.query(
            func.coalesce(
                func.sum(PointTransaction.points),
                0,
            )
        )
        .filter(
            PointTransaction.user_id == user_id,
            PointTransaction.points > 0,
        )
        .scalar()
    )

    total_spent = (
        db.session.query(
            func.coalesce(
                func.sum(PointTransaction.points),
                0,
            )
        )
        .filter(
            PointTransaction.user_id == user_id,
            PointTransaction.points < 0,
        )
        .scalar()
    )

    return jsonify({
        "success": True,
        "points": {
            "balance": int(balance),
            "total_earned": int(total_earned),
            "total_spent": abs(int(total_spent)),
        },
    }), 200


@points_bp.get("/transactions")
@jwt_required()
def get_point_transactions():
    user_id = get_current_user_id()

    if user_id is None:
        return jsonify({
            "success": False,
            "message": "Invalid authenticated user.",
        }), 401

    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=20, type=int)

    if page is None or page < 1:
        page = 1

    if per_page is None or per_page < 1:
        per_page = 20

    per_page = min(per_page, 100)

    query = PointTransaction.query.filter(
        PointTransaction.user_id == user_id
    ).order_by(
        PointTransaction.created_at.desc(),
        PointTransaction.id.desc(),
    )

    pagination = query.paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )

    return jsonify({
        "success": True,
        "transactions": [
            transaction.to_dict()
            for transaction in pagination.items
        ],
        "pagination": {
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    }), 200

@points_bp.get("/leaderboard")
def get_points_leaderboard():
    period = request.args.get(
        "period",
        default="all_time",
        type=str,
    ).strip().lower()

    valid_periods = {
        "all_time",
        "monthly",
        "weekly",
    }

    if period not in valid_periods:
        return jsonify({
            "success": False,
            "message": "Invalid leaderboard period.",
            "valid_periods": list(valid_periods),
        }), 400

    now = datetime.now(timezone.utc)
    period_start = None

    if period == "monthly":
        period_start = now.replace(
            day=1,
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

    elif period == "weekly":
        period_start = (
            now.replace(
                hour=0,
                minute=0,
                second=0,
                microsecond=0,
            )
            - timedelta(days=now.weekday())
        )

    query = (
        db.session.query(
            User.id.label("user_id"),
            User.name.label("name"),
            User.username.label("username"),
            User.avatar_url.label("avatar_url"),
            func.sum(
                PointTransaction.points
            ).label("points"),
        )
        .join(
            PointTransaction,
            PointTransaction.user_id == User.id,
        )
        .filter(
            User.is_active.is_(True),
            PointTransaction.points > 0,
        )
    )

    if period_start is not None:
        query = query.filter(
            PointTransaction.created_at >= period_start
        )

    results = (
        query
        .group_by(
            User.id,
            User.name,
            User.username,
            User.avatar_url,
        )
        .order_by(
            func.sum(PointTransaction.points).desc(),
            User.id.asc(),
        )
        .limit(100)
        .all()
    )

    leaderboard = []
    previous_points = None
    current_rank = 0

    for position, writer in enumerate(results, start=1):
        points = int(writer.points)

        if points != previous_points:
            current_rank = position

        leaderboard.append({
            "rank": current_rank,
            "user_id": writer.user_id,
            "name": writer.name,
            "username": writer.username,
            "avatar_url": writer.avatar_url,
            "points": points,
        })

        previous_points = points

    return jsonify({
        "success": True,
        "period": period,
        "leaderboard": leaderboard,
        "total_writers": len(leaderboard),
        "updated_at": now.isoformat(),
    }), 200
