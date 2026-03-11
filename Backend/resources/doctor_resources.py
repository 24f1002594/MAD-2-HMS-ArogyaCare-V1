from flask_restful import Resource
from flask import request, jsonify
from flask_security import auth_required, current_user, roles_required
from models import db, Doctor, Patient, Appointment, Treatment, DoctorAvailability
from datetime import datetime, timedelta, date, time
from cache import cache
from celery_tasks.email import diagnosis_update


def get_ist_today():
    """Return today's date in IST (UTC+5:30) without external libraries."""
    return (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()


# Slot definitions per shift
MORNING_SLOTS = ['09:00', '10:00', '11:00', '12:00']   # 9 AM – 1 PM (1 hr each)
EVENING_SLOTS = ['18:00', '19:00', '20:00']            # 6 PM – 9 PM (1 hr each)

VALID_SHIFTS = {'morning', 'evening'}


def generate_slots_for_shift(shift):
    """Return list of time strings for a given shift."""
    if shift == 'morning':
        return MORNING_SLOTS
    elif shift == 'evening':
        return EVENING_SLOTS
    return []


class DoctorAppointmentListResource(Resource):
    """Get doctor's appointments"""
    
    @auth_required("token")
    @roles_required('doctor')
    def get(self):
        """Get all appointments for logged-in doctor"""
        try:
            # Get doctor profile
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404
            
            # Get filter parameter
            filter_val = request.args.get('filter', 'all')

            query = Appointment.query.filter_by(doctor_id=doctor.id)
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
            # 'all' → no additional filter
            
            appointments = query.order_by(Appointment.appointment_datetime.desc()).all()
            
            return jsonify([{
                "id": a.id,
                "patient_id": a.patient_id,
                "patient_name": a.patient.name if a.patient else None,
                "patient_age": a.patient.age if a.patient else None,
                "patient_contact": a.patient.contact if a.patient else None,
                "department": a.department,
                "visit_type": a.visit_type,
                "appointment_datetime": a.appointment_datetime.isoformat() if a.appointment_datetime else None,
                "status": a.status,
                "has_treatment": a.treatment is not None
            } for a in appointments])
        except Exception as e:
            return {"message": f"Error fetching appointments: {str(e)}"}  , 500
    
    @auth_required("token")
    @roles_required('doctor')
    def put(self):
        """Update appointment status"""
        try:
            data = request.get_json()
            appointment_id = data.get('appointment_id')
            new_status = data.get('status')
            
            appointment = Appointment.query.get_or_404(appointment_id)
            
            # Verify doctor owns this appointment
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if appointment.doctor_id != doctor.id:
                return {"message": "Unauthorized"}, 403
            
            appointment.status = new_status
            db.session.commit()
            
            return {"message": "Appointment status updated"}, 200
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating appointment: {str(e)}"}  , 500


class DoctorAvailabilityResource(Resource):
    """Manage doctor availability (shift-based)"""

    @auth_required("token")
    @roles_required('doctor')
    def get(self):
        """Get doctor's availability for the next 7 days"""
        try:
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404

            today = get_ist_today()
            end_date = today + timedelta(days=7)

            availability = DoctorAvailability.query.filter(
                DoctorAvailability.doctor_id == doctor.id,
                DoctorAvailability.date >= today,
                DoctorAvailability.date <= end_date
            ).order_by(DoctorAvailability.date, DoctorAvailability.shift).all()

            return jsonify([{
                "id": av.id,
                "date": av.date.isoformat(),
                "shift": av.shift
            } for av in availability])
        except Exception as e:
            return {"message": f"Error fetching availability: {str(e)}"}, 500

    @auth_required("token")
    @roles_required('doctor')
    def post(self):
        """Submit a date + shift as available"""
        try:
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404

            data = request.get_json()
            raw_date = data.get('date')
            shift = data.get('shift', '').lower()

            if not raw_date:
                return {"message": "date is required"}, 400
            if shift not in VALID_SHIFTS:
                return {"message": "shift must be 'morning' or 'evening'"}, 400

            avail_date = datetime.fromisoformat(raw_date).date()
            today = get_ist_today()
            # Validate date is within today to today + 7 days (IST-aware)
            max_date = today + timedelta(days=6)

            if avail_date < today or avail_date > max_date:
                return {"message": "Date must be within the next 7 days"}, 400

            # Check duplicate (also enforced by DB unique constraint)
            existing = DoctorAvailability.query.filter_by(
                doctor_id=doctor.id,
                date=avail_date,
                shift=shift
            ).first()

            if existing:
                return {"message": "Availability for this date and shift already exists"}, 409

            availability = DoctorAvailability(
                doctor_id=doctor.id,
                date=avail_date,
                shift=shift
            )
            db.session.add(availability)
            db.session.commit()

            # Invalidate patient-facing caches
            cache.delete(f"doctor_avail_{doctor.id}")
            # Bump search-cache version so patients see updated slot counts
            ver = cache.get("doctor_search_version") or 0
            cache.set("doctor_search_version", ver + 1, timeout=86400)

            return {"message": "Availability added successfully", "id": availability.id}, 201
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error adding availability: {str(e)}"}, 500


class DoctorAvailabilitySlotsResource(Resource):
    """Generate free time slots for a doctor's date+shift dynamically"""

    @auth_required("token")
    def get(self):
        """
        GET /hms/doctor/slots?doctor_id=<id>&date=<YYYY-MM-DD>&shift=<morning|evening>
        Returns only unbooked 1-hr slots for that doctor/date/shift.
        """
        try:
            doctor_id = request.args.get('doctor_id', type=int)
            raw_date = request.args.get('date')
            shift = request.args.get('shift', '').lower()

            if not doctor_id or not raw_date or not shift:
                return {"message": "doctor_id, date, and shift are required"}, 400

            if shift not in VALID_SHIFTS:
                return {"message": "shift must be 'morning' or 'evening'"}, 400

            slot_date = datetime.fromisoformat(raw_date).date()

            # All slots for the shiftI 
            all_slots = generate_slots_for_shift(shift)

            # Fetch already-booked appointments for this doctor on this date
            # (exclude cancelled appointments)
            booked_appointments = Appointment.query.filter(
                Appointment.doctor_id == doctor_id,
                db.func.date(Appointment.appointment_datetime) == slot_date,
                Appointment.status != 'cancelled'
            ).all()

            booked_times = set()
            for apt in booked_appointments:
                booked_times.add(apt.appointment_datetime.strftime('%H:%M'))

            # Build free slots
            free_slots = []
            for slot_time in all_slots:
                if slot_time not in booked_times:
                    free_slots.append({
                        "time_slot": slot_time,
                        "datetime": f"{slot_date.isoformat()}T{slot_time}:00"
                    })

            return jsonify(free_slots)
        except Exception as e:
            return {"message": f"Error generating slots: {str(e)}"}, 500


class TreatmentResource(Resource):
    """Add or update treatment records"""
    
    @auth_required("token")
    @roles_required('doctor')
    def post(self):
        """Add treatment record for an appointment"""
        try:
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404
            
            data = request.get_json()
            appointment_id = data.get('appointment_id')
            
            appointment = Appointment.query.get_or_404(appointment_id)
            
            # Verify doctor owns this appointment
            if appointment.doctor_id != doctor.id:
                return {"message": "Unauthorized"}, 403
            
            # Create treatment record
            treatment = Treatment(
                appointment_id=appointment_id,
                patient_id=appointment.patient_id,
                doctor_id=doctor.id,
                diagnosis=data.get('diagnosis'),
                prescription=data.get('prescription'),
                notes=data.get('notes')
            )
            db.session.add(treatment)
            
            # Update appointment status to completed
            appointment.status = 'completed'
            
            db.session.commit()

            # Notify patient
            diagnosis_update.delay(appointment_id)

            return {"message": "Treatment added successfully", "id": treatment.id}, 201
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error adding treatment: {str(e)}"}, 500
    
    @auth_required("token")
    @roles_required('doctor')
    def put(self):
        """Update treatment record"""
        try:
            data = request.get_json()
            treatment_id = data.get('treatment_id')
            
            treatment = Treatment.query.get_or_404(treatment_id)
            
            # Verify doctor owns this treatment
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if treatment.doctor_id != doctor.id:
                return {"message": "Unauthorized"}, 403
            
            if 'diagnosis' in data:
                treatment.diagnosis = data['diagnosis']
            if 'prescription' in data:
                treatment.prescription = data['prescription']
            if 'notes' in data:
                treatment.notes = data['notes']
            
            db.session.commit()

            # Notify patient of updated diagnosis
            diagnosis_update.delay(treatment.appointment_id)

            return {"message": "Treatment updated successfully"}, 200
        except Exception as e:
            db.session.rollback()
            return {"message": f"Error updating treatment: {str(e)}"}, 500


class DoctorPatientListResource(Resource):
    """Get list of patients assigned to doctor"""
    
    @auth_required("token")
    @roles_required('doctor')
    def get(self):
        """Get all patients who have appointments with this doctor"""
        try:
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404
            
            # Get unique patients from appointments
            patient_ids = db.session.query(Appointment.patient_id).filter(
                Appointment.doctor_id == doctor.id
            ).distinct().all()
            
            patient_ids = [p[0] for p in patient_ids]
            patients = Patient.query.filter(Patient.id.in_(patient_ids)).all()
            
            return jsonify([{
                "id": p.id,
                "name": p.name,
                "age": p.age,
                "gender": p.gender,
                "contact": p.contact,
                "email": p.email,
                "last_visit": self._get_last_visit(p.id, doctor.id)
            } for p in patients])
        except Exception as e:
            return {"message": f"Error fetching patients: {str(e)}"}, 500
    
    def _get_last_visit(self, patient_id, doctor_id):
        """Helper to get last visit date"""
        last_appointment = Appointment.query.filter_by(
            patient_id=patient_id,
            doctor_id=doctor_id
        ).order_by(Appointment.appointment_datetime.desc()).first()
        
        if last_appointment:
            return last_appointment.appointment_datetime.isoformat()
        return None


class DoctorDashboardStatsResource(Resource):
    """Get doctor's dashboard statistics"""
    
    @auth_required("token")
    @roles_required('doctor')
    def get(self):
        """Get dashboard data for logged-in doctor"""
        try:
            # Get doctor profile
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404
            
            today = get_ist_today()
            week_end = today + timedelta(days=7)
            
            # Get today's appointments
            todays_appointments = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                db.func.date(Appointment.appointment_datetime) == today,
                Appointment.status.in_(['scheduled', 'confirmed'])
            ).order_by(Appointment.appointment_datetime).all()
            
            # Get upcoming week appointments (excluding today)
            upcoming_appointments = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                db.func.date(Appointment.appointment_datetime) > today,
                db.func.date(Appointment.appointment_datetime) <= week_end,
                Appointment.status.in_(['scheduled', 'confirmed'])
            ).order_by(Appointment.appointment_datetime).all()

            # Get completed appointments
            completed_appointments = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                Appointment.status == 'completed'
            ).order_by(Appointment.appointment_datetime.desc()).all()

            # Get unique patients
            patient_ids = db.session.query(Appointment.patient_id).filter(
                Appointment.doctor_id == doctor.id
            ).distinct().all()
            
            patient_ids = [p[0] for p in patient_ids]
            total_patients = len(patient_ids)
            
            # Get availability (new shift-based model)
            availability = DoctorAvailability.query.filter(
                DoctorAvailability.doctor_id == doctor.id,
                DoctorAvailability.date >= today,
                DoctorAvailability.date <= week_end
            ).order_by(DoctorAvailability.date, DoctorAvailability.shift).all()
            
            return jsonify({
                "doctor": {
                    "id": doctor.id,
                    "name": doctor.name,
                    "age": doctor.age,
                    "gender": doctor.gender,
                    "specialization": doctor.specialization,
                    "qualification": doctor.qualification,
                    "consultation_fee": doctor.consultation_fee,
                    "description": doctor.description,
                    "email": doctor.email
                },
                "today_appointments_count": len(todays_appointments),
                "upcoming_appointments_count": len(upcoming_appointments),
                "completed_appointments_count": len(completed_appointments),
                "total_patients": total_patients,
                "today_appointments": [{
                    "id": a.id,
                    "patient_id": a.patient_id,
                    "patient_name": a.patient.name if a.patient else None,
                    "patient_age": a.patient.age if a.patient else None,
                    "patient_contact": a.patient.contact if a.patient else None,
                    "patient_email": a.patient.email if a.patient else None,
                    "appointment_datetime": a.appointment_datetime.isoformat() if a.appointment_datetime else None,
                    "visit_type": a.visit_type,
                    "status": a.status,
                    "has_treatment": a.treatment is not None
                } for a in todays_appointments],
                "upcoming_appointments": [{
                    "id": a.id,
                    "patient_id": a.patient_id,
                    "patient_name": a.patient.name if a.patient else None,
                    "patient_age": a.patient.age if a.patient else None,
                    "appointment_datetime": a.appointment_datetime.isoformat() if a.appointment_datetime else None,
                    "visit_type": a.visit_type,
                    "status": a.status
                } for a in upcoming_appointments],
                "completed_appointments": [{
                    "id": a.id,
                    "patient_id": a.patient_id,
                    "patient_name": a.patient.name if a.patient else None,
                    "patient_age": a.patient.age if a.patient else None,
                    "patient_contact": a.patient.contact if a.patient else None,
                    "appointment_datetime": a.appointment_datetime.isoformat() if a.appointment_datetime else None,
                    "visit_type": a.visit_type,
                    "status": a.status,
                    "has_treatment": a.treatment is not None,
                    "treatment": {
                        "diagnosis": a.treatment.diagnosis if a.treatment else None,
                        "prescription": a.treatment.prescription if a.treatment else None,
                        "notes": a.treatment.notes if a.treatment else None,
                    } if a.treatment else None
                } for a in completed_appointments],
                "availability": [{
                    "id": av.id,
                    "date": av.date.isoformat(),
                    "shift": av.shift
                } for av in availability]
            })
        except Exception as e:
            return {"message": f"Error fetching dashboard data: {str(e)}"}, 500


class PatientHistoryResource(Resource):
    """Get patient's medical history"""
    
    @auth_required("token")
    @roles_required('doctor')
    def get(self, patient_id):
        """Get full medical history for a patient"""
        try:
            doctor = Doctor.query.filter_by(user_id=current_user.id).first()
            if not doctor:
                return {"message": "Doctor profile not found"}, 404
            
            patient = Patient.query.get_or_404(patient_id)
            
            # Get all appointments with treatments
            appointments = Appointment.query.filter_by(
                patient_id=patient_id
            ).order_by(Appointment.appointment_datetime.desc()).all()
            
            history = []
            for apt in appointments:
                item = {
                    "id": apt.id,
                    "appointment_date": apt.appointment_datetime.isoformat() if apt.appointment_datetime else None,
                    "doctor_name": apt.doctor.name if apt.doctor else None,
                    "doctor_specialization": apt.doctor.specialization if apt.doctor else None,
                    "visit_type": apt.visit_type,
                    "status": apt.status,
                    "treatment": None
                }
                
                if apt.treatment:
                    item["treatment"] = {
                        "id": apt.treatment.id,
                        "diagnosis": apt.treatment.diagnosis,
                        "prescription": apt.treatment.prescription,
                        "notes": apt.treatment.notes,
                        "created_at": apt.treatment.created_at.isoformat() if apt.treatment.created_at else None
                    }
                
                history.append(item)
            
            return jsonify({
                "patient": {
                    "id": patient.id,
                    "name": patient.name,
                    "age": patient.age,
                    "gender": patient.gender,
                    "contact": patient.contact,
                    "email": patient.email,
                    "address": patient.address
                },
                "history": history
            })
        except Exception as e:
            return {"message": f"Error fetching patient history: {str(e)}"}, 500
