from celery import shared_task
from celery_tasks.email_template import get_email_template
from flask_mail import Message
from models import Doctor, Appointment, Treatment, Patient
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from database import db
import csv
import io


def _ist_now():
    """Return current datetime in IST (UTC+5:30)."""
    return datetime.utcnow() + timedelta(hours=5, minutes=30)


@shared_task
def monthly_report():
    """Monthly Beat job — sends HTML activity report to every active doctor on the 1st of each month."""
    from app import mail
    now = _ist_now()

    # Report covers the PREVIOUS full calendar month
    # e.g. if Beat runs on Feb 1, we report Jan 1 00:00 → Jan 31 23:59:59
    first_day = (now.replace(day=1) - relativedelta(months=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    last_day = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(seconds=1)

    # Active doctors
    doctors = Doctor.query.filter_by(status='active').all()
    sent = 0

    for doc in doctors:
        if not doc.user:
            continue

        appts = Appointment.query.filter(
            Appointment.doctor_id == doc.id,
            Appointment.appointment_datetime >= first_day,
            Appointment.appointment_datetime <= last_day,
            Appointment.status == 'completed'
        ).all()

        treatments = Treatment.query.join(Appointment).filter(
            Appointment.doctor_id == doc.id,
            Treatment.created_at >= first_day,
            Treatment.created_at <= last_day
        ).all()

        # Diagnosis Summary
        diagnosis_counts = {}
        for t in treatments:
            diag = (t.diagnosis or 'Unspecified').strip()
            diagnosis_counts[diag] = diagnosis_counts.get(diag, 0) + 1

        if diagnosis_counts:
            diag_rows = ''.join(
                f"<tr><td>{diag}</td><td><strong>{count}</strong></td></tr>"
                for diag, count in sorted(
                    diagnosis_counts.items(), key=lambda x: x[1], reverse=True
                )[:10]
            )
        else:
            diag_rows = "<tr><td colspan='2' style='color:#999;'>No treatment records this month</td></tr>"

        # Appointment Table Rows
        appt_rows = ''.join(
            f"<tr><td>{a.appointment_datetime.strftime('%d %b %Y %I:%M %p') if a.appointment_datetime else 'N/A'}</td>"
            f"<td>{a.patient.name if a.patient else 'N/A'}</td>"
            f"<td>{a.visit_type or 'Consultation'}</td>"
            f"<td>{a.status}</td></tr>"
            for a in appts[:10]
        ) if appts else "<tr><td colspan='4' style='color:#999;'>No completed appointments</td></tr>"

        content = f"""
            <p><strong>Dr. {doc.name}</strong> – {doc.specialization}</p>
            <p>Report Period: <strong>{first_day.strftime('%d %b %Y')} – {last_day.strftime('%d %b %Y')}</strong></p>

            <div style="background:#f8f9fa; padding:15px; border-radius:5px; margin:20px 0;">
                <p style="margin:5px 0;"><strong>Total Completed Appointments:</strong> {len(appts)}</p>
                <p style="margin:5px 0;"><strong>Total Treatments Recorded:</strong> {len(treatments)}</p>
                <p style="margin:5px 0;"><strong>Unique Diagnoses:</strong> {len(diagnosis_counts)}</p>
            </div>

            <h3>Diagnosis Summary</h3>
            <table>
                <tr><th>Diagnosis</th><th>Frequency</th></tr>
                {diag_rows}
            </table>

            <h3>Recent Completed Appointments</h3>
            <table>
                <tr>
                    <th>Date &amp; Time</th>
                    <th>Patient</th>
                    <th>Visit Type</th>
                    <th>Status</th>
                </tr>
                {appt_rows}
            </table>
        """

        html = get_email_template(
            f"Monthly Activity Report – {first_day.strftime('%B %Y')}", content
        )
        msg = Message(
            subject=f"Monthly Activity Report - {first_day.strftime('%B %Y')}",
            recipients=[doc.user.email]
        )
        msg.html = html
        mail.send(msg)
        sent += 1

    return f"Sent {sent} monthly reports for {first_day.strftime('%B %Y')}"


@shared_task
def patient_history_export(patient_id):
    """User-triggered job — generates a CSV of the patient's treatment history and emails it."""
    from app import mail
    patient = Patient.query.get(patient_id)
    if not patient or not patient.user:
        return f"Patient {patient_id} not found or has no user account"

    treatments = Treatment.query.join(Appointment).filter(
        Appointment.patient_id == patient_id
    ).order_by(Treatment.created_at.desc()).all()

    # Build CSV in memory — no temp files needed
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['#', 'Appointment Date', 'Doctor', 'Department', 'Diagnosis', 'Prescription', 'Notes'])
    for idx, t in enumerate(treatments, 1):
        doctor_name = t.appointment.doctor.name if t.appointment and t.appointment.doctor else 'N/A'
        department = (
            t.appointment.doctor.specialization
            if t.appointment and t.appointment.doctor else 'N/A'
        )
        appt_date = (
            t.appointment.appointment_datetime.strftime("%d %b %Y")
            if t.appointment and t.appointment.appointment_datetime else 'N/A'
        )
        diagnosis = t.diagnosis or 'N/A'
        prescription = t.prescription or 'N/A'
        notes = t.notes or 'N/A'
        writer.writerow([idx, appt_date, doctor_name, department, diagnosis, prescription, notes])

    attachment_name = f"treatment_history_{patient_id}_{_ist_now().strftime('%Y%m%d')}.csv"

    # Send email with in-memory CSV attachment
    content = f"""
        <p>Dear {patient.name},</p>
        <p>As requested, your treatment history has been compiled and is attached to this email as a CSV file.</p>
        <ul>
            <li><strong>Total Records:</strong> {len(treatments)}</li>
            <li><strong>File:</strong> {attachment_name}</li>
        </ul>
        <p>You can open the attachment in any spreadsheet application (e.g., Excel, Google Sheets) for easy viewing.</p>
    """
    html = get_email_template("Your Treatment History Export", content)

    msg = Message(subject='Treatment History Export - Aarogya Care', recipients=[patient.user.email])
    msg.html = html
    msg.attach(attachment_name, 'text/csv', buf.getvalue())
    mail.send(msg)

    return f"Exported {len(treatments)} records and emailed to {patient.user.email}"
