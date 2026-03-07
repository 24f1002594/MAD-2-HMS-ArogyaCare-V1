from flask import Flask
from flask_cors import CORS
from flask_restful import Api
from flask_security import Security, hash_password
from flask_mail import Mail

from config import config
from database import db
from user_datastore import user_datastore
from celery_utils import celery_init_app
from cache import cache

mail = Mail()


def create_app():
    app = Flask(__name__)
    app.config.from_object(config)

    db.init_app(app)
    mail.init_app(app)
    cache.init_app(app)
    Security(app, user_datastore)

    api = Api(app)
    celery_init_app(app)
    return app, api


def init_db(app):

    with app.app_context():
        db.create_all()

        admin_role = user_datastore.find_or_create_role(
            name="admin",
            description="Hospital system administrator with full access.",
        )
        doctor_role = user_datastore.find_or_create_role(
            name="doctor",
            description="Medical professional who manages appointments and patient treatments.",
        )
        patient_role = user_datastore.find_or_create_role(
            name="patient",
            description="Registered patient who can book appointments and view treatment history.",
        )

        admin_user = user_datastore.find_user(username="Admin")
        if not admin_user:
            user_datastore.create_user(
                username="Admin",
                email="admin@aarogyacare.in",
                password=hash_password("admin123"),
                user_type="admin",
                roles=[admin_role],
            )

        db.session.commit()
        print("Database and default users created.")

app, api = create_app()
celery = app.extensions["celery"]

# Allow requests from the Vue dev-server (both localhost and 127.0.0.1 variants)
CORS(
    app,
    origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    supports_credentials=True,
    allow_headers=["Content-Type", "Authentication-Token", "Authorization"],
    methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
)


# ── Auth routes ──────────────────────────────────────
from resources.auth import (
    LoginUser,
    LogoutUser,
    RegisterUser,
    CheckUsernameAvailability,
    CheckEmailAvailability,
    VerifyTokenResource,
)

api.add_resource(LoginUser,                 "/hms/login")
api.add_resource(LogoutUser,                "/hms/logout")
api.add_resource(RegisterUser,              "/hms/register")
api.add_resource(CheckUsernameAvailability, "/hms/CheckUsernameAvailability")
api.add_resource(CheckEmailAvailability,    "/hms/CheckEmailAvailability")
api.add_resource(VerifyTokenResource,       "/hms/me")
# ──────────────────────────────────────────────────────────────────


# ── Admin routes ─────────────────────────────────────
from resources.admin_resource import (
    DoctorListResource,
    DoctorResource,
    PatientResource,
    DashboardStatsResource,
    AdminDoctorSearchResource,
    AdminPatientSearchResource,
    AdminAppointmentListResource,
    AdminPatientTreatmentRecordsResource,
)

api.add_resource(DashboardStatsResource,                "/hms/admin_dashboard_stats")
api.add_resource(DoctorListResource,                    "/hms/add_doctor",                     endpoint="doctor_list")
api.add_resource(DoctorResource,                        "/hms/doctor/<int:doctor_id>",          endpoint="get_doctor")
api.add_resource(DoctorResource,                        "/hms/update_doctor/<int:doctor_id>",   endpoint="update_doctor")
api.add_resource(DoctorResource,                        "/hms/blacklist_doctor/<int:doctor_id>",endpoint="blacklist_doctor")
api.add_resource(DoctorResource,                        "/hms/delete_doctor/<int:doctor_id>",   endpoint="delete_doctor")
api.add_resource(PatientResource,                       "/hms/patient/<int:patient_id>",        endpoint="get_patient")
api.add_resource(PatientResource,                       "/hms/update_patient/<int:patient_id>", endpoint="update_patient")
api.add_resource(PatientResource,                       "/hms/blacklist_patient/<int:patient_id>", endpoint="blacklist_patient")
api.add_resource(PatientResource,                       "/hms/delete_patient/<int:patient_id>", endpoint="delete_patient")
api.add_resource(AdminDoctorSearchResource,             "/hms/admin/search_doctors")
api.add_resource(AdminPatientSearchResource,            "/hms/admin/search_patients")
api.add_resource(AdminAppointmentListResource,          "/hms/admin/appointments")
api.add_resource(AdminAppointmentListResource,          "/hms/admin/appointment/<int:appointment_id>", endpoint="admin_appointment")
api.add_resource(AdminPatientTreatmentRecordsResource,  "/hms/admin/patient/<int:patient_id>/treatment_records")
api.add_resource(DoctorResource,                        "/hms/restore_doctor/<int:doctor_id>",  endpoint="restore_doctor")
api.add_resource(PatientResource,                       "/hms/restore_patient/<int:patient_id>", endpoint="restore_patient")
# ──────────────────────────────────────────────────────────────────


# ── Doctor routes ────────────────────────────────────
from resources.doctor_resources import (
    DoctorDashboardStatsResource,
    DoctorAppointmentListResource,
    DoctorAvailabilityResource,
    DoctorAvailabilitySlotsResource,
    TreatmentResource,
    DoctorPatientListResource,
    PatientHistoryResource,
)

api.add_resource(DoctorDashboardStatsResource,      "/hms/doctor_dashboard_stats")
api.add_resource(DoctorAppointmentListResource,     "/hms/doctor/appointments")
api.add_resource(DoctorAvailabilityResource,        "/hms/doctor/availability")
api.add_resource(DoctorAvailabilitySlotsResource,   "/hms/doctor/slots")
api.add_resource(TreatmentResource,                "/hms/doctor/treatment")
api.add_resource(DoctorPatientListResource,         "/hms/doctor/patients")
api.add_resource(PatientHistoryResource,            "/hms/doctor/patient_history/<int:patient_id>")
# ──────────────────────────────────────────────────────────────────


# ── Patient routes ───────────────────────────────────
from resources.patient_resources import (
    DoctorSearchResource,
    PatientAppointmentListResource,
    PatientAppointmentResource,
    PatientTreatmentHistoryResource,
    PatientDashboardStatsResource,
    PatientProfileResource,
    DoctorAvailabilityViewResource,
    PatientExportHistoryResource,
    PatientExportTaskStatusResource,
)

api.add_resource(PatientDashboardStatsResource,     "/hms/patient_dashboard_stats")
api.add_resource(PatientProfileResource,            "/hms/patient/profile")
api.add_resource(DoctorSearchResource,              "/hms/patient/search_doctors")
api.add_resource(PatientAppointmentListResource,    "/hms/patient/appointments")
api.add_resource(PatientAppointmentResource,        "/hms/patient/appointment/<int:id>")
api.add_resource(PatientTreatmentHistoryResource,   "/hms/patient/treatment_history")
api.add_resource(DoctorAvailabilityViewResource,    "/hms/patient/doctor_availability/<int:doctor_id>")
api.add_resource(PatientExportHistoryResource,      "/hms/patient/export_history")
api.add_resource(PatientExportTaskStatusResource,   "/hms/patient/export_status/<string:task_id>")
# ──────────────────────────────────────────────────────────────────


# ── Common routes ────────────────────────────────────
from resources.common_resource import UserProfileResource

api.add_resource(UserProfileResource, "/hms/profile")
# ──────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    init_db(app)
    app.run(debug=True)
