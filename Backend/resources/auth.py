import re

from flask import request, jsonify, make_response
from flask_restful import Resource
from flask_security import (
    auth_required,
    current_user,
    hash_password,
    utils,
    verify_password,
)

from database import db
from models import Patient
from user_datastore import user_datastore



class LoginUser(Resource):
    def post(self):
        data = request.get_json()

        if not data or not data.get("username") or not data.get("password"):
            result = {"message": "Username and Password is required for Login"}
            return make_response(jsonify(result), 400)

        username = data.get("username")
        password = data.get("password")

        user = user_datastore.find_user(username=username)
        if not user:
            result = {"message": "Username not found!"}
            return make_response(jsonify(result), 404)

        if not verify_password(password, user.password):
            return make_response(jsonify({"message": "Invalid Password!"}), 401)

        if not user.active:
            return make_response(jsonify({"message": "Your account has been blacklisted. Please contact the administrator."}), 403)

        auth_token = user.get_auth_token()

        result = {
            "message": "Login Successful!",
            "auth_token": auth_token,
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": user.roles[0].name if user.roles else None,
                "roles": [role.name for role in user.roles],
                "user_type": user.user_type,
            },
        }

        return make_response(jsonify(result), 200)


class LogoutUser(Resource):
    @auth_required("token")
    def post(self):
        utils.logout_user()
        result = {"message": "Logout successful!"}

        return make_response(jsonify(result), 200)


class VerifyTokenResource(Resource):
    """GET /hms/me — validates token & active status.
    Flask-Security rejects inactive users at @auth_required, returning 401.
    """
    @auth_required("token")
    def get(self):
        return make_response(jsonify({
            "valid": True,
            "user_type": current_user.user_type,
            "active": current_user.active,
        }), 200)


class RegisterUser(Resource):

    def post(self):
        data = request.get_json()

        if (
            not data
            or not data.get("name")
            or not data.get("username")
            or not data.get("email")
            or not data.get("age")
            or not data.get("gender")
            or not data.get("contact")
            or not data.get("password")
            
        ):
            result = {"message": "All fields are required for registration!"}
            return make_response(jsonify(result), 400)

        # Validate email format
        email_pattern = r'^[^\s@]+@[^\s@]+\.[^\s@]+$'
        if not re.match(email_pattern, data.get("email")):
            result = {"message": "Invalid email format!"}
            return make_response(jsonify(result), 400)

        user_name_exists = user_datastore.find_user(username=data["username"])

        if user_name_exists:
            result = {"message": "Username already exists!"}

            return make_response(jsonify(result), 409)

        user_email_exists = user_datastore.find_user(email=data["email"])

        if user_email_exists:
            result = {"message": "Email already exists!"}

            return make_response(jsonify(result), 409)

        name = data.get("name")
        username = data.get("username")
        email = data.get("email")
        age = data.get("age")
        gender = data.get("gender")
        contact = data.get("contact") 
        password = data.get("password") 

        if len(password) < 8:
            result = {"message": "Password must be at least 8 characters long!"}

            return make_response(jsonify(result), 400)

        patient_role = user_datastore.find_role("patient")

        new_user = user_datastore.create_user(
            username=username,
            email=email,
            password=hash_password(password),
            user_type="patient",
            roles=[patient_role]
        )

        db.session.add(new_user)
        db.session.flush()  # To get the new_user.id before committing

        new_patient = Patient(
            user_id=new_user.id,
            name=name,
            email=email,
            age=int(age),
            gender=gender,
            contact=contact
        )

        db.session.add(new_patient)
        db.session.commit()

        result = {
            "message": "Patient registered successfully!",
            "user": {
                "username": new_user.username,
                "email": new_user.email,
                "user_type": new_user.user_type,
                "roles": [role.name for role in new_user.roles],
            },
        }

        return make_response(jsonify(result), 201)


class CheckUsernameAvailability(Resource):
    def post(self):
        data = request.get_json()

        if not data or not data.get("username"):
            return make_response(jsonify({"message": "Username is required"}), 400)

        user = user_datastore.find_user(username=data["username"])

        if user:
            return make_response(jsonify({"available": False}), 200)
        else:
            return make_response(jsonify({"available": True}), 200)


class CheckEmailAvailability(Resource):
    def post(self):
        data = request.get_json()

        if not data or not data.get("email"):
            return make_response(jsonify({"message": "Email is required"}), 400)

        user = user_datastore.find_user(email=data["email"])

        if user:
            return make_response(jsonify({"available": False}), 200)
        else:
            return make_response(jsonify({"available": True}), 200)

