import os
import uuid

from werkzeug.utils import secure_filename
from flask import current_app
from flask import Blueprint, request, jsonify, session, send_from_directory

from ai_modules.image_verification import analyze_image
from ai_modules.duplicate_detection import detect_duplicate

from extensions import db

from models import complaint
from models.authority import Authority
from models.user import User
from models.complaint import Complaint
from models.complaint_history import ComplaintHistory
from models.department import Department
from models.feedback import Feedback
from models.duplicate_link import DuplicateLink
from models.verification import AIVerification
from models.ai_verification_review import AIVerificationReview
from datetime import datetime, timezone
from sqlalchemy import text


complaint_bp = Blueprint("complaints", __name__)


# 1. Submit a new complaint with AI duplicate detection
@complaint_bp.route("/api/complaints", methods=["POST"])
def submit_complaint():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "Invalid request data"}), 400

    title = data.get("title")
    category = data.get("category")
    description = data.get("description")
    department_id = data.get("department_id")
    latitude = data.get("latitude")
    longitude = data.get("longitude")

    if not title or not category or not description:
        return jsonify({
            "message": "Title, category and description are required"
        }), 400

    if not all(isinstance(value, str) for value in
               [title, category, description]):
        return jsonify({
            "message": "Title, category and description must be text"
        }), 400

    if department_id is not None:
        department = db.session.get(Department, department_id)

        if not department:
            return jsonify({
                "message": "Invalid department ID"
            }), 400

    try:
        new_complaint = Complaint(
            user_id=user_id,
            department_id=department_id,
            title=title,
            category=category,
            description=description,
            latitude=latitude,
            longitude=longitude,
            status="Submitted"
        )

        db.session.add(new_complaint)
        db.session.flush()

        # AI duplicate detection
        existing_complaints = Complaint.query.filter(
            Complaint.complaint_id != new_complaint.complaint_id
        ).all()

        highest_score = 0
        possible_duplicate = None

        for existing in existing_complaints:

            if existing.category.strip().lower() != category.strip().lower():
                continue

            result = detect_duplicate(new_complaint, existing)

            if result["duplicate_score"] > highest_score:
                highest_score = result["duplicate_score"]
                possible_duplicate = existing

        # Determine verification status
        if highest_score >= 80:
            verification_status = "Flagged"

        elif highest_score >= 50:
            verification_status = "Pending Review"

        else:
            verification_status = "Clear"

        # Save AI verification result
        verification = AIVerification(
            complaint_id=new_complaint.complaint_id,
            duplicate_score=highest_score,
            image_result="Not checked",
            verification_status=verification_status
        )

        db.session.add(verification)

        # Create duplicate link if similarity is 50 or above
        if possible_duplicate and highest_score >= 50:

            duplicate_link = DuplicateLink(
                complaint_id=new_complaint.complaint_id,
                original_complaint_id=possible_duplicate.complaint_id,
                review_status="Pending"
            )

            db.session.add(duplicate_link)

        # Save complaint history
        history = ComplaintHistory(
            complaint_id=new_complaint.complaint_id,
            updated_by=user_id,
            status="Submitted",
            remarks="Complaint submitted by citizen"
        )

        db.session.add(history)

        db.session.commit()

        return jsonify({
            "message": "Complaint submitted successfully",
            "complaint_id": new_complaint.complaint_id,
            "status": new_complaint.status,
            "ai_verification": {
                "duplicate_score": highest_score,
                "verification_status": verification_status,
                "possible_duplicate_id": (
                    possible_duplicate.complaint_id
                    if possible_duplicate and highest_score >= 50
                    else None
                )
            }
        }), 201

    except Exception as e:
        db.session.rollback()

        print("Complaint submission error:", e)

        return jsonify({
            "message": "Unable to submit complaint"
        }), 500


# 2. Get all complaints submitted by the logged-in citizen
@complaint_bp.route("/api/complaints", methods=["GET"])
def get_complaints():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    complaints = Complaint.query.filter_by(
        user_id=user_id
    ).order_by(
        Complaint.created_at.desc()
    ).all()

    complaint_list = []

    for complaint in complaints:

        department = db.session.get(
            Department, complaint.department_id
        )

        complaint_data = {
            "complaint_id": complaint.complaint_id,
            "title": complaint.title,
            "category": complaint.category,
            "description": complaint.description,
            "department_id": complaint.department_id,
            "department": (
                department.department_name if department else None
            ),
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "status": complaint.status,
            "created_at": (
                complaint.created_at.isoformat()
                if complaint.created_at else None
            )
        }

        complaint_list.append(complaint_data)

    return jsonify({
        "message": "Complaints retrieved successfully",
        "total_complaints": len(complaint_list),
        "complaints": complaint_list
    }), 200


# 3. Get details of a particular complaint
@complaint_bp.route("/api/complaints/<int:complaint_id>", methods=["GET"])
def get_complaint_details(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        user_id=user_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    # Get department name
    department = db.session.get(
        Department, complaint.department_id
    )

    history_records = ComplaintHistory.query.filter_by(
        complaint_id=complaint_id
    ).order_by(
        ComplaintHistory.updated_at.asc()
    ).all()

    history = []

    for record in history_records:

        history.append({
            "status": record.status,
            "remarks": record.remarks,
            "updated_at": (
                record.updated_at.isoformat()
                if record.updated_at else None
            )
        })

    return jsonify({
        "message": "Complaint details retrieved successfully",
        "complaint": {
            "complaint_id": complaint.complaint_id,
            "title": complaint.title,
            "category": complaint.category,
            "description": complaint.description,
            "image_path": complaint.image_path,
            "department_id": complaint.department_id,

            # Department name added
            "department": (
                department.department_name if department else None
            ),

            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "status": complaint.status,
            "created_at": (
                complaint.created_at.isoformat()
                if complaint.created_at else None
            ),
            "history": history
        }
    }), 200

# Authority views details of a complaint in their department
@complaint_bp.route(
    "/api/authority/complaints/<int:complaint_id>",
    methods=["GET"]
)
def get_authority_complaint_details(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "authority":
        return jsonify({"message": "Authority access required"}), 403

    authority = Authority.query.filter_by(
        user_id=user_id
    ).first()

    if not authority:
        return jsonify({"message": "Authority record not found"}), 404

    complaint = db.session.get(Complaint, complaint_id)

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.department_id != authority.department_id:
        return jsonify({
            "message": "You cannot access this complaint"
        }), 403

    department = db.session.get(
        Department, complaint.department_id
    )

    history_records = ComplaintHistory.query.filter_by(
        complaint_id=complaint_id
    ).order_by(
        ComplaintHistory.updated_at.asc()
    ).all()

    history = []

    for record in history_records:
        history.append({
            "status": record.status,
            "remarks": record.remarks,
            "updated_at": (
                record.updated_at.isoformat()
                if record.updated_at else None
            )
        })

    return jsonify({
        "message": "Complaint details retrieved successfully",
        "complaint": {
            "complaint_id": complaint.complaint_id,
            "title": complaint.title,
            "category": complaint.category,
            "description": complaint.description,
            "image_path": complaint.image_path,
            "department": (
                department.department_name if department else None
            ),
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "status": complaint.status,
            "created_at": (
                complaint.created_at.isoformat()
                if complaint.created_at else None
            ),
            "history": history
        }
    }), 200


# 4. Authority views complaints assigned to their department
@complaint_bp.route("/api/authority/complaints", methods=["GET"])
def get_department_complaints():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "message": "Please login first"
        }), 401

    if session.get("role") != "authority":
        return jsonify({
            "message": "Authority access required"
        }), 403

    authority = Authority.query.filter_by(
        user_id=user_id
    ).first()

    if not authority:
        return jsonify({
            "message": "Authority record not found"
        }), 404

    complaints = Complaint.query.filter_by(
        department_id=authority.department_id
    ).order_by(
        Complaint.created_at.desc()
    ).all()

    complaint_list = []

    for complaint in complaints:

        complaint_list.append({
            "complaint_id": complaint.complaint_id,
            "title": complaint.title,
            "category": complaint.category,
            "description": complaint.description,
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
            "image_path": complaint.image_path,
            "status": complaint.status,
            "created_at": (
                complaint.created_at.isoformat()
                if complaint.created_at else None
            )
        })

    return jsonify({
        "message": "Department complaints retrieved successfully",
        "department_id": authority.department_id,
        "total_complaints": len(complaint_list),
        "complaints": complaint_list
    }), 200


# 5. Authority updates complaint status
@complaint_bp.route(
    "/api/authority/complaints/<int:complaint_id>/status",
    methods=["PUT"]
)
def update_complaint_status(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "authority":
        return jsonify({"message": "Authority access required"}), 403

    authority = Authority.query.filter_by(
        user_id=user_id
    ).first()

    if not authority:
        return jsonify({
            "message": "Authority account not found"
        }), 404

    complaint = db.session.get(Complaint, complaint_id)

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.department_id != authority.department_id:
        return jsonify({
            "message": "You cannot update this complaint"
        }), 403

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "Invalid request data"}), 400

    new_status = data.get("status")
    remarks = data.get("remarks", "")

    allowed_statuses = ["Assigned", "In Progress", "Resolved"]

    if new_status not in allowed_statuses:
        return jsonify({
            "message": "Invalid status",
            "allowed_statuses": allowed_statuses
        }), 400

    complaint.status = new_status

    history = ComplaintHistory(
        complaint_id=complaint.complaint_id,
        updated_by=user_id,
        status=new_status,
        remarks=remarks
    )

    db.session.add(history)
    db.session.commit()

    return jsonify({
        "message": "Complaint status updated successfully",
        "complaint_id": complaint.complaint_id,
        "new_status": complaint.status,
        "remarks": remarks
    }), 200


# 6. Citizen submits feedback for a resolved complaint
@complaint_bp.route(
    "/api/complaints/<int:complaint_id>/feedback",
    methods=["POST"]
)
def submit_feedback(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "citizen":
        return jsonify({"message": "Citizen access required"}), 403

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        user_id=user_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.status != "Resolved":
        return jsonify({
            "message": "Feedback can only be submitted for resolved complaints"
        }), 400

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "Invalid request data"}), 400

    rating = data.get("rating")
    comments = data.get("comments", "")

    if (
        not isinstance(rating, int)
        or isinstance(rating, bool)
        or rating < 1
        or rating > 5
    ):
        return jsonify({
            "message": "Rating must be a whole number between 1 and 5"
        }), 400

    existing_feedback = Feedback.query.filter_by(
        complaint_id=complaint_id,
        user_id=user_id
    ).first()

    if existing_feedback:
        return jsonify({
            "message": "Feedback has already been submitted"
        }), 409

    feedback = Feedback(
        complaint_id=complaint_id,
        user_id=user_id,
        rating=rating,
        comments=comments
    )

    db.session.add(feedback)
    db.session.commit()

    return jsonify({
        "message": "Feedback submitted successfully",
        "feedback_id": feedback.feedback_id,
        "complaint_id": complaint_id,
        "rating": rating,
        "comments": comments
    }), 201

# Authority - View Feedback for Department Complaints
@complaint_bp.route(
    "/api/authority/feedback",
    methods=["GET"]
)
def get_authority_feedback():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "message": "Please login first"
        }), 401

    if session.get("role") != "authority":
        return jsonify({
            "message": "Authority access required"
        }), 403

    authority = Authority.query.filter_by(
        user_id=user_id
    ).first()

    if not authority:
        return jsonify({
            "message": "Authority record not found"
        }), 404

    try:

        feedback_records = (
            db.session.query(Feedback, Complaint, User)
            .join(
                Complaint,
                Feedback.complaint_id == Complaint.complaint_id
            )
            .join(
                User,
                Feedback.user_id == User.user_id
            )
            .filter(
                Complaint.department_id == authority.department_id
            )
            .order_by(
                Feedback.created_at.desc()
            )
            .all()
        )

        feedback_list = []

        for feedback, complaint, citizen in feedback_records:

            feedback_list.append({
                "feedback_id": feedback.feedback_id,
                "complaint_id": complaint.complaint_id,
                "complaint_title": complaint.title,
                "citizen_name": citizen.name,
                "rating": feedback.rating,
                "comments": feedback.comments,
                "created_at": (
                    feedback.created_at.isoformat()
                    if feedback.created_at else None
                )
            })

        return jsonify({
            "message": "Department feedback retrieved successfully",
            "total_feedback": len(feedback_list),
            "feedback": feedback_list
        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve authority feedback"
        )

        return jsonify({
            "message": "Unable to retrieve feedback"
        }), 500


# 7. Upload and verify complaint image
@complaint_bp.route(
    "/api/complaints/<int:complaint_id>/image",
    methods=["POST"]
)
def upload_complaint_image(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "citizen":
        return jsonify({"message": "Citizen access required"}), 403

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        user_id=user_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if "image" not in request.files:
        return jsonify({"message": "Please upload an image"}), 400

    image = request.files["image"]

    if not image.filename:
        return jsonify({"message": "No image selected"}), 400

    allowed_extensions = {"jpg", "jpeg", "png", "webp"}

    filename = secure_filename(image.filename)

    if "." not in filename:
        return jsonify({"message": "Invalid image filename"}), 400

    extension = filename.rsplit(".", 1)[1].lower()

    if extension not in allowed_extensions:
        return jsonify({
            "message": "Only JPG, JPEG, PNG and WEBP images are allowed"
        }), 400

    image_data = image.read(5 * 1024 * 1024 + 1)

    if len(image_data) > 5 * 1024 * 1024:
        return jsonify({"message": "Image size must not exceed 5 MB"}), 400

    new_filename = f"{uuid.uuid4().hex}.{extension}"

    upload_folder = os.path.join(
        current_app.root_path,
        "uploads"
    )

    os.makedirs(upload_folder, exist_ok=True)

    image_path = os.path.join(
        upload_folder,
        new_filename
    )

    try:
        with open(image_path, "wb") as image_file:
            image_file.write(image_data)

        # Inspect image using Pillow
        analysis = analyze_image(image_path)

        if not analysis["valid"]:
            os.remove(image_path)

            return jsonify({
                "message": "Invalid image file",
                "image_result": analysis["image_result"]
            }), 400

        complaint.image_path = os.path.join(
            "uploads",
            new_filename
        )

        verification = AIVerification.query.filter_by(
            complaint_id=complaint_id
        ).order_by(
            AIVerification.verification_id.desc()
        ).first()

        if not verification:
            verification = AIVerification(
                complaint_id=complaint_id
            )
            db.session.add(verification)

        verification.image_result = analysis["image_result"]

        db.session.commit()

        return jsonify({
            "message": "Image uploaded and inspected successfully",
            "complaint_id": complaint_id,
            "image_analysis": analysis
        }), 200

    except Exception as e:

        db.session.rollback()

        if os.path.exists(image_path):
            os.remove(image_path)

        print("Image upload error:", e)

        return jsonify({
            "message": "Unable to upload and inspect image"
        }), 500


# 8. Admin - View AI Verification Results
@complaint_bp.route(
    "/api/admin/ai-verifications",
    methods=["GET"]
)
def get_ai_verifications():

    # Check login
    if not session.get("user_id"):
        return jsonify({
            "message": "Please login first"
        }), 401

    # Check admin role
    if session.get("role") != "admin":
        return jsonify({
            "message": "Admin access required"
        }), 403

    try:
        verifications = AIVerification.query.order_by(
            AIVerification.verification_id.desc()
        ).all()

        results = []

        for verification in verifications:

            complaint = db.session.get(
                Complaint,
                verification.complaint_id
            )

            results.append({

                # Verification details
                "verification_id": verification.verification_id,
                "complaint_id": verification.complaint_id,

                # Complaint details
                "title": (
                    complaint.title if complaint else None
                ),
                "category": (
                    complaint.category if complaint else None
                ),
                "description": (
                    complaint.description if complaint else None
                ),

                # AI analysis details
                "duplicate_score": verification.duplicate_score,
                "image_result": verification.image_result,
                "verification_status": verification.verification_status,

                # Verification creation date
                "created_at": (
                    verification.created_at.isoformat()
                    if verification.created_at else None
                ),

                # Admin review details
                "review_remarks": verification.review_remarks,
                "reviewed_by": verification.reviewed_by,

                # Admin review date
                "reviewed_at": (
                    verification.reviewed_at.isoformat()
                    if verification.reviewed_at else None
                )
            })

        return jsonify({
            "message": "AI verification records retrieved successfully",
            "total_verifications": len(results),
            "verifications": results
        }), 200

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Unable to retrieve AI verification records"
        )

        return jsonify({
            "message": "Unable to retrieve AI verification records"
        }), 500


# 9. Admin - Review AI Verification and Save Review History
@complaint_bp.route(
    "/api/admin/ai-verifications/<int:verification_id>/review",
    methods=["PUT"]
)
def review_ai_verification(verification_id):

    # Check login
    if not session.get("user_id"):
        return jsonify({
            "message": "Please login first"
        }), 401

    # Check admin role
    if session.get("role") != "admin":
        return jsonify({
            "message": "Admin access required"
        }), 403

    # Get request data
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Invalid request data"
        }), 400

    decision = data.get("decision")

    if not isinstance(decision, str):
        return jsonify({
            "message": "Please provide a valid decision"
        }), 400

    decision = decision.strip().lower()

    if decision not in ["duplicate", "not_duplicate"]:
        return jsonify({
            "message": "Decision must be duplicate or not_duplicate"
        }), 400

    remarks = data.get("remarks", "")

    if not isinstance(remarks, str):
        return jsonify({
            "message": "Remarks must be text"
        }), 400

    remarks = remarks.strip()

    if len(remarks) > 2000:
        return jsonify({
            "message": "Remarks cannot exceed 2000 characters"
        }), 400

    # Find verification record
    verification = db.session.get(
        AIVerification,
        verification_id
    )

    if not verification:
        return jsonify({
            "message": "Verification record not found"
        }), 404

    try:

        admin_id = session.get("user_id")
        review_time = datetime.now(timezone.utc)

        # Update latest verification status
        if decision == "duplicate":

            verification.verification_status = "Confirmed Duplicate"

            duplicate_link = DuplicateLink.query.filter_by(
                complaint_id=verification.complaint_id
            ).first()

            if duplicate_link:
                duplicate_link.review_status = "Confirmed"

        else:

            verification.verification_status = "Not Duplicate"

            duplicate_link = DuplicateLink.query.filter_by(
                complaint_id=verification.complaint_id
            ).first()

            if duplicate_link:
                duplicate_link.review_status = "Rejected"

        # Update latest review information
        verification.review_remarks = remarks or None
        verification.reviewed_by = admin_id
        verification.reviewed_at = review_time

        # Create a NEW review history record
        review_record = AIVerificationReview(

            verification_id=verification_id,

            reviewed_by=admin_id,

            decision=decision,

            remarks=remarks or None,

            reviewed_at=review_time
        )

        db.session.add(review_record)

        # Save everything together
        db.session.commit()

        return jsonify({

            "message": "AI verification reviewed successfully",

            "verification_id": verification_id,

            "complaint_id": verification.complaint_id,

            "review_id": review_record.review_id,

            "review_decision": decision,

            "verification_status": verification.verification_status,

            "review_remarks": verification.review_remarks,

            "reviewed_by": admin_id,

            "reviewed_at": review_time.isoformat()

        }), 200

    except Exception:

        db.session.rollback()

        current_app.logger.exception(
            "AI verification review failed"
        )

        return jsonify({
            "message": "Unable to save review. Please try again."
        }), 500

# View uploaded complaint image
@complaint_bp.route(
    "/api/complaints/<int:complaint_id>/view-image",
    methods=["GET"]
)
def view_complaint_image(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    complaint = Complaint.query.filter_by(
        complaint_id=complaint_id,
        user_id=user_id
    ).first()

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if not complaint.image_path:
        return jsonify({"message": "No image available"}), 404

    # Normalize Windows path separators
    image_path = complaint.image_path.replace("\\", "/")

    return send_from_directory(
        current_app.root_path,
        image_path
    )


# Authority views complaint image
@complaint_bp.route(
    "/api/authority/complaints/<int:complaint_id>/view-image",
    methods=["GET"]
)
def view_authority_complaint_image(complaint_id):

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "authority":
        return jsonify({"message": "Authority access required"}), 403

    authority = Authority.query.filter_by(
        user_id=user_id
    ).first()

    if not authority:
        return jsonify({"message": "Authority record not found"}), 404

    complaint = db.session.get(Complaint, complaint_id)

    if not complaint:
        return jsonify({"message": "Complaint not found"}), 404

    if complaint.department_id != authority.department_id:
        return jsonify({"message": "Access denied"}), 403

    if not complaint.image_path:
        return jsonify({"message": "No image available"}), 404
    image_path = complaint.image_path.replace("\\", "/")

    return send_from_directory(
    current_app.root_path,
    image_path
)
# 10. Admin - Dashboard Statistics
@complaint_bp.route(
    "/api/admin/dashboard-stats",
    methods=["GET"]
)
def get_admin_dashboard_stats():

    if not session.get("user_id"):
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "admin":
        return jsonify({"message": "Admin access required"}), 403

    try:

        total_citizens = User.query.filter_by(
            role="citizen"
        ).count()

        total_authorities = User.query.filter_by(
            role="authority"
        ).count()

        total_complaints = Complaint.query.count()

        pending_complaints = Complaint.query.filter(
            Complaint.status.notin_(["Resolved", "Rejected"])
        ).count()

        return jsonify({
            "total_citizens": total_citizens,
            "total_authorities": total_authorities,
            "total_complaints": total_complaints,
            "pending_complaints": pending_complaints
        }), 200

    except Exception as e:

        print("Admin dashboard statistics error:", e)

        return jsonify({
            "message": "Unable to retrieve dashboard statistics"
        }), 500
    # 11. Admin - View All Complaints
@complaint_bp.route(
    "/api/admin/complaints",
    methods=["GET"]
)
def get_all_admin_complaints():

    if not session.get("user_id"):
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "admin":
        return jsonify({"message": "Admin access required"}), 403

    try:
        complaints = Complaint.query.order_by(
            Complaint.created_at.desc()
        ).all()

        complaint_list = []

        for item in complaints:

            department = db.session.get(
                Department, item.department_id
            )

            citizen = db.session.get(
                User, item.user_id
            )

            complaint_list.append({
                "complaint_id": item.complaint_id,
                "title": item.title,
                "category": item.category,
                "description": item.description,
                "department": (
                    department.department_name
                    if department else "Not Assigned"
                ),
                "citizen_name": (
                    citizen.name if citizen else "Unknown"
                ),
                "status": item.status,
                "image_path": item.image_path,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "created_at": (
                    item.created_at.isoformat()
                    if item.created_at else None
                )
            })

        return jsonify({
            "message": "All complaints retrieved successfully",
            "total_complaints": len(complaint_list),
            "complaints": complaint_list
        }), 200

    except Exception as e:
        print("Admin complaints error:", e)

        return jsonify({
            "message": "Unable to retrieve complaints"
        }), 500


    # Admin - View Complete AI Verification Review History
@complaint_bp.route(
    "/api/admin/ai-verifications/<int:verification_id>/history",
    methods=["GET"]
)
def get_ai_verification_history(verification_id):

    if not session.get("user_id"):
        return jsonify({"message": "Please login first"}), 401

    if session.get("role") != "admin":
        return jsonify({"message": "Admin access required"}), 403

    verification = db.session.get(
        AIVerification, verification_id
    )

    if not verification:
        return jsonify({
            "message": "Verification record not found"
        }), 404

    try:
        rows = db.session.execute(
            text("""
                SELECT
                    r.review_id,
                    r.verification_id,
                    r.reviewed_by,
                    u.name AS reviewer_name,
                    r.decision,
                    r.remarks,
                    r.reviewed_at
                FROM ai_verification_reviews r
                LEFT JOIN users u
                    ON r.reviewed_by = u.user_id
                WHERE r.verification_id = :verification_id
                ORDER BY r.reviewed_at DESC
            """),
            {"verification_id": verification_id}
        ).mappings().all()

        history = []

        for row in rows:
            history.append({
                "review_id": row["review_id"],
                "verification_id": row["verification_id"],
                "reviewed_by": row["reviewed_by"],
                "reviewer_name": row["reviewer_name"],
                "decision": row["decision"],
                "remarks": row["remarks"],
                "reviewed_at": (
                    row["reviewed_at"].isoformat()
                    if row["reviewed_at"] else None
                )
            })

        return jsonify({
            "verification_id": verification_id,
            "total_reviews": len(history),
            "review_history": history
        }), 200

    except Exception:
        db.session.rollback()
        current_app.logger.exception(
            "Unable to retrieve AI verification history"
        )

        return jsonify({
            "message": "Unable to retrieve review history"
        }), 500