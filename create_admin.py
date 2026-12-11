from getpass import getpass
from werkzeug.security import generate_password_hash
from app import app
from extensions import db
from models.user import User

with app.app_context():

    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()

    if not name or not email:
        print("Name and email are required.")
    elif User.query.filter_by(email=email).first():
        print("This email is already registered.")
    else:
        password = getpass("Enter admin password: ")
        confirm_password = getpass("Confirm admin password: ")

        if len(password) < 8:
            print("Password must contain at least 8 characters.")

        elif password != confirm_password:
            print("Passwords do not match.")

        else:
            admin = User(
                name=name,
                email=email,
                password=generate_password_hash(password),
                role="admin"
            )

            db.session.add(admin)
            db.session.commit()

            print("Admin account created successfully!")