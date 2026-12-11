from extensions import db


class DuplicateLink(db.Model):
    __tablename__ = "duplicate_links"

    link_id = db.Column(
        db.Integer, primary_key=True, autoincrement=True
    )

    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.complaint_id"),
        nullable=False
    )

    original_complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.complaint_id"),
        nullable=False
    )

    review_status = db.Column(
        db.String(30), default="Pending"
    )