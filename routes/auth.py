from models.authority import Authority
from models.department import Department
from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from extensions import db
from models.user import User

auth_bp = Blueprint("auth", __name__)


# CITIZEN REGISTRATION
@auth_bp.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "Invalid request data"}), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")

    if not name or not email or not password:
        return jsonify({
            "message": "Name, email and password are required"
        }), 400

    email = email.strip().lower()

    if len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters"
        }), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "message": "Email already registered"
        }), 409

    hashed_password = generate_password_hash(password)

    new_user = User(
        name=name.strip(),
        email=email,
        password=hashed_password,
        phone=phone,
        role="citizen"
    )

    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "message": "Registration successful",
        "user_id": new_user.user_id
    }), 201


# USER LOGIN
@auth_bp.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"message": "Invalid request data"}), 400

    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({
            "message": "Email and password are required"
        }), 400

    email = email.strip().lower()

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({
            "message": "Invalid email or password"
        }), 401

    session.clear()

    session["user_id"] = user.user_id
    session["role"] = user.role

    return jsonify({
        "message": "Login successful",
        "user_id": user.user_id,
        "name": user.name,
        "role": user.role
    }), 200


# USER LOGOUT
@auth_bp.route("/api/logout", methods=["POST"])
def logout():

    if not session.get("user_id"):
        return jsonify({
            "message": "No active session found"
        }), 401

    session.clear()

    return jsonify({
        "message": "Logout successful"
    }), 200


# ADMIN VIEW ALL AUTHORITIES
@auth_bp.route("/api/admin/authorities", methods=["GET"])
def get_authorities():

    if not session.get("user_id"):
        return jsonify({
            "message": "Please login first"
        }), 401

    if session.get("role") != "admin":
        return jsonify({
            "message": "Admin access required"
        }), 403

    try:
        authorities = (
            db.session.query(
                Authority.authority_id,
                Authority.user_id,
                User.name,
                User.email,
                User.phone,
                Department.department_id,
                Department.department_name
            )
            .join(User, Authority.user_id == User.user_id)
            .join(
                Department,
                Authority.department_id == Department.department_id
            )
            .order_by(Authority.authority_id.desc())
            .all()
        )

        authority_list = []

        for authority in authorities:
            authority_list.append({
                "authority_id": authority.authority_id,
                "user_id": authority.user_id,
                "name": authority.name,
                "email": authority.email,
                "phone": authority.phone,
                "department_id": authority.department_id,
                "department_name": authority.department_name
            })

        return jsonify({
            "total_authorities": len(authority_list),
            "authorities": authority_list
        }), 200

    except Exception:
        db.session.rollback()
        return jsonify({
            "message": "Unable to retrieve authorities"
        }), 500


# ADMIN CREATES AUTHORITY ACCOUNT
@auth_bp.route("/api/admin/authorities", methods=["POST"])
def create_authority():

    if not session.get("user_id"):
        return jsonify({
            "message": "Please login first"
        }), 401

    if session.get("role") != "admin":
        return jsonify({
            "message": "Admin access required"
        }), 403

    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "message": "Invalid request data"
        }), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")
    phone = data.get("phone")
    department_id = data.get("department_id")

    if not name or not email or not password or not department_id:
        return jsonify({
            "message": "Name, email, password and department ID are required"
        }), 400

    if not isinstance(name, str) or not isinstance(email, str):
        return jsonify({
            "message": "Name and email must be text"
        }), 400

    if not isinstance(password, str) or len(password) < 8:
        return jsonify({
            "message": "Password must contain at least 8 characters"
        }), 400

    email = email.strip().lower()

    if not email or not name.strip():
        return jsonify({
            "message": "Name and email cannot be empty"
        }), 400

    try:
        department_id = int(department_id)
    except (ValueError, TypeError):
        return jsonify({
            "message": "Invalid department ID"
        }), 400

    existing_user = User.query.filter_by(email=email).first()

    if existing_user:
        return jsonify({
            "message": "Email already registered"
        }), 409

    department = db.session.get(Department, department_id)

    if not department:
        return jsonify({
            "message": "Department not found"
        }), 404

    new_user = User(
        name=name.strip(),
        email=email,
        password=generate_password_hash(password),
        phone=phone,
        role="authority"
    )

    db.session.add(new_user)
    db.session.flush()

    new_authority = Authority(
        user_id=new_user.user_id,
        department_id=department_id
    )

    db.session.add(new_authority)
    db.session.commit()

    return jsonify({
        "message": "Authority account created successfully",
        "user_id": new_user.user_id,
        "authority_id": new_authority.authority_id,
        "department_id": department_id
    }), 201


# ADMIN DELETES AUTHORITY ACCOUNT
@auth_bp.route("/api/admin/authorities/<int:authority_id>", methods=["DELETE"])
def delete_authority(authority_id):

    if not session.get("user_id"):
        return jsonify({
            "message": "Please login first"
        }), 401

    if session.get("role") != "admin":
        return jsonify({
            "message": "Admin access required"
        }), 403


    try:
        authority = db.session.get(Authority, authority_id)

        if not authority:
            return jsonify({
                "message": "Authority not found"
            }), 404

        user = db.session.get(User, authority.user_id)

        if not user:
            return jsonify({
                "message": "Associated user account not found"
            }), 404

        if user.role != "authority":
            return jsonify({
                "message": "This account is not an authority account"
            }), 400

        user_id = user.user_id

        # Check whether other database records reference this user.
        # Audit and complaint records must not be deleted accidentally.
        for table in db.metadata.tables.values():

            if table.name in ("users", "authorities"):
                continue

            for foreign_key in table.foreign_keys:

                if (
                    foreign_key.column.table.name == "users"
                    and foreign_key.column.name == "user_id"
                ):

                    existing_record = (
                        db.session.query(table)
                        .filter(table.c[foreign_key.parent.name] == user_id)
                        .first()
                    )

                    if existing_record:
                        return jsonify({
                            "message": (
                                "This authority cannot be deleted because "
                                "their account is linked to existing records. "
                                "Preserving these records protects the "
                                "complaint and review history."
                            )
                        }), 409

        # Delete the authority assignment and associated user account.
        db.session.delete(authority)
        db.session.delete(user)

        db.session.commit()

        return jsonify({
            "message": "Authority account deleted successfully",
            "authority_id": authority_id
        }), 200

    except IntegrityError:
        db.session.rollback()

        return jsonify({
            "message": (
                "Cannot delete this authority because other records "
                "are linked to the account."
            )
        }), 409

    except Exception:
        db.session.rollback()

        return jsonify({
            "message": "Unable to delete authority account"
        }), 500