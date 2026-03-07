from celery import shared_task
from celery_tasks.email_template import get_email_template
from flask_mail import Message
from models import Appointment, Doctor


@shared_task
def booking_confirmation(appointment_id):
    from app import mail
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return f"Appointment {appointment_id} not found"

    patient = appointment.patient
    doctor = appointment.doctor

    if not (patient and patient.user and doctor and doctor.user):
        return "Missing user details for email"

    appt_dt = appointment.appointment_datetime.strftime("%d %b %Y at %I:%M %p") if appointment.appointment_datetime else "N/A"

    # Email to Patient
    patient_content = f"""
        <p>Dear {patient.name},</p>
        <p>Your appointment has been confirmed. Here are the details:</p>
        <ul>
            <li><strong>Consulting Doctor:</strong> Dr. {doctor.name} ({doctor.specialization})</li>
            <li><strong>Scheduled For:</strong> {appt_dt}</li>
            <li><strong>Visit Category:</strong> {appointment.visit_type or 'General Consultation'}</li>
        </ul>
        <p>Please carry a valid ID and arrive a few minutes early for check-in.</p>
    """
    patient_html = get_email_template("Appointment Confirmed", patient_content)
    msg_patient = Message(
        subject="Your Appointment is Confirmed - Aarogya Care",
        recipients=[patient.user.email],
        html=patient_html
    )
    mail.send(msg_patient)

    # Email to Doctor
    doctor_content = f"""
        <p>Dear Dr. {doctor.name},</p>
        <p>A patient has scheduled a new appointment with you.</p>
        <ul>
            <li><strong>Patient Name:</strong> {patient.name}</li>
            <li><strong>Appointment:</strong> {appt_dt}</li>
            <li><strong>Reason for Visit:</strong> {appointment.visit_type or 'General Consultation'}</li>
        </ul>
        <p>Please review your schedule in the portal.</p>
    """
    doctor_html = get_email_template("New Patient Appointment", doctor_content)
    msg_doctor = Message(
        subject="New Appointment Scheduled - Aarogya Care",
        recipients=[doctor.user.email],
        html=doctor_html
    )
    mail.send(msg_doctor)

    return f"Sent booking confirmation for Appointment {appointment_id}"


@shared_task
def booking_cancellation(appointment_id):
    from app import mail
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return f"Appointment {appointment_id} not found"

    patient = appointment.patient
    doctor = appointment.doctor

    if not (patient and patient.user and doctor and doctor.user):
        return "Missing user details for email"

    appt_dt = appointment.appointment_datetime.strftime("%d %b %Y at %I:%M %p") if appointment.appointment_datetime else "N/A"

    # Email to Patient
    patient_content = f"""
        <p>Dear {patient.name},</p>
        <p>We regret to inform you that your appointment has been cancelled.</p>
        <ul>
            <li><strong>Cancelled Visit:</strong> {appt_dt}</li>
            <li><strong>Doctor:</strong> Dr. {doctor.name}</li>
        </ul>
        <p>If this was unexpected, please contact us or rebook through the patient portal.</p>
    """
    patient_html = get_email_template("Appointment Cancelled", patient_content)
    msg_patient = Message(
        subject="Appointment Cancelled - Aarogya Care",
        recipients=[patient.user.email],
        html=patient_html
    )
    mail.send(msg_patient)

    # Email to Doctor
    doctor_content = f"""
        <p>Dear Dr. {doctor.name},</p>
        <p>The following appointment has been cancelled and removed from your schedule.</p>
        <ul>
            <li><strong>Patient:</strong> {patient.name}</li>
            <li><strong>Was Scheduled For:</strong> {appt_dt}</li>
        </ul>
    """
    doctor_html = get_email_template("Appointment Cancelled", doctor_content)
    msg_doctor = Message(
        subject="Appointment Cancelled - Aarogya Care",
        recipients=[doctor.user.email],
        html=doctor_html
    )
    mail.send(msg_doctor)

    return f"Sent cancellation emails for Appointment {appointment_id}"


@shared_task
def doctor_login(doctor_id, password):
    from app import mail
    doctor = Doctor.query.get(doctor_id)
    if not doctor or not doctor.user:
        return f"Doctor {doctor_id} not found"

    content = f"""
        <p>Dear Dr. {doctor.name},</p>
        <p>Welcome aboard! Your account on <strong>Aarogya Care</strong> has been set up and is ready to use.</p>
        <ul>
            <li><strong>Username:</strong> {doctor.user.username}</li>
            <li><strong>Temporary Password:</strong> {password}</li>
        </ul>
        <p>For your security, please sign in and update your password at the earliest.</p>
    """
    html = get_email_template("Welcome to Aarogya Care", content)

    msg = Message(
        subject="Your Aarogya Care Account Details",
        recipients=[doctor.user.email],
        html=html
    )
    mail.send(msg)
    return f"Sent login details to Doctor {doctor_id}"
