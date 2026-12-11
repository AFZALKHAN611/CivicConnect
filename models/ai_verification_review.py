from datetime import datetime, timezone
from extensions import db


class AIVerificationReview(db.Model):

    __tablename__ = "ai_verification_reviews"

    review_id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    verification_id = db.Column(
        db.Integer,
        db.ForeignKey("ai_verification.verification_id"),
        nullable=False
    )

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    decision = db.Column(
        db.String(30),
        nullable=False
    )

    remarks = db.Column(
        db.Text,
        nullable=True
    )

    reviewed_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )