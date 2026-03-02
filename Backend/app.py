"""
app.py – Flask application factory (Milestone 2)

What's new in this milestone
────────────────────────────
• Flask-RESTful API layer added.
• Flask-CORS enabled for the Vue.js dev-server (port 5173).
• Auth endpoints registered: /hms/login, /hms/logout,
  /hms/register, /hms/CheckUsernameAvailability,
  /hms/CheckEmailAvailability.
• Admin user is created programmatically inside init_db().
  Doctors are added by Admin; patients self-register.
"""

from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from flask_security import Security, hash_password

from config import config
from database import db
from user_datastore import user_datastore


def create_app():
    app = Flask(__name__)
    app.config.from_object(config)

    db.init_app(app)
    Security(app, user_datastore)

    api = Api(app)
    return app, api


def init_db(app):
    """Create tables and seed the Admin super-user on first run."""
    with app.app_context():
        db.create_all()

        admin_role = user_datastore.find_or_create_role(
            name="admin",
            description="Hospital system administrator with full access.",
        )
        user_datastore.find_or_create_role(
            name="doctor",
            description="Medical professional managing appointments and treatments.",
        )
        user_datastore.find_or_create_role(
            name="patient",
            description="Registered patient who can book appointments.",
        )

        if not user_datastore.find_user(username="Admin"):
            user_datastore.create_user(
                username="Admin",
                email="admin@aarogyacare.in",
                password=hash_password("admin123"),
                user_type="admin",
                roles=[admin_role],
            )

        db.session.commit()
        print("Database initialised and Admin user ensured.")


app, api = create_app()

# Allow requests from the Vue dev-server
CORS(app, origins=["http://localhost:5173"])

# ── Auth routes (Milestone 2) ──────────────────────────────────────
from resources.auth import (
    LoginUser,
    LogoutUser,
    RegisterUser,
    CheckUsernameAvailability,
    CheckEmailAvailability,
)

api.add_resource(LoginUser,                 "/hms/login")
api.add_resource(LogoutUser,                "/hms/logout")
api.add_resource(RegisterUser,              "/hms/register")
api.add_resource(CheckUsernameAvailability, "/hms/CheckUsernameAvailability")
api.add_resource(CheckEmailAvailability,    "/hms/CheckEmailAvailability")
# ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db(app)
    app.run(debug=True)
