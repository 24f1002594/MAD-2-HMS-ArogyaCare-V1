from celery import shared_task
from celery_tasks.email_template import get_email_template
from flask_mail import Message
from models import Appointment
from datetime import datetime, timedelta
from database import db


def _ist_today():
    """Return today's date in IST (UTC+5:30)."""
    return (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()


@shared_task
def daily_reminders():
    """Daily Beat job — sends appointment reminders to patients with same-day appointments."""
    from app import mail
    today = _ist_today()

    # Filter appointments whose datetime falls on today
    appts = Appointment.query.filter(
        db.func.date(Appointment.appointment_datetime) == today,
        Appointment.status == 'scheduled'
    ).all()

    sent = 0
    for appt in appts:
        if not (appt.patient and appt.patient.user and appt.doctor):
            continue

        patient_email = appt.patient.user.email
        patient_name = appt.patient.name
        doctor_name = appt.doctor.name
        appt_time = appt.appointment_datetime.strftime("%I:%M %p") if appt.appointment_datetime else "N/A"

        content = f"""
            <p>Dear {patient_name},</p>
            <p>We'd like to remind you about your scheduled visit with <strong>Dr. {doctor_name}</strong> later today.</p>
            <ul>
                <li><strong>Time:</strong> {appt_time}</li>
                <li><strong>Date:</strong> {today.strftime('%A, %d %B %Y')}</li>
            </ul>
            <p>Kindly reach the hospital at least 10 minutes before your appointment slot.</p>
        """
        html = get_email_template("Today's Appointment Reminder", content)

        msg = Message(
            subject=f"Reminder: Your Visit on {today.strftime('%d %b %Y')}",
            recipients=[patient_email],
            html=html
        )
        mail.send(msg)
        sent += 1

    return f"Sent {sent} reminders for {today}"
