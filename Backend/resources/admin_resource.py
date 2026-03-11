from datetime import datetime, timedelta

from flask import request, jsonify, make_response
from flask_restful import Resource
from flask_security import auth_required, current_user, roles_required, hash_password

from database import db
from models import Appointment, Doctor, DoctorAvailability, Patient, Treatment, User
from cache import cache
from user_datastore import user_datastore
from celery_tasks.email import doctor_login as send_doctor_login_email


def get_ist_now():
    """Return current datetime in IST (UTC+5:30)"""
    return datetime.utcnow() + timedelta(hours=5, minutes=30)


# ──────────────────────────────────────────────
# Doctor management
# ──────────────────────────────────────────────

class DoctorListResource(Resource):
    """GET - list all doctors   &   POST - create a doctor """

    @auth_required("token")
    def get(self):
        doctors = Doctor.query.all()
        result = [
            {
                "id": d.id,
                "user_id": d.user_id,
                "name": d.name,
                "age": d.age,
                "gender": d.gender,
                "specialization": d.specialization,
                "experience": d.experience,
                "qualification": d.qualification,
                "consultation_fee": d.consultation_fee,
                "description": d.description,
                "contact": d.contact,
                "email": d.email,
                "registration_no": d.registration_no,
                "status": d.status,
            }
            for d in doctors
        ]
        return make_response(jsonify(result), 200)

    @auth_required("token")
    @roles_required("admin")
    def post(self):
        data = request.get_json()

        required = (
            "name", "age", "gender", "experience", "specialization",
            "qualification", "contact", "email", "registration_no",
        )
        if not data or not all(data.get(f) for f in required):
            return make_response(
                jsonify({"message": "All fields are required to add a new doctor!"}), 400
            )

        if int(data["age"]) < 18:
            return make_response(
                jsonify({"message": "Doctor age must be at least 18 years!"}), 400
            )
        
        # if username exists :
        if Doctor.query.filter_by(registration_no=data["registration_no"]).first():
            return make_response(
                jsonify({"message": "Doctor with this registration number already exists!"}), 409
            )
        
        # if email exists :
        if User.query.filter_by(email=data["email"]).first():
            return make_response(jsonify({"message": "Email already exists!"}), 409)

        doctor_role = user_datastore.find_role("doctor")

        new_user = user_datastore.create_user(
            username=data["name"],
            email=data["email"],
            password=hash_password("doctor123"),   # default – doctor should change on first login
            user_type="doctor",
            roles=[doctor_role],
        )
        db.session.flush()

        new_doctor = Doctor(
            user_id=new_user.id,
            name=data["name"],
            age=int(data["age"]),
            gender=data["gender"],
            specialization=data["specialization"],
            experience=data.get("experience"),
            qualification=data.get("qualification"),
            consultation_fee=data.get("consultation_fee", 0),
            description=data.get("description", ""),
            contact=data["contact"],
            email=data["email"],
            registration_no=data["registration_no"],
        )
        db.session.add(new_doctor)
        db.session.commit()

        try:
            send_doctor_login_email.delay(
                doctor_name=new_doctor.name,
                username=new_user.username,
                email=new_user.email,
                password="doctor123",
            )
        except Exception as e:
            print(f"Warning: Could not queue login email for doctor {new_doctor.id}: {e}")

        return make_response(jsonify({"message": "Doctor added successfully!"}), 201)


class DoctorResource(Resource):
    """GET / PUT / PATCH / DELETE a single doctor by doctor_id"""

    @auth_required("token")
    def get(self, doctor_id):
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return make_response(jsonify({"message": "Doctor not found!"}), 404)

        return make_response(
            jsonify({
                "id": doctor.id,
                "user_id": doctor.user_id,
                "name": doctor.name,
                "age": doctor.age,
                "gender": doctor.gender,
                "specialization": doctor.specialization,
                "experience": doctor.experience,
                "qualification": doctor.qualification,
                "consultation_fee": doctor.consultation_fee,
                "description": doctor.description,
                "contact": doctor.contact,
                "email": doctor.email,
                "registration_no": doctor.registration_no,
                "status": doctor.status,
            }),
            200,
        )

    @auth_required("token")
    @roles_required("admin")
    def put(self, doctor_id):
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return make_response(jsonify({"message": "Doctor not found!"}), 404)

        data = request.get_json()

        doctor.name = data.get("name", doctor.name)
        doctor.age = data.get("age", doctor.age)
        doctor.gender = data.get("gender", doctor.gender)
        doctor.specialization = data.get("specialization", doctor.specialization)
        doctor.experience = data.get("experience", doctor.experience)
        doctor.qualification = data.get("qualification", doctor.qualification)
        doctor.consultation_fee = data.get("consultation_fee", doctor.consultation_fee)
        doctor.description = data.get("description", doctor.description)
        doctor.contact = data.get("contact", doctor.contact)
        doctor.email = data.get("email", doctor.email)
        doctor.registration_no = data.get("registration_no", doctor.registration_no)

        user = User.query.get(doctor.user_id)
        if user:
            user.username = data.get("name", user.username)
            user.email = data.get("email", user.email)

        db.session.commit()
        return make_response(jsonify({"message": "Doctor details updated successfully!"}), 200)

    @auth_required("token")
    @roles_required("admin")
    def patch(self, doctor_id):
        """Toggle blacklist <-> active status."""
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return make_response(jsonify({"message": "Doctor not found!"}), 404)

        user = User.query.get(doctor.user_id)
        if doctor.status == "blacklisted":
            doctor.status = "active"
            if user:
                user.active = True
            msg = "Doctor has been restored successfully!"
        else:
            doctor.status = "blacklisted"
            if user:
                user.active = False
            msg = "Doctor has been blacklisted successfully!"

        db.session.commit()
        return make_response(jsonify({"message": msg}), 200)

    @auth_required("token")
    @roles_required("admin")
    def delete(self, doctor_id):
        doctor = Doctor.query.get(doctor_id)
        if not doctor:
            return make_response(jsonify({"message": "Doctor not found!"}), 404)

        # Deleting the User triggers the full cascade chain:
        #   User → Doctor → Appointments → Treatments
        #   User → Doctor → DoctorAvailability
        #   User → UserRole (via secondary, handled automatically)
        db.session.delete(doctor.user)
        db.session.commit()

        # Invalidate caches so patients no longer see this doctor
        cache.delete(f"doctor_avail_{doctor_id}")
        ver = cache.get("doctor_search_version") or 0
        cache.set("doctor_search_version", ver + 1, timeout=86400)

        return make_response(jsonify({"message": "Doctor deleted successfully!"}), 200)


# ──────────────────────────────────────────────
# Patient management
# ──────────────────────────────────────────────

class PatientResource(Resource):
    """GET / PUT / PATCH / DELETE a single patient by patient_id"""

    @auth_required("token")
    def get(self, patient_id):
        patient = Patient.query.get(patient_id)
        if not patient:
            return make_response(jsonify({"message": "Patient not found!"}), 404)

        return make_response(
            jsonify({
                "id": patient.id,
                "user_id": patient.user_id,
                "status": patient.status,
                "name": patient.name,
                "username": patient.user.username if patient.user else None,
                "age": patient.age,
                "gender": patient.gender,
                "contact": patient.contact,
                "email": patient.email,
            }),
            200,
        )

    @auth_required("token")
    @roles_required("admin")
    def put(self, patient_id):
        patient = Patient.query.get(patient_id)
        if not patient:
            return make_response(jsonify({"message": "Patient not found!"}), 404)

        data = request.get_json()

        patient.name = data.get("name", patient.name)
        patient.age = data.get("age", patient.age)
        patient.gender = data.get("gender", patient.gender)
        patient.contact = data.get("contact", patient.contact)
        patient.email = data.get("email", patient.email)

        user = User.query.get(patient.user_id)
        if user:
            user.username = data.get("username", user.username)
            user.email = data.get("email", user.email)
            if data.get("password"):
                user.password = data["password"]

        db.session.commit()
        return make_response(jsonify({"message": "Patient details updated successfully!"}), 200)

    @auth_required("token")
    @roles_required("admin")
    def patch(self, patient_id):
        """Toggle blacklist <-> active status."""
        patient = Patient.query.get(patient_id)
        if not patient:
            return make_response(jsonify({"message": "Patient not found!"}), 404)

        user = User.query.get(patient.user_id)
        if patient.status == "blacklisted":
            patient.status = "active"
            if user:
                user.active = True
            msg = "Patient has been restored successfully!"
        else:
            patient.status = "blacklisted"
            if user:
                user.active = False
            msg = "Patient has been blacklisted successfully!"

        db.session.commit()
        return make_response(jsonify({"message": msg}), 200)

    @auth_required("token")
    @roles_required("admin")
    def delete(self, patient_id):
        patient = Patient.query.get(patient_id)
        if not patient:
            return make_response(jsonify({"message": "Patient not found!"}), 404)

        # Collect affected doctor IDs for cache busting before deletion
        affected_doctor_ids = {a.doctor_id for a in patient.appointments}

        # Deleting the User triggers the full cascade chain:
        #   User → Patient → Appointments → Treatments
        #   User → UserRole (via secondary, handled automatically)
        db.session.delete(patient.user)
        db.session.commit()

        # Bust doctor availability caches for every affected doctor
        for doc_id in affected_doctor_ids:
            cache.delete(f"doctor_avail_{doc_id}")
        ver = cache.get("doctor_search_version") or 0
        cache.set("doctor_search_version", ver + 1, timeout=86400)

        return make_response(jsonify({"message": "Patient deleted successfully!"}), 200)


# ──────────────────────────────────────────────
# Dashboard stats
# ──────────────────────────────────────────────

class DashboardStatsResource(Resource):
    """
    GET /hms/admin_dashboard_stats
    Returns total counts & full lists of doctors, patients, and 
    today's scheduled appointments.
    """

    @auth_required("token")
    @roles_required("admin")
    def get(self):
        doctors = Doctor.query.all()
        patients = Patient.query.all()
        all_appointments = Appointment.query.all()
        scheduled_appointments = [a for a in all_appointments if a.status == "scheduled"]

        result = {
            "patients_count": len(patients),
            "doctors_count": len(doctors),
            "active_doctors_count": sum(1 for d in doctors if d.status == "active"),
            "total_appointments": len(all_appointments),
            "doctors": [
                {
                    "id": d.id,
                    "name": d.name,
                    "specialization": d.specialization,
                    "age": d.age,
                    "gender": d.gender,
                    "experience": d.experience,
                    "qualification": d.qualification,
                    "consultation_fee": d.consultation_fee,
                    "description": d.description,
                    "contact": d.contact,
                    "email": d.email,
                    "registration_no": d.registration_no,
                    "status": d.status,
                }
                for d in doctors
            ],
            "patients": [
                {
                    "id": p.id,
                    "name": p.name,
                    "username": p.user.username if p.user else None,
                    "age": p.age,
                    "gender": p.gender,
                    "contact": p.contact,
                    "email": p.email,
                    "status": p.status,
                }
                for p in patients
            ],
            "appointments": [
                {
                    "id": a.id,
                    "patient_id": a.patient_id,
                    "patient_name": a.patient.name if a.patient else None,
                    "age": a.patient.age if a.patient else None,
                    "doctor_id": a.doctor_id,
                    "department": a.department,
                    "date": a.appointment_datetime.strftime("%Y-%m-%d") if a.appointment_datetime else None,
                    "time": a.appointment_datetime.strftime("%H:%M") if a.appointment_datetime else None,
                    "status": a.status,
                }
                for a in scheduled_appointments
            ],
        }

        return make_response(jsonify(result), 200)


# ──────────────────────────────────────────────
# Doctor search
# ──────────────────────────────────────────────

class AdminDoctorSearchResource(Resource):
    """
    GET /hms/admin/search_doctors
    Query params: search, specialization, status
    """

    @auth_required("token")
    @roles_required("admin")
    def get(self):
        try:
            search = request.args.get("search", "")
            specialization = request.args.get("specialization", "")
            status = request.args.get("status", "")

            query = Doctor.query

            if search:
                query = query.filter(
                    db.or_(
                        Doctor.name.ilike(f"%{search}%"),
                        Doctor.specialization.ilike(f"%{search}%"),
                        Doctor.email.ilike(f"%{search}%"),
                        Doctor.registration_no.ilike(f"%{search}%"),
                    )
                )
            if specialization:
                query = query.filter(Doctor.specialization.ilike(f"%{specialization}%"))
            if status and status.lower() != "all":
                query = query.filter_by(status=status)

            doctors = query.all()
            result = [
                {
                    "id": d.id,
                    "name": d.name,
                    "age": d.age,
                    "gender": d.gender,
                    "specialization": d.specialization,
                    "experience": d.experience,
                    "qualification": d.qualification,
                    "consultation_fee": d.consultation_fee,
                    "description": d.description,
                    "contact": d.contact,
                    "email": d.email,
                    "registration_no": d.registration_no,
                    "status": d.status,
                }
                for d in doctors
            ]
            return make_response(jsonify(result), 200)
        except Exception as e:
            return make_response(jsonify({"message": f"Error searching doctors: {str(e)}"}), 500)


# ──────────────────────────────────────────────
# Patient search
# ──────────────────────────────────────────────

class AdminPatientSearchResource(Resource):
    """
    GET /hms/admin/search_patients
    Query params: search, contact, patient_id, status
    """

    @auth_required("token")
    @roles_required("admin")
    def get(self):
        try:
            search = request.args.get("search", "")
            contact = request.args.get("contact", "")
            patient_id = request.args.get("patient_id", "")
            status = request.args.get("status", "")

            query = Patient.query

            if search:
                query = query.filter(
                    db.or_(
                        Patient.name.ilike(f"%{search}%"),
                        Patient.email.ilike(f"%{search}%"),
                    )
                )
            if contact:
                query = query.filter(Patient.contact.ilike(f"%{contact}%"))
            if patient_id:
                try:
                    query = query.filter_by(id=int(patient_id))
                except ValueError:
                    pass
            if status and status.lower() != "all":
                query = query.filter_by(status=status)

            patients = query.all()
            result = [
                {
                    "id": p.id,
                    "name": p.name,
                    "username": p.user.username if p.user else None,
                    "age": p.age,
                    "gender": p.gender,
                    "contact": p.contact,
                    "email": p.email,
                    "status": p.status,
                }
                for p in patients
            ]
            return make_response(jsonify(result), 200)
        except Exception as e:
            return make_response(jsonify({"message": f"Error searching patients: {str(e)}"}), 500)


# ──────────────────────────────────────────────
# Appointment management
# ──────────────────────────────────────────────

class AdminAppointmentListResource(Resource):
    """
    GET    /hms/admin/appointments                   - filtered list
    PUT    /hms/admin/appointment/<id>               - update status/fields
    DELETE /hms/admin/appointment/<id>               - cancel appointment
    """

    @auth_required("token")
    @roles_required("admin")
    def get(self):
        try:
            filter_val = request.args.get("filter", "")
            status = request.args.get("status", "")
            appointment_type = request.args.get("type", "")
            doctor_id = request.args.get("doctor_id", "")
            patient_id = request.args.get("patient_id", "")

            query = Appointment.query
            now = get_ist_now()
            today = now.date()

            if filter_val == "today":
                query = query.filter(
                    db.func.date(Appointment.appointment_datetime) == today
                )
            elif filter_val == "upcoming":
                tomorrow = today + timedelta(days=1)
                week_end = today + timedelta(days=7)
                query = query.filter(
                    db.func.date(Appointment.appointment_datetime) >= tomorrow,
                    db.func.date(Appointment.appointment_datetime) <= week_end,
                )
            elif filter_val == "past":
                query = query.filter(
                    db.func.date(Appointment.appointment_datetime) < today
                )
            elif filter_val in ("completed", "scheduled", "cancelled"):
                query = query.filter_by(status=filter_val)
            else:
                if appointment_type == "upcoming":
                    query = query.filter(Appointment.appointment_datetime >= now)
                elif appointment_type == "past":
                    query = query.filter(Appointment.appointment_datetime < now)
                if status and status.lower() != "all":
                    query = query.filter_by(status=status)

            if doctor_id:
                try:
                    query = query.filter_by(doctor_id=int(doctor_id))
                except ValueError:
                    pass
            if patient_id:
                try:
                    query = query.filter_by(patient_id=int(patient_id))
                except ValueError:
                    pass

            appointments = query.order_by(
                Appointment.appointment_datetime.desc()
            ).all()

            result = [
                {
                    "id": a.id,
                    "patient_id": a.patient_id,
                    "patient_name": a.patient.name if a.patient else None,
                    "doctor_id": a.doctor_id,
                    "doctor_name": a.doctor.name if a.doctor else None,
                    "department": a.department,
                    "visit_type": a.visit_type,
                    "appointment_datetime": a.appointment_datetime.isoformat() if a.appointment_datetime else None,
                    "date": a.appointment_datetime.strftime("%Y-%m-%d") if a.appointment_datetime else None,
                    "time": a.appointment_datetime.strftime("%H:%M") if a.appointment_datetime else None,
                    "status": a.status,
                    "has_treatment": a.treatment is not None,
                    "treatment": {
                        "diagnosis": a.treatment.diagnosis,
                        "prescription": a.treatment.prescription,
                        "notes": a.treatment.notes,
                    } if a.treatment else None,
                }
                for a in appointments
            ]
            return make_response(jsonify(result), 200)
        except Exception as e:
            return make_response(
                jsonify({"message": f"Error fetching appointments: {str(e)}"}), 500
            )

    @auth_required("token")
    @roles_required("admin")
    def put(self, appointment_id=None):
        try:
            data = request.get_json()
            if appointment_id is None:
                appointment_id = data.get("appointment_id")

            appointment = Appointment.query.get(appointment_id)
            if not appointment:
                return make_response(jsonify({"message": "Appointment not found!"}), 404)

            if "status" in data:
                if data["status"] not in ("scheduled", "completed", "cancelled"):
                    return make_response(jsonify({"message": "Invalid status!"}), 400)
                appointment.status = data["status"]

            if "department" in data:
                appointment.department = data["department"]
            if "visit_type" in data:
                appointment.visit_type = data["visit_type"]

            db.session.commit()
            return make_response(
                jsonify({"message": "Appointment updated successfully!"}), 200
            )
        except Exception as e:
            db.session.rollback()
            return make_response(
                jsonify({"message": f"Error updating appointment: {str(e)}"}), 500
            )

    @auth_required("token")
    @roles_required("admin")
    def delete(self, appointment_id=None):
        try:
            if appointment_id is None:
                data = request.get_json()
                appointment_id = data.get("appointment_id")

            appointment = Appointment.query.get(appointment_id)
            if not appointment:
                return make_response(jsonify({"message": "Appointment not found!"}), 404)

            appointment.status = "cancelled"
            db.session.commit()
            return make_response(
                jsonify({"message": "Appointment cancelled successfully!"}), 200
            )
        except Exception as e:
            db.session.rollback()
            return make_response(
                jsonify({"message": f"Error cancelling appointment: {str(e)}"}), 500
            )


# ──────────────────────────────────────────────
# Patient treatment history (admin view)
# ──────────────────────────────────────────────

class AdminPatientTreatmentRecordsResource(Resource):
    """
    GET /hms/admin/patient/<patient_id>/treatment_records
    Full appointment + treatment history for a patient.
    """

    @auth_required("token")
    @roles_required("admin")
    def get(self, patient_id):
        try:
            patient = Patient.query.get_or_404(patient_id)

            appointments = (
                Appointment.query.filter_by(patient_id=patient_id)
                .order_by(Appointment.appointment_datetime.desc())
                .all()
            )

            history = []
            for apt in appointments:
                item = {
                    "id": apt.id,
                    "appointment_date": apt.appointment_datetime.isoformat() if apt.appointment_datetime else None,
                    "doctor_name": apt.doctor.name if apt.doctor else None,
                    "doctor_specialization": apt.doctor.specialization if apt.doctor else None,
                    "department": apt.department,
                    "visit_type": apt.visit_type,
                    "status": apt.status,
                    "treatment": None,
                }

                if apt.treatment:
                    item["treatment"] = {
                        "id": apt.treatment.id,
                        "diagnosis": apt.treatment.diagnosis,
                        "prescription": apt.treatment.prescription,
                        "notes": apt.treatment.notes,
                        "created_at": apt.treatment.created_at.isoformat() if apt.treatment.created_at else None,
                    }

                history.append(item)

            return {
                "patient": {
                    "id": patient.id,
                    "name": patient.name,
                    "age": patient.age,
                    "gender": patient.gender,
                    "contact": patient.contact,
                    "email": patient.email,
                    "address": patient.address,
                    "status": patient.status,
                },
                "total_appointments": len(history),
                "treatment_records": history,
            }, 200

        except Exception as e:
            return {"message": f"Error fetching patient treatment records: {str(e)}"}, 500
