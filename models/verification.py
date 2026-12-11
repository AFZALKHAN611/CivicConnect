from datetime import datetime, timezone
from extensions import db


class AIVerification(db.Model):
    __tablename__ = "ai_verification"

    verification_id = db.Column(
        db.Integer, primary_key=True, autoincrement=True
    )

    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.complaint_id"),
        nullable=False
    )

    duplicate_score = db.Column(db.Float)
    image_result = db.Column(db.String(100))

    verification_status = db.Column(
        db.String(30), default="Pending"
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )

    # Admin review details
    review_remarks = db.Column(db.Text, nullable=True)

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=True
    )

    reviewed_at = db.Column(
        db.DateTime,
        nullable=True
    )