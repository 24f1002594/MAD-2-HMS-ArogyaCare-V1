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
        <p>Hi {patient.name},</p>
        <p>Your appointment has been successfully booked.</p>
        <p><strong>Doctor:</strong> Dr. {doctor.name}</p>
        <p><strong>Specialization:</strong> {doctor.specialization}</p>
        <p><strong>Date & Time:</strong> {appt_dt}</p>
        <p><strong>Visit Type:</strong> {appointment.visit_type or 'Consultation'}</p>
        <p>Please arrive 10 minutes early.</p>
    """
    patient_html = get_email_template("Appointment Confirmation", patient_content)
    msg_patient = Message(
        subject="Appointment Confirmation - Aarogya Care",
        recipients=[patient.user.email],
        html=patient_html
    )
    mail.send(msg_patient)

    # Email to Doctor
    doctor_content = f"""
        <p>Hi Dr. {doctor.name},</p>
        <p>A new appointment has been booked.</p>
        <p><strong>Patient:</strong> {patient.name}</p>
        <p><strong>Date & Time:</strong> {appt_dt}</p>
        <p><strong>Visit Type:</strong> {appointment.visit_type or 'Consultation'}</p>
    """
    doctor_html = get_email_template("New Appointment Booking", doctor_content)
    msg_doctor = Message(
        subject="New Appointment Booking - Aarogya Care",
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
        <p>Hi {patient.name},</p>
        <p>Your appointment has been cancelled.</p>
        <p><strong>Doctor:</strong> Dr. {doctor.name}</p>
        <p><strong>Date & Time:</strong> {appt_dt}</p>
        <p>If you did not cancel this, please contact us immediately.</p>
    """
    patient_html = get_email_template("Appointment Cancellation", patient_content)
    msg_patient = Message(
        subject="Appointment Cancellation - Aarogya Care",
        recipients=[patient.user.email],
        html=patient_html
    )
    mail.send(msg_patient)

    # Email to Doctor
    doctor_content = f"""
        <p>Hi Dr. {doctor.name},</p>
        <p>An appointment has been cancelled.</p>
        <p><strong>Patient:</strong> {patient.name}</p>
        <p><strong>Date & Time:</strong> {appt_dt}</p>
    """
    doctor_html = get_email_template("Appointment Cancellation", doctor_content)
    msg_doctor = Message(
        subject="Appointment Cancellation - Aarogya Care",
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
        <p>Hi Dr. {doctor.name},</p>
        <p>Your account has been created on the Hospital Management System (HMS).</p>
        <p><strong>Username:</strong> {doctor.user.username}</p>
        <p><strong>Password:</strong> {password}</p>
        <p>Please login and change your password immediately.</p>
    """
    html = get_email_template("Welcome to Aarogya Care", content)

    msg = Message(
        subject="Your Aarogya Care Account Details",
        recipients=[doctor.user.email],
        html=html
    )
    mail.send(msg)
    return f"Sent login details to Doctor {doctor_id}"
