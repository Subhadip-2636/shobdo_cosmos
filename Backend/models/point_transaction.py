from datetime import datetime, timezone

from database import db


def utc_now():
    return datetime.now(timezone.utc)


class PointTransaction(db.Model):

    __tablename__ = "point_transactions"

    __table_args__ = (

        db.UniqueConstraint(
            "reference_key",
            name="uq_point_transactions_reference_key",
        ),

        db.CheckConstraint(
            "points <> 0",
            name="ck_point_transactions_nonzero_points",
        ),

        db.Index(
            "ix_point_transactions_user_created_at",
            "user_id",
            "created_at",
        ),

    )

    # Primary key
    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    # Writer receiving or losing points
    # RESTRICT protects the transaction history.
    user_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    # Positive = awarded; negative = deducted.
    points = db.Column(
        db.Integer,
        nullable=False,
    )

    # Examples: first_publication, challenge_completion.
    event_type = db.Column(
        db.String(50),
        nullable=False,
    )

    # Unique idempotency key for the reward event.
    reference_key = db.Column(
        db.String(255),
        nullable=False,
    )

    # Human-readable explanation.
    description = db.Column(
        db.String(255),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        lazy="joined",
    )

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "points": self.points,
            "event_type": self.event_type,
            "reference_key": self.reference_key,
            "description": self.description,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            ),
        }

    def __repr__(self):

        return (
            f"<PointTransaction "
            f"id={self.id} "
            f"user_id={self.user_id} "
            f"points={self.points} "
            f"event_type={self.event_type}>"
        )
