from getpass import getpass
from werkzeug.security import generate_password_hash
from app import app
from extensions import db
from models.user import User
from models.authority import Authority

with app.app_context():

    email = input("Enter Authority email: ").strip().lower()

    user = User.query.filter_by(
        email=email,
        role="authority"
    ).first()

    if not user:
        print("Authority account not found.")

    elif not Authority.query.filter_by(user_id=user.user_id).first():
        print("Authority department assignment not found.")

    else:
        password = getpass("Enter new password: ")
        confirm = getpass("Confirm new password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")

        elif password != confirm:
            print("Passwords do not match.")

        else:
            user.password = generate_password_hash(password)
            db.session.commit()

            print("Authority password reset successfully!")