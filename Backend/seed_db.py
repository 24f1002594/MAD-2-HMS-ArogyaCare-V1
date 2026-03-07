import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app
from database import db
from models import Doctor, Patient, DoctorAvailability
from user_datastore import user_datastore
from flask_security import hash_password
from datetime import date, timedelta

# ──────────────────────────────────────────────────────────────────
# Sample data
# ──────────────────────────────────────────────────────────────────

SAMPLE_DOCTORS = [
    {
        'username': 'leela_patel',
        'email': 'leela.patel@aarogyacare.in',
        'password': 'leela123',
        'name': 'Leela Patel',
        'age': 42,
        'gender': 'Female',
        'specialization': 'Cardiology',
        'department': 'Cardiology',
        'experience': 14,
        'qualification': 'MD, DM (Cardiology)',
        'contact': '9876543210',
        'email_doc': 'leela.patel@aarogyacare.in',
        'description': 'Experienced cardiologist specialising in heart disease prevention and treatment.',
        'consultation_fee': 1200.0,
        'registration_no': 'ARC-NYE-001',
    },
    {
        'username': 'krishna_kumar',
        'email': 'krishna.kumar@aarogyacare.in',
        'password': 'krishna123',
        'name': 'Krishna Kumar',
        'age': 38,
        'gender': 'Male',
        'specialization': 'Neurology',
        'department': 'Neurology',
        'experience': 12,
        'qualification': 'MBBS, MD (Neurology)',
        'contact': '9876543212',
        'email_doc': 'krishna.kumar@aarogyacare.in',
        'description': 'Neurologist with expertise in stroke management and neurological disorders.',
        'consultation_fee': 1400.0,
        'registration_no': 'ARC-NEU-002',
    },
    {
        'username': 'priya_sharma',
        'email': 'priya.sharma@aarogyacare.in',
        'password': 'priya123',
        'name': 'Priya Sharma',
        'age': 35,
        'gender': 'Female',
        'specialization': 'Orthopedics',
        'department': 'Orthopedics',
        'experience': 9,
        'qualification': 'MBBS, MS (Orthopedics)',
        'contact': '9876543214',
        'email_doc': 'priya.sharma@aarogyacare.in',
        'description': 'Orthopedic surgeon specializing in joint replacement and sports injuries.',
        'consultation_fee': 1000.0,
        'registration_no': 'ARC-ORT-003',
    },
]

SAMPLE_PATIENTS = [
    {
        'username': 'arjun_patel',
        'email': 'arjun.patel@gmail.com',
        'password': 'arjun123',
        'name': 'Arjun Patel',
        'age': 37,
        'gender': 'Male',
        'contact': '9649838597',
        'email_pat': 'arjun.patel@gmail.com',
        'address': 'Flat 201, Andheri East, Mumbai',
    },
    {
        'username': 'vikram_singh',
        'email': 'vikram.singh@gmail.com',
        'password': 'vikram123',
        'name': 'Vikram Singh',
        'age': 29,
        'gender': 'Male',
        'contact': '9348636812',
        'email_pat': 'vikram.singh@gmail.com',
        'address': '12, MG Road, Bengaluru',
    },
    {
        'username': 'nikita_singh',
        'email': 'nikita.singh@gmail.com',
        'password': 'nikita123',
        'name': 'Nikita Singh',
        'age': 45,
        'gender': 'Female',
        'contact': '9467853461',
        'email_pat': 'nikita.singh@gmail.com',
        'address': '21, HAL Colony, Bengaluru',
    },
]

# Valid time slots accepted by the application
TIME_SLOTS = ['09:00', '10:00', '11:00', '12:00', '17:00', '18:00', '19:00', '20:00']


# ──────────────────────────────────────────────────────────────────
# Seeder functions
# ──────────────────────────────────────────────────────────────────

def create_roles():
    """Ensure the three base roles exist."""
    roles_data = [
        ('admin',   'Hospital system administrator with full access.'),
        ('doctor',  'Medical professional managing appointments and patient treatments.'),
        ('patient', 'Registered patient who can book appointments and view treatment history.'),
    ]
    for name, desc in roles_data:
        if not user_datastore.find_role(name):
            user_datastore.create_role(name=name, description=desc)
    db.session.commit()
    print("✓ Roles ensured")


def create_admin():
    """Create the admin user if not already present."""
    if not user_datastore.find_user(username='Admin'):
        admin_role = user_datastore.find_role('admin')
        user_datastore.create_user(
            username='Admin',
            email='admin@aarogyacare.in',
            password=hash_password('admin123'),
            user_type='admin',
            active=True,
            roles=[admin_role]
        )
        db.session.commit()
        print("✓ Admin user created")
    else:
        print("  Admin already exists, skipping")


def create_doctors():
    """Create doctor users and Doctor profiles."""
    doctor_role = user_datastore.find_role('doctor')

    for d in SAMPLE_DOCTORS:
        if user_datastore.find_user(username=d['username']):
            print(f"  Doctor '{d['username']}' already exists, skipping")
            continue

        user = user_datastore.create_user(
            username=d['username'],
            email=d['email'],
            password=hash_password(d['password']),
            user_type='doctor',
            active=True,
            roles=[doctor_role]
        )
        db.session.flush()      # populate user.id

        doctor = Doctor(
            user_id=user.id,
            name=d['name'],
            age=d['age'],
            gender=d['gender'],
            specialization=d['specialization'],
            qualification=d['qualification'],
            experience=d['experience'],
            contact=d['contact'],
            email=d['email_doc'],
            description=d['description'],
            consultation_fee=d['consultation_fee'],
            registration_no=d['registration_no'],
            status='active'
        )
        db.session.add(doctor)

    db.session.commit()
    print("✓ Sample doctors created")


def create_availability():
    """Clear and re-seed 7-day availability for every active doctor."""
    DoctorAvailability.query.delete()
    db.session.commit()
    print("✓ Availability cleared")


def create_patients():
    """Create patient users and Patient profiles."""
    patient_role = user_datastore.find_role('patient')

    for p in SAMPLE_PATIENTS:
        if user_datastore.find_user(username=p['username']):
            print(f"  Patient '{p['username']}' already exists, skipping")
            continue

        user = user_datastore.create_user(
            username=p['username'],
            email=p['email'],
            password=hash_password(p['password']),
            user_type='patient',
            active=True,
            roles=[patient_role]
        )
        db.session.flush()      # populate user.id

        patient = Patient(
            user_id=user.id,
            name=p['name'],
            age=p['age'],
            gender=p['gender'],
            contact=p['contact'],
            email=p['email_pat'],
            address=p['address'],
            status='active'
        )
        db.session.add(patient)

    db.session.commit()
    print("✓ Sample patients created")


# ──────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("Initializing database...\n")

    with app.app_context():
        db.create_all()
        print("✓ Tables created\n")

        create_roles()
        create_admin()
        create_doctors()
        create_availability()
        create_patients()

        print("\nDatabase seeding complete!")
