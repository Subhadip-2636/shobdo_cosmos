# =========================================================
# SHOBDO TRENDING ROUTES
# =========================================================

from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from sqlalchemy import func
from sqlalchemy.orm import joinedload

from database import db
from models.comment import Comment
from models.like import Like
from models.repost import Repost
from models.tag import Tag, writing_tags
from models.user import User
from models.writing import Writing


# =========================================================
# BLUEPRINT
# =========================================================

trending_bp = Blueprint(
    "trending",
    __name__,
    url_prefix="/api/trending",
)


# =========================================================
# CONSTANTS
# =========================================================

DEFAULT_LIMIT = 8

MAX_LIMIT = 20

DEFAULT_PERIOD_DAYS = 7

ALLOWED_PERIODS = {
    1,
    7,
    30,
    90,
}


# =========================================================
# HELPERS
# =========================================================

def error_response(
    message,
    status_code=400,
):

    return (
        jsonify({
            "success": False,
            "message": message,
        }),
        status_code,
    )


# =========================================================


def parse_limit():

    try:

        limit = int(
            request.args.get(
                "limit",
                DEFAULT_LIMIT,
            )
        )

    except (
        TypeError,
        ValueError,
    ):

        limit = DEFAULT_LIMIT


    return min(
        max(
            limit,
            1,
        ),
        MAX_LIMIT,
    )


# =========================================================


def parse_period_days():

    raw_period = (
        request.args.get(
            "period",
            str(
                DEFAULT_PERIOD_DAYS
            ),
        )
        or ""
    ).strip().lower()


    if raw_period in {
        "all",
        "all-time",
        "all_time",
    }:

        return None


    try:

        period_days = int(
            raw_period
        )

    except (
        TypeError,
        ValueError,
    ):

        period_days = (
            DEFAULT_PERIOD_DAYS
        )


    if (
        period_days
        not in
        ALLOWED_PERIODS
    ):

        period_days = (
            DEFAULT_PERIOD_DAYS
        )


    return period_days


# =========================================================
# BUILD TRENDING ENGAGEMENT SUBQUERIES
# =========================================================

def build_trending_engagement_subqueries(
    cutoff,
):

    # -----------------------------------------------------
    # RECENT LIKES
    # -----------------------------------------------------

    likes_query = (
        db.session.query(
            Like.writing_id.label(
                "writing_id"
            ),
            func.count(
                Like.id
            ).label(
                "likes_count"
            ),
        )
        .filter(
            Like.created_at >= cutoff
        )
        .group_by(
            Like.writing_id
        )
        .subquery()
    )


    # -----------------------------------------------------
    # RECENT TOP-LEVEL COMMENTS
    # Replies are intentionally excluded.
    # -----------------------------------------------------

    comments_query = (
        db.session.query(
            Comment.writing_id.label(
                "writing_id"
            ),
            func.count(
                Comment.id
            ).label(
                "comments_count"
            ),
        )
        .filter(
            Comment.created_at >= cutoff,
            Comment.parent_id.is_(None),
        )
        .group_by(
            Comment.writing_id
        )
        .subquery()
    )


    # -----------------------------------------------------
    # RECENT REPOSTS
    # Removed reposts are automatically excluded because
    # the repost records are physically deleted.
    # -----------------------------------------------------

    reposts_query = (
        db.session.query(
            Repost.writing_id.label(
                "writing_id"
            ),
            func.count(
                Repost.id
            ).label(
                "reposts_count"
            ),
        )
        .filter(
            Repost.created_at >= cutoff
        )
        .group_by(
            Repost.writing_id
        )
        .subquery()
    )


    return (
        likes_query,
        comments_query,
        reposts_query,
    )


# =========================================================


# =========================================================
# BUILD TRENDING QUERY
# =========================================================

def build_trending_query(
    period_days,
):

    query = (
        db.session.query(
            Tag.id.label(
                "tag_id"
            ),
            Tag.name.label(
                "tag_name"
            ),
            db.func.count(
                db.distinct(
                    Writing.id
                )
            ).label(
                "writings_count"
            ),
            db.func.max(
                Writing.published_at
            ).label(
                "latest_published_at"
            ),
        )

        .select_from(
            Tag
        )

        .join(
            writing_tags,
            writing_tags.c.tag_id
            ==
            Tag.id,
        )

        .join(
            Writing,
            Writing.id
            ==
            writing_tags.c.writing_id,
        )

        .filter(
            Writing.status
            ==
            "published"
        )
    )


    if (
        period_days
        is not None
    ):

        cutoff = (
            datetime.now(
                timezone.utc
            )
            -
            timedelta(
                days=period_days
            )
        )


        query = query.filter(
            Writing.published_at
            >=
            cutoff
        )


    return (
        query
        .group_by(
            Tag.id,
            Tag.name,
        )
    )


# =========================================================
# SERIALIZE TRENDING TOPIC
# =========================================================

def serialize_topic(
    row,
    rank,
):

    tag_name = str(
        row.tag_name
        or ""
    )


    writings_count = int(
        row.writings_count
        or 0
    )


    latest_published_at = (
        row.latest_published_at
    )


    return {

        "rank":
            rank,

        "id":
            row.tag_id,

        "name":
            tag_name,

        "hashtag":
            f"#{tag_name}",

        "writings_count":
            writings_count,

        "latest_published_at":
            (
                latest_published_at
                .isoformat()

                if latest_published_at

                else None
            ),

    }


# =========================================================
# GET TRENDING TOPICS
#
# GET /api/trending/topics
#
# Examples:
#
# /api/trending/topics
#
# /api/trending/topics?limit=5
#
# /api/trending/topics?period=7
#
# /api/trending/topics?period=30&limit=10
#
# /api/trending/topics?period=all
# =========================================================

@trending_bp.route(
    "/topics",
    methods=["GET"],
)
def get_trending_topics():

    try:

        limit = (
            parse_limit()
        )


        period_days = (
            parse_period_days()
        )


        query = (
            build_trending_query(
                period_days
            )
        )


        rows = (
            query
            .order_by(
                db.desc(
                    "writings_count"
                ),
                db.desc(
                    "latest_published_at"
                ),
                Tag.name.asc(),
            )
            .limit(
                limit
            )
            .all()
        )


        # =================================================
        # FALLBACK
        #
        # If no hashtags have been used during the selected
        # recent period, use all-time published hashtag data.
        # =================================================

        fallback_used = False


        if (
            not rows
            and
            period_days is not None
        ):

            fallback_used = True


            rows = (
                build_trending_query(
                    None
                )
                .order_by(
                    db.desc(
                        "writings_count"
                    ),
                    db.desc(
                        "latest_published_at"
                    ),
                    Tag.name.asc(),
                )
                .limit(
                    limit
                )
                .all()
            )


        topics = [

            serialize_topic(
                row,
                index + 1,
            )

            for index, row
            in enumerate(
                rows
            )

        ]


        return jsonify({

            "success":
                True,

            "period_days":
                period_days,

            "fallback_used":
                fallback_used,

            "limit":
                limit,

            "total":
                len(
                    topics
                ),

            "topics":
                topics,

        }), 200


    except Exception as error:

        print(
            "GET TRENDING TOPICS ERROR:",
            error,
        )


        return error_response(
            "Unable to load trending topics.",
            500,
        )


# =========================================================
# GET ONE TAG SUMMARY
#
# GET /api/trending/topics/<tag_name>
# =========================================================

@trending_bp.route(
    "/topics/<path:tag_name>",
    methods=["GET"],
)
def get_topic_summary(
    tag_name,
):

    try:

        normalized_name = (
            str(
                tag_name
                or ""
            )
            .strip()
        )


        if normalized_name.startswith(
            "#"
        ):

            normalized_name = (
                normalized_name[
                    1:
                ]
                .strip()
            )


        if not normalized_name:

            return error_response(
                "Tag name is required.",
                400,
            )


        tag = (
            Tag.query
            .filter(
                db.func.lower(
                    Tag.name
                )
                ==
                normalized_name.lower()
            )
            .first()
        )


        if tag is None:

            return error_response(
                "Tag not found.",
                404,
            )


        published_count = (
            db.session.query(
                db.func.count(
                    db.distinct(
                        Writing.id
                    )
                )
            )
            .select_from(
                Writing
            )
            .join(
                writing_tags,
                writing_tags.c.writing_id
                ==
                Writing.id,
            )
            .filter(
                writing_tags.c.tag_id
                ==
                tag.id,
                Writing.status
                ==
                "published",
            )
            .scalar()
            or 0
        )


        latest_writing = (
            Writing.query
            .join(
                writing_tags,
                writing_tags.c.writing_id
                ==
                Writing.id,
            )
            .filter(
                writing_tags.c.tag_id
                ==
                tag.id,
                Writing.status
                ==
                "published",
            )
            .order_by(
                Writing.published_at.desc(),
                Writing.created_at.desc(),
            )
            .first()
        )


        return jsonify({

            "success":
                True,

            "topic": {

                "id":
                    tag.id,

                "name":
                    tag.name,

                "hashtag":
                    f"#{tag.name}",

                "writings_count":
                    int(
                        published_count
                    ),

                "latest_published_at":
                    (
                        latest_writing
                        .published_at
                        .isoformat()

                        if (
                            latest_writing
                            and
                            latest_writing.published_at
                        )

                        else None
                    ),

            },

        }), 200


    except Exception as error:

        print(
            "GET TOPIC SUMMARY ERROR:",
            error,
        )


        return error_response(
            "Unable to load this topic.",
            500,
        )

# =========================================================
# TRENDING WRITINGS
# =========================================================

@trending_bp.route(
    "/writings",
    methods=["GET"],
)
def get_trending_writings():

    try:

        # -------------------------------------------------
        # CONFIGURATION
        # -------------------------------------------------

        limit = parse_limit()

        period_days = (
            parse_period_days()
        )

        # This endpoint ranks engagement within a
        # selected recent period.
        if period_days is None:
            period_days = DEFAULT_PERIOD_DAYS

        cutoff = (
            datetime.now(timezone.utc)
            - timedelta(days=period_days)
        )


        # -------------------------------------------------
        # ENGAGEMENT AGGREGATIONS
        # -------------------------------------------------

        (
            likes_query,
            comments_query,
            reposts_query,
        ) = build_trending_engagement_subqueries(
            cutoff
        )


        # -------------------------------------------------
        # TRENDING SCORE
        #
        # Likes    = 3 points
        # Comments = 5 points
        # Reposts  = 4 points
        # -------------------------------------------------

        likes_count = func.coalesce(
            likes_query.c.likes_count,
            0,
        )

        comments_count = func.coalesce(
            comments_query.c.comments_count,
            0,
        )

        reposts_count = func.coalesce(
            reposts_query.c.reposts_count,
            0,
        )

        trending_score = (
            (likes_count * 3)
            +
            (comments_count * 5)
            +
            (reposts_count * 4)
        )


        # -------------------------------------------------
        # FETCH RANKED WRITINGS
        # -------------------------------------------------

        results = (
            db.session.query(
                Writing,
                likes_count.label(
                    "likes_count"
                ),
                comments_count.label(
                    "comments_count"
                ),
                reposts_count.label(
                    "reposts_count"
                ),
                trending_score.label(
                    "trending_score"
                ),
            )

            .join(
                User,
                User.id == Writing.user_id,
            )

            .outerjoin(
                likes_query,
                likes_query.c.writing_id
                == Writing.id,
            )

            .outerjoin(
                comments_query,
                comments_query.c.writing_id
                == Writing.id,
            )

            .outerjoin(
                reposts_query,
                reposts_query.c.writing_id
                == Writing.id,
            )

            .options(
                joinedload(
                    Writing.author
                )
            )

            .filter(
                Writing.status == "published",
                Writing.deleted_at.is_(None),
                User.is_active.is_(True),
                trending_score > 0,
            )

            .order_by(
                trending_score.desc(),
                Writing.published_at.desc(),
                Writing.id.desc(),
            )

            .limit(limit)

            .all()
        )


        # -------------------------------------------------
        # SERIALIZE RESULTS
        # -------------------------------------------------

        writings = []

        for (
            writing,
            likes,
            comments,
            reposts,
            score,
        ) in results:

            author = writing.author

            writings.append({

                "id":
                    writing.id,

                "title":
                    writing.title,

                "content":
                    writing.content,

                "category":
                    writing.category,

                "language":
                    writing.language,

                "status":
                    writing.status,

                "user_id":
                    writing.user_id,

                "author": {

                    "id":
                        author.id,

                    "name":
                        author.name,

                    "username":
                        author.username,

                    "avatar_url":
                        author.avatar_url,

                } if author else None,

                "created_at":
                    (
                        writing.created_at.isoformat()
                        if writing.created_at
                        else None
                    ),

                "published_at":
                    (
                        writing.published_at.isoformat()
                        if writing.published_at
                        else None
                    ),

                "likes_count":
                    int(likes),

                "comments_count":
                    int(comments),

                "reposts_count":
                    int(reposts),

                "shares_count":
                    int(writing.shares_count or 0),

                "share_count":
                    int(writing.shares_count or 0),

                "trending_score":
                    int(score),

            })


        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------

        return jsonify({

            "success":
                True,

            "period_days":
                period_days,

            "limit":
                limit,

            "total":
                len(writings),

            "writings":
                writings,

        }), 200


    except Exception as error:

        db.session.rollback()

        print(
            "GET TRENDING WRITINGS ERROR:",
            error,
        )

        return error_response(
            "Unable to load trending writings.",
            500,
        )