from database import db
from flask_security import UserMixin, RoleMixin


class User(db.Model, UserMixin):
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, default=True)

    # role shorthand: 'admin' | 'doctor' | 'patient'
    user_type = db.Column(db.String(50), default='patient')

    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(db.DateTime, default=db.func.now(), onupdate=db.func.now())

    # Flask-Security required columns
    fs_uniquifier = db.Column(db.String(255), unique=True, nullable=False)
    fs_token_uniquifier = db.Column(db.String(255), unique=True, nullable=False)

    # Relationships
    roles = db.relationship(
        'Role', secondary='user_role',
        backref=db.backref('users', lazy='dynamic')
    )
    # cascade='all, delete-orphan' ensures Doctor/Patient are deleted when their User is deleted
    doctor = db.relationship('Doctor', backref='user', uselist=False, cascade='all, delete-orphan')
    patient = db.relationship('Patient', backref='user', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<User {self.username}>'


class Role(db.Model, RoleMixin):
    #Roles: admin, doctor, patient.
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f'<Role {self.name}>'

class UserRole(db.Model):
    #User <-> Role (M:N)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey('role.id'), nullable=False)

    def __repr__(self):
        return f'<UserRole user_id={self.user_id}, role_id={self.role_id}>'


class Doctor(db.Model):
    #Doctor 1:1 User 
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    qualification = db.Column(db.String(100))
    experience = db.Column(db.Integer)          # years
    consultation_fee = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=False)
    contact = db.Column(db.String(10))
    email = db.Column(db.String(100))
    registration_no = db.Column(db.String(50))
    status = db.Column(db.String(20), default='active')

    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(db.DateTime, default=db.func.now(), onupdate=db.func.now())

    # 1:N  Doctor -> Appointments (cascade='all' without delete-orphan: Patient is the sole
    #   delete-orphan owner of Appointment; Doctor just participates in the delete chain)
    appointments = db.relationship('Appointment', backref='doctor', lazy=True, cascade='all')
    # 1:N  Doctor -> AvailabilitySlots (cascade deletes slots)
    availability_slots = db.relationship('DoctorAvailability', backref='doctor', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Doctor {self.name} – {self.specialization}>'


class Patient(db.Model):
    # Patient 1:1 User
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(20))
    contact = db.Column(db.String(10))
    email = db.Column(db.String(100))
    address = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')

    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(db.DateTime, default=db.func.now(), onupdate=db.func.now())

    # 1:N  Patient -> Appointments (cascade deletes appointments + their treatments)
    appointments = db.relationship('Appointment', backref='patient', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Patient {self.name}>'


class Appointment(db.Model):
    """
    Relationship :
      • Doctor  1:N  Appointment  (doctor_id FK)
      • Patient 1:N  Appointment  (patient_id FK)
      • Doctor <-> Patient  M:N  via  Appointment
      • Appointment 1:1  Treatment
    """
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)

    department = db.Column(db.String(100))
    visit_type = db.Column(db.String(50))  
    appointment_datetime = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), default='scheduled')
    # scheduled | confirmed | completed | cancelled

    created_at = db.Column(db.DateTime, default=db.func.now())
    updated_at = db.Column(db.DateTime, default=db.func.now(), onupdate=db.func.now())

    # 1:1  Appointment -> Treatment (cascade deletes treatment when appointment is deleted)
    treatment = db.relationship('Treatment', backref='appointment', uselist=False, lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Appointment id={self.id} patient={self.patient_id} doctor={self.doctor_id}>'


class DoctorAvailability(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    shift = db.Column(db.String(20), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('doctor_id', 'date', 'shift', name='uq_doctor_date_shift'),
    )

    def __repr__(self):
        return f'<DoctorAvailability doctor={self.doctor_id} date={self.date} shift={self.shift}>'


class Treatment(db.Model):
    """
    Relationship:
      • Appointment 1:1  Treatment  (appointment_id FK)
      • Doctor  1:N  Treatment      (doctor_id FK)
      • Patient 1:N  Treatment      (patient_id FK)
    """
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patient.id'))
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctor.id'))

    diagnosis = db.Column(db.Text)
    prescription = db.Column(db.Text)
    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=db.func.now())

    def __repr__(self):
        return f'<Treatment id={self.id} appointment={self.appointment_id}>'
