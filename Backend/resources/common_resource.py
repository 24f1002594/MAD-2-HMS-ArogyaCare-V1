from flask_restful import Resource
from flask import request, jsonify
from flask_security import auth_required, current_user, verify_password, hash_password
from models import db, Doctor, Patient


class UserProfileResource(Resource):
    """Get or update the currently logged-in user's profile.

    Works for all roles (admin, doctor, patient).  The response shape varies
    by role so the frontend can render the right fields without knowing which
    role is active.
    """

    @auth_required("token")
    def get(self):
        """Return the profile of the currently authenticated user."""
        try:
            user_type = current_user.user_type

            profile = {
                "id": current_user.id,
                "username": current_user.username,
                "email": current_user.email,
                "user_type": user_type,
                "role": current_user.roles[0].name if current_user.roles else None,
            }

            if user_type == "doctor":
                doctor = Doctor.query.filter_by(user_id=current_user.id).first()
                if doctor:
                    profile["doctor_id"] = doctor.id
                    profile["name"] = doctor.name
                    profile["specialization"] = doctor.specialization
                    profile["experience"] = doctor.experience
                    profile["qualification"] = doctor.qualification
                    profile["contact"] = doctor.contact
                    profile["registration_no"] = doctor.registration_no

            elif user_type == "patient":
                patient = Patient.query.filter_by(user_id=current_user.id).first()
                if patient:
                    profile["patient_id"] = patient.id
                    profile["name"] = patient.name
                    profile["age"] = patient.age
                    profile["gender"] = patient.gender
                    profile["contact"] = patient.contact
                    profile["address"] = patient.address

            return jsonify(profile)
        except Exception as e:
            return {"message": f"Error fetching profile: {str(e)}"}, 500

    @auth_required("token")
    def put(self):
        """Update the currently authenticated user's profile."""
        try:
            data = request.get_json()
            user_type = current_user.user_type

            if user_type == "patient":
                patient = Patient.query.filter_by(user_id=current_user.id).first()
                if not patient:
                    return {"message": "Patient profile not found"}, 404

                if "name" in data:
                    patient.name = data["name"]
                if "age" in data:
                    patient.age = data["age"]
                if "gender" in data:
                    patient.gender = data["gender"]
                if "contact" in data:
                    patient.contact = data["contact"]
                if "address" in data:
                    patient.address = data["address"]
                if "email" in data:
                    patient.email = data["email"]
                    current_user.email = data["email"]

            elif user_type == "doctor":
                doctor = Doctor.query.filter_by(user_id=current_user.id).first()
                if not doctor:
                    return {"message": "Doctor profile not found"}, 404

                # Doctors can update contact details only
                if "contact" in data:
                    doctor.contact = data["contact"]
                if "email" in data:
                    doctor.email = data["email"]
                    current_user.email = data["email"]

            # Shared: username update
            if "username" in data:
                current_user.username = data["username"]

            # Password change — requires current password verification
            if data.get("new_password"):
                if not data.get("current_password"):
                    return {"message": "Current password is required to change your password"}, 400
                if not verify_password(data["current_password"], current_user.password):
                    return {"message": "Current password is incorrect"}, 401
                if len(data["new_password"]) < 8:
                    return {"message": "New password must be at least 8 characters long"}, 400
                current_user.password = hash_password(data["new_password"])

            db.session.commit()
            return {"message": "Profile updated successfully"}, 200

        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating profile: {str(e)}"}, 500
