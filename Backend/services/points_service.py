from sqlalchemy.dialects.postgresql import insert

from database import db
from models.point_transaction import PointTransaction


CATEGORY_REWARDS = {
    "কবিতা": 10,
    "গল্প": 15,
    "অনুগল্প": 12,
    "স্মৃতিকথা": 15,
}

FIRST_PUBLICATION_BONUS = 20


def award_publication_points(writing):
    """
    Add publication rewards to the current database transaction.

    The caller is responsible for committing or rolling back.
    Existing writings and repeat publication events must not be rewarded.
    """

    if writing is None:
        return 0

    if writing.publication_points_closed:
        return 0

    # Close eligibility on the first publication event, even when
    # the category is not eligible for publication rewards.
    writing.publication_points_closed = True

    category_points = CATEGORY_REWARDS.get(
        writing.category,
        0,
    )

    if category_points <= 0:
        return 0

    user_id = writing.user_id
    writing_id = writing.id

    if user_id is None or writing_id is None:
        raise ValueError(
            "Writing must have a user and database ID before rewards."
        )

    inserted_points = 0

    # Category-specific reward: one transaction per writing.
    category_statement = (
        insert(PointTransaction)
        .values(
            user_id=user_id,
            points=category_points,
            event_type="writing_publication",
            reference_key=f"writing:{writing_id}:publication_reward",
            description=f"Publication reward: {writing.category}",
        )
        .on_conflict_do_nothing(
            index_elements=["reference_key"],
        )
        .returning(PointTransaction.points)
    )

    category_result = db.session.execute(
        category_statement
    ).scalar_one_or_none()

    if category_result is not None:
        inserted_points += category_result

    # First eligible publication bonus: once per writer.
    first_publication_statement = (
        insert(PointTransaction)
        .values(
            user_id=user_id,
            points=FIRST_PUBLICATION_BONUS,
            event_type="first_publication",
            reference_key=f"writer:{user_id}:first_publication",
            description="First eligible publication bonus",
        )
        .on_conflict_do_nothing(
            index_elements=["reference_key"],
        )
        .returning(PointTransaction.points)
    )

    first_publication_result = db.session.execute(
        first_publication_statement
    ).scalar_one_or_none()

    if first_publication_result is not None:
        inserted_points += first_publication_result

    return inserted_points
