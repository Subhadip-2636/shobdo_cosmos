from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy import func

from database import db
from models.point_transaction import PointTransaction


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
