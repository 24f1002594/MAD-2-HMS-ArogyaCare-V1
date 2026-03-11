# Aarogya Care — Hospital Management System

A full-stack Hospital Management System (HMS) built with **Flask**, **Vue 3**, **SQLite**, **Redis**, and **Celery**. It provides role-based dashboards for Admins, Doctors, and Patients to manage appointments, treatments, and medical records, with automated email notifications, daily reminders, monthly reports, and async CSV exports powered by Celery background jobs.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Flask, Flask-RESTful, Flask-Security, Flask-SQLAlchemy |
| Frontend | Vue 3, Vite, Pinia, Vue Router, Bootstrap 5, Axios |
| Database | SQLite (via SQLAlchemy ORM) |
| Cache | Redis (Flask-Caching, DB 2) |
| Task Queue | Celery + Redis broker (DB 0) / backend (DB 1) |
| Email (dev) | MailHog (SMTP on port 1025) |

---

## Features

### Role-Based Access
- **Admin** — Full system control: add/edit/blacklist/restore doctors and patients, view all appointments and treatment records, dashboard statistics.
- **Doctor** — Manage availability slots (morning/evening shifts), view and update appointment status, add diagnoses and prescriptions, view patient history.
- **Patient** — Search doctors by name or specialisation, book/reschedule/cancel appointments, view treatment history, export history as CSV.

### Background Jobs (Celery Beat)
| Job | Schedule |
|---|---|
| Daily appointment reminders → patients | Every day at 7:30 AM IST |
| Monthly activity report → doctors | 1st of each month at 8:00 AM IST |

### Email Notifications (Celery Tasks)
- Booking confirmation (to patient and doctor)
- Appointment cancellation
- Appointment rescheduling
- Diagnosis/treatment update
- Doctor account creation (login credentials)

### Other
- Token-based authentication (`Authentication-Token` header)
- Redis response caching with cache-busting on state changes
- Scheduling-conflict prevention for doctor availability slots
- Async CSV export with task-status polling

---

## Project Structure

```
MAD-2-HMS-ArogyaCare-V1/
├── requirements.txt
├── Backend/
│   ├── app.py                  # App factory + API route registration
│   ├── config.py               # Flask / Celery / Redis / Mail configuration
│   ├── models.py               # SQLAlchemy models
│   ├── database.py             # SQLAlchemy instance
│   ├── user_datastore.py       # Flask-Security user datastore
│   ├── cache.py                # Flask-Caching instance
│   ├── celery_config.py        # Celery broker, result backend & beat schedule
│   ├── celery_utils.py         # Celery factory with Flask app context
│   ├── seed_db.py              # Database seeder (sample doctors & patients)
│   ├── resources/
│   │   ├── auth.py             # Login, logout, register, token verification
│   │   ├── admin_resource.py   # Admin-only API resources
│   │   ├── doctor_resources.py # Doctor-only API resources
│   │   ├── patient_resources.py# Patient-only API resources
│   │   └── common_resource.py  # Shared profile resource
│   └── celery_tasks/
│       ├── email.py            # Transactional email tasks
│       ├── reminders.py        # Daily reminder task
│       ├── reports.py          # Monthly report + CSV export tasks
│       └── email_template.py   # Reusable HTML email template
└── Frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.js
        ├── App.vue
        ├── router/index.js         # Routes + auth navigation guard
        ├── stores/user.js          # Pinia store (auth state + API calls)
        ├── pages/
        │   ├── Home.vue
        │   ├── Login.vue
        │   ├── Register.vue
        │   ├── AdminDashboard.vue
        │   ├── DoctorDashboard.vue
        │   └── PatientDashboard.vue
        └── components/
            ├── DashboardNavbar.vue
            └── DashboardFooter.vue
```

---

## Prerequisites

- Python 3.10+
- Node.js 20+ (or 22+)
- Redis server
- [MailHog](https://github.com/mailhog/MailHog) (for local email testing)

---

## Setup & Installation

### 1. Start Redis and MailHog

```bash
redis-server
mailhog
```

### 2. Backend

```bash
cd MAD-2-HMS-ArogyaCare-V1/Backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install -r ../requirements.txt

# Seed the database with sample data
python seed_db.py

# Start the Flask development server
python app.py
```

The API will be available at `http://127.0.0.1:5000`.

### 3. Frontend

Open a new terminal:

```bash
cd MAD-2-HMS-ArogyaCare-V1/Frontend
npm install
npm run dev
```

The Vue app will be available at `http://localhost:5173`.

### 4. Celery Worker (background tasks)

Open another terminal with the virtual environment activated:

```bash
cd MAD-2-HMS-ArogyaCare-V1/Backend
source venv/bin/activate
celery -A app.celery worker --loglevel=info
```

### 5. Celery Beat (scheduled jobs)

Open one more terminal with the virtual environment activated:

```bash
cd MAD-2-HMS-ArogyaCare-V1/Backend
source venv/bin/activate
celery -A app.celery beat --loglevel=info
```

---

## Default Credentials

| Role | Username | Email | Password |
|---|---|---|---|
| Admin | `Admin` | admin@aarogyacare.in | `admin123` |
| Doctor | `leela_patel` | leela.patel@aarogyacare.in | `leela123` |
| Doctor | `krishna_kumar` | krishna.kumar@aarogyacare.in | `krishna123` |
| Doctor | `priya_sharma` | priya.sharma@aarogyacare.in | `priya123` |
| Patient | `arjun_patel` | arjun.patel@gmail.com | `arjun123` |
| Patient | `vikram_singh` | vikram.singh@gmail.com | `vikram123` |
| Patient | `nikita_singh` | nikita.singh@gmail.com | `nikita123` |

---

## API Overview

All API routes are prefixed with `/hms`.

### Auth
| Method | Endpoint | Description |
|---|---|---|
| POST | `/hms/login` | Login and receive auth token |
| POST | `/hms/logout` | Invalidate current token |
| POST | `/hms/register` | Register a new patient account |
| POST | `/hms/CheckUsernameAvailability` | Check if username is taken |
| POST | `/hms/CheckEmailAvailability` | Check if email is taken |
| GET | `/hms/me` | Verify token validity |

### Admin
| Method | Endpoint | Description |
|---|---|---|
| GET | `/hms/admin_dashboard_stats` | Dashboard summary statistics |
| GET/POST | `/hms/add_doctor` | List all doctors / Add a new doctor |
| GET/PUT/DELETE | `/hms/doctor/<id>` | Get, update, or delete a doctor |
| PUT | `/hms/blacklist_doctor/<id>` | Blacklist a doctor |
| PUT | `/hms/restore_doctor/<id>` | Restore a blacklisted doctor |
| GET/PUT/DELETE | `/hms/patient/<id>` | Get, update, or delete a patient |
| PUT | `/hms/blacklist_patient/<id>` | Blacklist a patient |
| PUT | `/hms/restore_patient/<id>` | Restore a blacklisted patient |
| GET | `/hms/admin/search_doctors` | Search doctors |
| GET | `/hms/admin/search_patients` | Search patients |
| GET/DELETE | `/hms/admin/appointments` | List / cancel appointments |
| GET | `/hms/admin/patient/<id>/treatment_records` | Patient treatment records |

### Doctor
| Method | Endpoint | Description |
|---|---|---|
| GET | `/hms/doctor_dashboard_stats` | Doctor dashboard statistics |
| GET/PUT | `/hms/doctor/appointments` | List appointments / update status |
| GET/POST/DELETE | `/hms/doctor/availability` | Manage availability (date + shift) |
| GET | `/hms/doctor/slots` | Get time slots for a date/shift |
| POST/PUT | `/hms/doctor/treatment` | Add or update a treatment record |
| GET | `/hms/doctor/patients` | List doctor's patients |
| GET | `/hms/doctor/patient_history/<id>` | Full history for a patient |

### Patient
| Method | Endpoint | Description |
|---|---|---|
| GET | `/hms/patient_dashboard_stats` | Patient dashboard statistics |
| GET/PUT | `/hms/patient/profile` | View or update patient profile |
| GET | `/hms/patient/search_doctors` | Search active doctors |
| GET/POST | `/hms/patient/appointments` | List or book an appointment |
| PUT/DELETE | `/hms/patient/appointment/<id>` | Reschedule or cancel |
| GET | `/hms/patient/treatment_history` | Full treatment history |
| GET | `/hms/patient/doctor_availability/<id>` | Doctor's available dates |
| POST | `/hms/patient/export_history` | Trigger async CSV export |
| GET | `/hms/patient/export_status/<task_id>` | Poll export task status |

### Common
| Method | Endpoint | Description |
|---|---|---|
| GET/PUT | `/hms/profile` | View or update own profile (all roles) |

---

## Data Models

```
User  1:1  Doctor  (cascade delete)
User  1:1  Patient (cascade delete)
User  M:N  Role    (via UserRole)

Doctor   1:N  Appointment
Patient  1:N  Appointment
Doctor   1:N  DoctorAvailability

Appointment  1:1  Treatment
```

---

## Configuration

Key settings are in `Backend/config.py`. Defaults work for local development out of the box.

| Setting | Default |
|---|---|
| Database | `sqlite:///security.db` |
| Redis Cache | `redis://localhost:6379/2` |
| Celery Broker | `redis://localhost:6379/0` |
| Celery Backend | `redis://localhost:6379/1` |
| Mail server | `localhost:1025` (MailHog) |
| Cache TTL | 300 seconds (5 minutes) |
| Timezone | `Asia/Kolkata` (IST) |
