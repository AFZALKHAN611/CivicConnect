from flask import Flask, render_template, session
from config import Config
from extensions import db
import models

from routes.auth import auth_bp
from routes.complaints import complaint_bp


app = Flask(__name__)

app.config.from_object(Config)

db.init_app(app)


# REGISTER BLUEPRINTS
app.register_blueprint(complaint_bp)
app.register_blueprint(auth_bp)


# DISPLAY ALL REGISTERED ROUTES
print("\n========== REGISTERED FLASK ROUTES ==========")
print(app.url_map)
print("=============================================\n")


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# LOGIN PAGE
@app.route("/login")
def login_page():
    return render_template("login.html")


# REGISTRATION PAGE
@app.route("/register")
def register_page():
    return render_template("register.html")


# CITIZEN DASHBOARD
@app.route("/citizen-dashboard")
def citizen_dashboard():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "citizen":
        return "Access Denied", 403

    return render_template("citizen_dashboard.html")


# AUTHORITY DASHBOARD
@app.route("/authority-dashboard")
def authority_dashboard():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "authority":
        return "Access Denied", 403

    return render_template("authority_dashboard.html")


# AUTHORITY COMPLAINT DETAILS
@app.route("/authority-complaint-details/<int:complaint_id>")
def authority_complaint_details_page(complaint_id):

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "authority":
        return "Access Denied", 403

    return render_template("authority_complaint_details.html")


# SUBMIT COMPLAINT
@app.route("/submit-complaint")
def submit_complaint_page():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "citizen":
        return "Access Denied", 403

    return render_template("submit_complaint.html")


# MY COMPLAINTS
@app.route("/my-complaints")
def my_complaints_page():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "citizen":
        return "Access Denied", 403

    return render_template("my_complaints.html")


# COMPLAINT DETAILS
@app.route("/complaint-details/<int:complaint_id>")
def complaint_details_page(complaint_id):

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "citizen":
        return "Access Denied", 403

    return render_template("complaint_details.html")


# ADMIN DASHBOARD
@app.route("/admin-dashboard")
def admin_dashboard():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "admin":
        return "Access Denied", 403

    return render_template("admin_dashboard.html")


# ADMIN COMPLAINT MANAGEMENT
@app.route("/admin-complaints")
def admin_complaints():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "admin":
        return "Access Denied", 403

    return render_template("admin_complaints.html")


# ADMIN AI VERIFICATION
@app.route("/admin-ai-verification")
def admin_ai_verification():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "admin":
        return "Access Denied", 403

    return render_template("admin_ai_verification.html")


# ADMIN MANAGE AUTHORITIES
@app.route("/admin-authorities")
def admin_authorities():

    if "user_id" not in session:
        return render_template("login.html")

    if session.get("role") != "admin":
        return "Access Denied", 403

    return render_template("admin_authorities.html")


# APPLICATION START
if __name__ == "__main__":

    try:
        with app.app_context():

            db.engine.connect()
            print("MySQL Database Connected Successfully!")

            db.create_all()
            print("All database tables created successfully!")

    except Exception as e:

        print("Database Error!")
        print("Error:", e)
        raise

    app.run(host="0.0.0.0", port=5000, debug=True)