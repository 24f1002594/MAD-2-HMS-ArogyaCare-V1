from flask_restful import Resource
from flask import request, jsonify
from flask_security import auth_required, current_user, roles_required
from models import (
    db,
    User,
    Doctor,
    Patient,
    Appointment,
    Treatment,
    DoctorAvailability,
)
from datetime import datetime, timedelta
from cache import cache
from celery_tasks.email import booking_confirmation, booking_cancellation, booking_reschedule
from celery_tasks.reports import patient_history_export
from celery.result import AsyncResult
import hashlib
import json


def get_ist_today():
    """Return today's date in IST (UTC+5:30) without requiring pytz."""
    return (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()


def get_ist_now():
    """Return current datetime in IST (UTC+5:30) without requiring pytz."""
    return datetime.utcnow() + timedelta(hours=5, minutes=30)


class DoctorSearchResource(Resource):
    """Search doctors by specialization or name"""

    @auth_required("token")
    def get(self):
        """Search for doctors — results cached for 2 minutes per unique query"""
        try:
            search = request.args.get("search", "")
            specialization = request.args.get("specialization", "")

            # Cache lookup (version-aware so availability changes bust the cache)
            search_ver = cache.get("doctor_search_version") or 0
            params_key = json.dumps(
                {"search": search, "specialization": specialization},
                sort_keys=True
            )
            cache_key = f"doctor_search_v{search_ver}_{hashlib.md5(params_key.encode()).hexdigest()}"
            cached = cache.get(cache_key)
            if cached is not None:
                return jsonify(cached)

            query = Doctor.query.filter_by(status="active")

            if search:
                query = query.filter(
                    db.or_(
                        Doctor.name.ilike(f"%{search}%"),
                        Doctor.specialization.ilike(f"%{search}%"),
                    )
                )

            if specialization:
                query = query.filter(Doctor.specialization.ilike(f"%{specialization}%"))

            doctors = query.all()

            result = []
            for d in doctors:
                # Count available date+shift entries for next 7 days
                today = get_ist_today()
                end_date = today + timedelta(days=7)
                available_slots = DoctorAvailability.query.filter(
                    DoctorAvailability.doctor_id == d.id,
                    DoctorAvailability.date >= today,
                    DoctorAvailability.date <= end_date,
                ).count()

                result.append(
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
                        "available_slots": available_slots,
                    }
                )

            # Cache results for 2 minutes (120 s)
            cache.set(cache_key, result, timeout=120)
            return jsonify(result)
        except Exception as e:
            return {"message": f"Error searching doctors: {str(e)}"}, 500


class PatientAppointmentListResource(Resource):
    """Manage patient appointments — list and booking"""

    @auth_required("token")
    @roles_required("patient")
    def get(self):
        """Get all appointments for logged-in patient"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            filter_val = request.args.get('filter', 'all')

            query = Appointment.query.filter_by(patient_id=patient.id)
            today = get_ist_today()

            if filter_val == 'today':
                query = query.filter(db.func.date(Appointment.appointment_datetime) == today)
            elif filter_val == 'upcoming':
                tomorrow = today + timedelta(days=1)
                week_end = today + timedelta(days=7)
                query = query.filter(
                    db.func.date(Appointment.appointment_datetime) >= tomorrow,
                    db.func.date(Appointment.appointment_datetime) <= week_end
                )
            elif filter_val == 'past':
                query = query.filter(db.func.date(Appointment.appointment_datetime) < today)
            elif filter_val in ('completed', 'scheduled', 'cancelled'):
                query = query.filter_by(status=filter_val)
            # 'all' -> no additional filter

            appointments = query.order_by(Appointment.appointment_datetime.desc()).all()

            return jsonify(
                [
                    {
                        "id": a.id,
                        "doctor_id": a.doctor_id,
                        "doctor_name": a.doctor.name if a.doctor else None,
                        "doctor_specialization": (
                            a.doctor.specialization if a.doctor else None
                        ),
                        "department": a.department,
                        "visit_type": a.visit_type,
                        "appointment_datetime": (
                            a.appointment_datetime.isoformat()
                            if a.appointment_datetime
                            else None
                        ),
                        "status": a.status,
                        "has_treatment": a.treatment is not None,
                        "treatment": {
                            "diagnosis": a.treatment.diagnosis if a.treatment else None,
                            "prescription": a.treatment.prescription if a.treatment else None,
                            "notes": a.treatment.notes if a.treatment else None,
                        } if a.treatment else None,
                    }
                    for a in appointments
                ]
            )
        except Exception as e:
            return {"message": f"Error fetching appointments: {str(e)}"}, 500

    @auth_required("token")
    @roles_required("patient")
    def post(self):
        """Book new appointment"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            data = request.get_json()
            doctor_id = data.get("doctor_id")
            appointment_datetime = datetime.fromisoformat(
                data.get("appointment_datetime")
            )
            visit_type = data.get("visit_type", "consultation")

            # Get doctor
            doctor = Doctor.query.get_or_404(doctor_id)

            # Reject bookings with blacklisted / inactive doctors
            if doctor.status != 'active':
                return {"message": "This doctor is not currently available for appointments"}, 400

            # Check if the requested slot is already booked (not cancelled)
            existing = Appointment.query.filter(
                Appointment.doctor_id == doctor_id,
                Appointment.appointment_datetime == appointment_datetime,
                Appointment.status != 'cancelled'
            ).first()

            if existing:
                return {"message": "This time slot is already booked"}, 400

            # Create appointment
            appointment = Appointment(
                patient_id=patient.id,
                doctor_id=doctor_id,
                department=doctor.specialization,
                visit_type=visit_type,
                appointment_datetime=appointment_datetime,
                status="scheduled",
            )
            db.session.add(appointment)
            db.session.commit()

            # Invalidate availability cache for this doctor
            cache.delete(f"doctor_avail_{doctor_id}")
            ver = cache.get("doctor_search_version") or 0
            cache.set("doctor_search_version", ver + 1, timeout=86400)
            booking_confirmation.delay(appointment.id)

            return {
                "message": "Appointment booked successfully",
                "id": appointment.id,
            }, 201
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error booking appointment: {str(e)}"}, 500


class PatientAppointmentResource(Resource):
    """Get, reschedule or cancel a specific appointment"""

    @auth_required("token")
    @roles_required("patient")
    def get(self, id):
        """Get appointment details"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            appointment = Appointment.query.get_or_404(id)

            if appointment.patient_id != patient.id:
                return {"message": "Unauthorized"}, 403

            result = {
                "id": appointment.id,
                "doctor_id": appointment.doctor_id,
                "doctor_name": appointment.doctor.name if appointment.doctor else None,
                "doctor_specialization": (
                    appointment.doctor.specialization if appointment.doctor else None
                ),
                "department": appointment.department,
                "visit_type": appointment.visit_type,
                "appointment_datetime": (
                    appointment.appointment_datetime.isoformat()
                    if appointment.appointment_datetime
                    else None
                ),
                "status": appointment.status,
            }

            if appointment.treatment:
                result["treatment"] = {
                    "diagnosis": appointment.treatment.diagnosis,
                    "prescription": appointment.treatment.prescription,
                    "notes": appointment.treatment.notes,
                }

            return jsonify(result)
        except Exception as e:
            return {"message": f"Error fetching appointment: {str(e)}"}, 500

    @auth_required("token")
    @roles_required("patient")
    def put(self, id):
        """Reschedule appointment"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            appointment = Appointment.query.get_or_404(id)

            if appointment.patient_id != patient.id:
                return {"message": "Unauthorized"}, 403

            if appointment.status != "scheduled":
                return {"message": "Can only reschedule scheduled appointments"}, 400

            data = request.get_json()
            new_datetime = datetime.fromisoformat(data.get("appointment_datetime"))

            # Check for conflicts (not cancelled)
            existing = Appointment.query.filter(
                Appointment.id != id,
                Appointment.doctor_id == appointment.doctor_id,
                Appointment.appointment_datetime == new_datetime,
                Appointment.status != 'cancelled'
            ).first()

            if existing:
                return {"message": "This time slot is already booked"}, 400

            appointment.appointment_datetime = new_datetime
            db.session.commit()

            # Notify patient and doctor
            booking_reschedule.delay(appointment.id)

            # Invalidate availability cache
            cache.delete(f"doctor_avail_{appointment.doctor_id}")
            ver = cache.get("doctor_search_version") or 0
            cache.set("doctor_search_version", ver + 1, timeout=86400)
            return {"message": "Appointment rescheduled successfully"}, 200
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error rescheduling appointment: {str(e)}"}, 500

    @auth_required("token")
    @roles_required("patient")
    def delete(self, id):
        """Cancel appointment"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            appointment = Appointment.query.get_or_404(id)

            if appointment.patient_id != patient.id:
                return {"message": "Unauthorized"}, 403

            if appointment.status != "scheduled":
                return {"message": "Can only cancel scheduled appointments"}, 400

            appointment.status = "cancelled"
            db.session.commit()

            # Invalidate availability cache so patients see freed slot
            cache.delete(f"doctor_avail_{appointment.doctor_id}")
            ver = cache.get("doctor_search_version") or 0
            cache.set("doctor_search_version", ver + 1, timeout=86400)
            booking_cancellation.delay(appointment.id)
            return {"message": "Appointment cancelled successfully"}, 200
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error cancelling appointment: {str(e)}"}, 500


class PatientTreatmentHistoryResource(Resource):
    """Get patient treatment history"""

    @auth_required("token")
    @roles_required("patient")
    def get(self):
        """Get all appointments with treatment details for logged-in patient"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            appointments = (
                Appointment.query.filter_by(patient_id=patient.id)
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
                    }
                history.append(item)

            return jsonify(history)
        except Exception as e:
            return {"message": f"Error fetching treatment history: {str(e)}"}, 500


class PatientDashboardStatsResource(Resource):
    """Get patient dashboard statistics and data"""

    @auth_required("token")
    @roles_required("patient")
    def get(self):
        """Get dashboard data for logged-in patient"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            today = get_ist_now()
            today_date = get_ist_today()

            # Get today's scheduled appointments
            todays_appointments = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                db.func.date(Appointment.appointment_datetime) == today_date,
                Appointment.status.in_(["scheduled", "confirmed"]),
            ).all()

            # Get upcoming appointments (future)
            upcoming_appointments = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                Appointment.appointment_datetime >= today,
                Appointment.status.in_(["scheduled", "confirmed"]),
            ).order_by(Appointment.appointment_datetime).all()

            # Get completed appointments
            past_appointments = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                Appointment.status == "completed",
            ).order_by(Appointment.appointment_datetime.desc()).all()

            # Get all unique specializations from active doctors
            specializations = db.session.query(Doctor.specialization).filter(
                Doctor.status == "active"
            ).distinct().all()
            specializations = [s[0] for s in specializations if s[0]]

            return jsonify(
                {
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
                    "today_appointments_count": len(todays_appointments),
                    "upcoming_count": len(upcoming_appointments),
                    "past_count": len(past_appointments),
                    "specializations": specializations,
                    "upcoming_appointments": [
                        {
                            "id": a.id,
                            "doctor_id": a.doctor_id,
                            "doctor_name": a.doctor.name if a.doctor else None,
                            "doctor_specialization": (
                                a.doctor.specialization if a.doctor else None
                            ),
                            "department": a.department,
                            "visit_type": a.visit_type,
                            "appointment_datetime": (
                                a.appointment_datetime.isoformat()
                                if a.appointment_datetime
                                else None
                            ),
                            "status": a.status,
                        }
                        for a in upcoming_appointments
                    ],
                    "past_appointments": [
                        {
                            "id": a.id,
                            "doctor_id": a.doctor_id,
                            "doctor_name": a.doctor.name if a.doctor else None,
                            "doctor_specialization": (
                                a.doctor.specialization if a.doctor else None
                            ),
                            "department": a.department,
                            "appointment_datetime": (
                                a.appointment_datetime.isoformat()
                                if a.appointment_datetime
                                else None
                            ),
                            "status": a.status,
                            "has_treatment": a.treatment is not None,
                            "treatment": {
                                "diagnosis": a.treatment.diagnosis if a.treatment else None,
                                "prescription": a.treatment.prescription if a.treatment else None,
                                "notes": a.treatment.notes if a.treatment else None,
                            } if a.treatment else None,
                        }
                        for a in past_appointments
                    ],
                }
            )
        except Exception as e:
            return {"message": f"Error fetching dashboard data: {str(e)}"}, 500


class PatientProfileResource(Resource):
    """Manage patient profile"""

    @auth_required("token")
    @roles_required("patient")
    def get(self):
        """Get patient profile"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            return jsonify({
                "id": patient.id,
                "user_id": patient.user_id,
                "name": patient.name,
                "age": patient.age,
                "gender": patient.gender,
                "contact": patient.contact,
                "email": patient.email,
                "address": patient.address,
                "status": patient.status,
            })
        except Exception as e:
            return {"message": f"Error fetching profile: {str(e)}"}, 500

    @auth_required("token")
    @roles_required("patient")
    def put(self):
        """Update patient profile"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            data = request.get_json()

            if "name" in data:
                patient.name = data["name"]
            if "age" in data:
                patient.age = data["age"]
            if "gender" in data:
                patient.gender = data["gender"]
            if "contact" in data:
                patient.contact = data["contact"]
            if "email" in data:
                patient.email = data["email"]
            if "address" in data:
                patient.address = data["address"]

            # Keep User record in sync
            user = User.query.get(patient.user_id)
            if user:
                if "name" in data:
                    user.username = data["name"]
                if "email" in data:
                    user.email = data["email"]

            db.session.commit()
            return {"message": "Profile updated successfully"}, 200
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating profile: {str(e)}"}, 500


class DoctorAvailabilityViewResource(Resource):
    """View doctor's available dates and shifts (patient-facing)"""

    @auth_required("token")
    @roles_required("patient")
    def get(self, doctor_id):
        """Get available date+shift entries for a specific doctor — cached for 5 min"""
        try:
            doctor = Doctor.query.get_or_404(doctor_id)

            if doctor.status != "active":
                return {"message": "Doctor is not available for appointments"}, 400

            # Cache lookup
            cache_key = f"doctor_avail_{doctor_id}"
            cached = cache.get(cache_key)
            if cached is not None:
                return jsonify(cached)

            today = get_ist_today()
            end_date = today + timedelta(days=7)

            availability = DoctorAvailability.query.filter(
                DoctorAvailability.doctor_id == doctor_id,
                DoctorAvailability.date >= today,
                DoctorAvailability.date <= end_date,
            ).order_by(
                DoctorAvailability.date, DoctorAvailability.shift
            ).all()

            result = {
                "doctor": {
                    "id": doctor.id,
                    "name": doctor.name,
                    "age": doctor.age,
                    "gender": doctor.gender,
                    "specialization": doctor.specialization,
                    "experience": doctor.experience,
                    "qualification": doctor.qualification,
                    "consultation_fee": doctor.consultation_fee,
                    "description": doctor.description
                },
                "available_dates": [{
                    "id": av.id,
                    "date": av.date.isoformat(),
                    "shift": av.shift
                } for av in availability]
            }

            # Cache for 5 minutes — invalidated on booking/cancel/slot changes
            cache.set(cache_key, result, timeout=300)
            return jsonify(result)
        except Exception as e:
            return {"message": f"Error fetching availability: {str(e)}"}, 500


class PatientExportHistoryResource(Resource):
    """Trigger async CSV export of patient's treatment history"""

    @auth_required("token")
    @roles_required("patient")
    def post(self):
        """Enqueue a Celery task that generates and emails the CSV export"""
        try:
            patient = Patient.query.filter_by(user_id=current_user.id).first()
            if not patient:
                return {"message": "Patient profile not found"}, 404

            task = patient_history_export.delay(patient.id)

            return {
                "message": "Export started! You will receive an email with the CSV once it is ready.",
                "task_id": task.id
            }, 202
        except Exception as e:
            return {"message": f"Error starting export: {str(e)}"}, 500


class PatientExportTaskStatusResource(Resource):
    """Poll status of a CSV export Celery task"""

    @auth_required("token")
    @roles_required("patient")
    def get(self, task_id):
        """Return current state of the export task"""
        try:
            result = AsyncResult(task_id)
            state = result.state

            if state == 'PENDING':
                return {
                    "status": "pending",
                    "message": "Your export is queued and will be processed shortly."
                }, 200
            elif state == 'STARTED':
                return {
                    "status": "processing",
                    "message": "Generating your CSV export..."
                }, 200
            elif state == 'SUCCESS':
                return {
                    "status": "completed",
                    "message": "Export complete! Check your email for the CSV attachment."
                }, 200
            elif state == 'FAILURE':
                return {
                    "status": "failed",
                    "message": "Export failed. Please try again."
                }, 200
            else:
                return {
                    "status": state.lower(),
                    "message": "Processing..."
                }, 200
        except Exception as e:
            return {"message": f"Error checking task status: {str(e)}"}, 500
