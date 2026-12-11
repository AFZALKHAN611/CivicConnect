from datetime import datetime, timezone
from extensions import db


class ComplaintHistory(db.Model):
    __tablename__ = "complaint_history"

    history_id = db.Column(
        db.Integer, primary_key=True, autoincrement=True
    )

    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.complaint_id"),
        nullable=False
    )

    updated_by = db.Column(
        db.Integer,
        db.ForeignKey("users.user_id"),
        nullable=False
    )

    status = db.Column(db.String(30), nullable=False)
    remarks = db.Column(db.Text)

    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc)
    )