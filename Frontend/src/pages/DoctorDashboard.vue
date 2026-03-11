<script setup>
import { ref, onMounted, computed } from 'vue';
import { useRouter } from 'vue-router';
import { useUserStore } from '@/stores/user.js';
import DashboardNavbar from '@/components/DashboardNavbar.vue';
import DashboardFooter from '@/components/DashboardFooter.vue';

const router = useRouter();
const userStore = useUserStore();

// State
const dashboardData = ref(null);
const loading = ref(true);
const activeSection = ref('appointments');
const appointmentFilter = ref('all');
const appointments = ref([]);
const isLoadingAppointments = ref(false);
const doctorPatients = ref([]);

const selectedPatient = ref(null);
const patientHistory = ref(null);
const showHistoryModal = ref(false);
const showTreatmentModal = ref(false);
const showAvailabilityModal = ref(false);
const showTreatmentViewModal = ref(false);
const selectedTreatmentView = ref(null);

// Profile state
const showProfileModal = ref(false);
const profileLoading = ref(false);
const profileError = ref('');
const profileSuccess = ref('');
const profileForm = ref({
    contact: '',
    email: '',
    current_password: '',
    new_password: '',
    confirm_password: ''
});
const profileReadOnly = ref({ name: '', specialization: '', qualification: '', experience: '' });

// Holds the full appointment object when Add Diagnosis is opened
const treatmentAppointment = ref(null);

// Treatment form
const treatmentForm = ref({
    appointment_id: null,
    diagnosis: '',
    prescription: '',
    notes: ''
});

// Availability form — weekly grid
const weeklyAvailability = ref({});

const availabilityDates = computed(() => generateNext7Days());

// Computed
const doctorName = computed(() => dashboardData.value?.doctor?.name || 'Doctor');

const formatDateTime = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
};

const formatDate = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleDateString('en-IN', {
        day: '2-digit',
        month: 'short',
        year: 'numeric'
    });
};

const formatTime = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit'
    });
};

const formatTimeSlot = (time24) => {
    const [hour, minute] = time24.split(':');
    const hourNum = parseInt(hour);
    const period = hourNum >= 12 ? 'PM' : 'AM';
    const hour12 = hourNum > 12 ? hourNum - 12 : (hourNum === 0 ? 12 : hourNum);
    return `${hour12}:${minute} ${period}`;
};

// Generate next 7 days for availability
const generateNext7Days = () => {
    const days = [];
    for (let i = 0; i < 7; i++) {
        const date = new Date();
        date.setDate(date.getDate() + i);
        // Use local date parts to avoid UTC offset shifting the date (e.g. IST = UTC+5:30)
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        days.push({
            date: `${year}-${month}-${day}`,
            display: date.toLocaleDateString('en-IN', {
                weekday: 'short',
                day: '2-digit',
                month: 'short'
            })
        });
    }
    return days;
};

// Status badge color helper
const statusBadgeClass = (status) => {
    switch (status) {
        case 'scheduled': return 'border border-primary text-primary';
        case 'confirmed': return 'border border-info text-info';
        case 'completed': return 'border border-success text-success';
        case 'cancelled': return 'border border-danger text-danger';
        default: return 'border border-secondary text-secondary';
    }
};

// Methods
const loadDashboardData = async () => {
    loading.value = true;
    try {
        const [data, patients] = await Promise.all([
            userStore.fetchDoctorDashboardStats(),
            userStore.fetchDoctorPatients()
        ]);
        dashboardData.value = {
            ...data,
            completed_appointments: data.completed_appointments || [],
            completed_appointments_count: data.completed_appointments_count ?? 0
        };
        doctorPatients.value = patients || [];
    } catch (error) {
        console.error('Failed to load dashboard data:', error);
        alert('Failed to load dashboard data. Please try again.');
    } finally {
        loading.value = false;
    }
};

const loadAppointments = async () => {
    isLoadingAppointments.value = true;
    try {
        const data = await userStore.fetchDoctorAppointments({ filter: appointmentFilter.value });
        appointments.value = Array.isArray(data) ? data : [];
    } catch (error) {
        console.error('Failed to load appointments:', error);
    } finally {
        isLoadingAppointments.value = false;
    }
};

const handleCompleteAppointment = async (appointmentId) => {
    if (!confirm('Mark this appointment as completed?')) return;

    try {
        await userStore.updateAppointmentStatus(appointmentId, 'completed');
        alert('Appointment marked as completed');
        await Promise.all([loadDashboardData(), loadAppointments()]);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const handleCancelAppointment = async (appointmentId) => {
    if (!confirm('Cancel this appointment?')) return;

    try {
        await userStore.updateAppointmentStatus(appointmentId, 'cancelled');
        alert('Appointment cancelled');
        await Promise.all([loadDashboardData(), loadAppointments()]);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const openTreatmentModal = (appointment) => {
    treatmentAppointment.value = appointment;
    treatmentForm.value = {
        appointment_id: appointment.id,
        diagnosis: '',
        prescription: '',
        notes: ''
    };
    showTreatmentModal.value = true;
};

const submitTreatment = async () => {
    if (!treatmentForm.value.diagnosis) {
        alert('Please provide a diagnosis');
        return;
    }

    try {
        await userStore.addTreatment(treatmentForm.value);
        alert('Treatment added successfully');
        showTreatmentModal.value = false;
        await Promise.all([loadDashboardData(), loadAppointments()]);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const viewTreatmentDetails = (apt) => {
    selectedTreatmentView.value = apt;
    showTreatmentViewModal.value = true;
};

const viewPatientHistory = async (patientId) => {
    try {
        const data = await userStore.fetchPatientHistory(patientId);
        patientHistory.value = data;
        showHistoryModal.value = true;
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const openProfileModal = async () => {
    profileError.value = '';
    profileSuccess.value = '';
    profileForm.value = { contact: '', email: '', current_password: '', new_password: '', confirm_password: '' };
    try {
        const data = await userStore.fetchDoctorProfile();
        profileReadOnly.value = {
            name: data.name || '',
            specialization: data.specialization || '',
            qualification: data.qualification || '',
            experience: data.experience || ''
        };
        profileForm.value.contact = data.contact || '';
        profileForm.value.email = data.email || '';
    } catch (e) {
        profileError.value = 'Could not load profile data.';
    }
    showProfileModal.value = true;
};

const submitProfileUpdate = async () => {
    profileError.value = '';
    profileSuccess.value = '';

    if (profileForm.value.new_password) {
        if (profileForm.value.new_password.length < 8) {
            profileError.value = 'New password must be at least 8 characters long.';
            return;
        }
        if (profileForm.value.new_password !== profileForm.value.confirm_password) {
            profileError.value = 'New password and confirm password do not match.';
            return;
        }
        if (!profileForm.value.current_password) {
            profileError.value = 'Please enter your current password to set a new one.';
            return;
        }
    }

    const payload = {};
    if (profileForm.value.contact) payload.contact = profileForm.value.contact;
    if (profileForm.value.email) payload.email = profileForm.value.email;
    if (profileForm.value.new_password) {
        payload.current_password = profileForm.value.current_password;
        payload.new_password = profileForm.value.new_password;
    }

    profileLoading.value = true;
    try {
        const result = await userStore.updateDoctorProfile(payload);
        profileSuccess.value = result.message || 'Profile updated successfully!';
        profileForm.value.current_password = '';
        profileForm.value.new_password = '';
        profileForm.value.confirm_password = '';
        await loadDashboardData();
    } catch (e) {
        profileError.value = e.message || 'Failed to update profile. Please try again.';
    } finally {
        profileLoading.value = false;
    }
};

const openAvailabilityModal = () => {    const existing = dashboardData.value?.availability || [];
    const existingMap = {};
    for (const av of existing) {
        if (!existingMap[av.date]) existingMap[av.date] = { morning: false, evening: false };
        existingMap[av.date][av.shift] = true;
    }

    const schedule = {};
    for (const day of availabilityDates.value) {
        const ex = existingMap[day.date] || {};
        schedule[day.date] = {
            morning: ex.morning || false,
            evening: ex.evening || false,
            morningExisting: ex.morning || false,
            eveningExisting: ex.evening || false,
        };
    }
    weeklyAvailability.value = schedule;
    showAvailabilityModal.value = true;
};

const submitAvailability = async () => {
    const toAdd = [];

    for (const [date, slots] of Object.entries(weeklyAvailability.value)) {
        if (slots.morning && !slots.morningExisting) toAdd.push({ date, shift: 'morning' });
        if (slots.evening && !slots.eveningExisting) toAdd.push({ date, shift: 'evening' });
    }

    if (toAdd.length === 0) {
        showAvailabilityModal.value = false;
        return;
    }

    try {
        for (const slot of toAdd) {
            await userStore.addDoctorAvailability(slot.date, slot.shift);
        }

        alert(`Availability updated successfully! (${toAdd.length} slot${toAdd.length > 1 ? 's' : ''} added)`);
        showAvailabilityModal.value = false;
        await loadDashboardData();
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const handleLogout = () => {
    userStore.logout();
    router.push('/hms/login');
};

// Lifecycle
onMounted(async () => {
    await loadDashboardData();
    await loadAppointments();
});
</script>

<template>
    <div>
        <!-- Navbar -->
        <DashboardNavbar prefix="Dr. " navbarId="doctorNavbar" />

        <div class="container-fluid">

            <!-- Loading Spinner -->
            <div v-if="loading" class="text-center my-5">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2">Loading dashboard data...</p>
            </div>

            <!-- Dashboard Content -->
            <div v-else-if="dashboardData">

                <!-- Welcome Banner -->
                <div class="mb-3 p-4">
                    <h3 class="fw-bold mb-1">
                        Welcome back, Dr. {{ doctorName }}!
                    </h3>
                    <p class="text-dark p-2 mb-0">
                        Manage your appointments, update your availability, and access patient records — all from your
                        personalized doctor dashboard.
                    </p>
                </div>

                <!-- Stats Cards -->
                <div class="row g-4 mb-4">
                    <div class="col-6 col-md-3">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #20c997;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-calendar-event" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Today's Appointments</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.today_appointments_count }}</h2>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #fd7e14;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-calendar-plus" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Upcoming (Week)</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.upcoming_appointments_count }}</h2>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #6610f2;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-people" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Total Patients</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.total_patients }}</h2>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-6 col-md-3">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #0d6efd;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-check-circle" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Completed</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.completed_appointments_count }}</h2>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Quick Actions -->
                <div class="card border-0 shadow rounded-4 mt-4 mb-4">
                    <div class="card-body p-4">
                        <h5 class="mb-4 fw-bold">
                            <i class="bi bi-lightning text-warning"></i> Quick Actions
                        </h5>
                        <div class="d-flex gap-3 flex-wrap">
                            <button @click="openAvailabilityModal" class="btn btn-outline-success rounded-3 p-2 m-2">
                                <i class="bi bi-calendar-plus me-1"></i> Update Availability
                            </button>
                            <button @click="openProfileModal" class="btn btn-outline-primary rounded-3 p-2 m-2">
                                <i class="bi bi-person-circle me-1"></i> Edit Profile
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Section Navigation (matches Admin Dashboard style) -->
                <ul class="nav nav-tabs bg-white rounded-4 mb-4">
                    <li class="nav-item">
                        <a class="nav-link"
                            :class="activeSection === 'appointments' ? 'active fw-semibold' : 'text-muted'" href="#"
                            @click.prevent="activeSection = 'appointments'">
                            <i class="bi bi-calendar2-event me-1"></i> Appointments
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" :class="activeSection === 'patients' ? 'active fw-semibold' : 'text-muted'"
                            href="#" @click.prevent="activeSection = 'patients'">
                            <i class="bi bi-people me-1"></i> My Patients
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" :class="activeSection === 'profile' ? 'active fw-semibold' : 'text-muted'"
                            href="#" @click.prevent="openProfileModal">
                            <i class="bi bi-person-circle me-1"></i> My Profile
                        </a>
                    </li>
                </ul>

                <!-- ─── Appointments Section ─────────────────────────────── -->
                <div v-if="activeSection === 'appointments'" class="card border-0 shadow mb-4">
                    <div class="card-header bg-primary text-white border-0 p-4">
                        <h5 class="m-0 fw-bold">
                            <i class="bi bi-calendar2-event text-white"></i> Appointments
                        </h5>
                    </div>

                    <div class="card-body p-0">

                        <!-- Filters -->
                        <div class="px-4 py-3 border-bottom">
                            <div class="row g-3 align-items-end">
                                <div class="col-md-3">
                                    <label class="form-label fw-bold">Filter Appointments</label>
                                    <select v-model="appointmentFilter" class="form-select">
                                        <option value="all">All</option>
                                        <option value="today">Today</option>
                                        <option value="past">Past</option>
                                        <option value="upcoming">Upcoming (Next 7 Days)</option>
                                        <option value="completed">Completed</option>
                                        <option value="scheduled">Scheduled</option>
                                        <option value="cancelled">Cancelled</option>
                                    </select>
                                </div>
                                <div class="col-md-2">
                                    <button @click="loadAppointments" class="btn btn-primary w-100"
                                        :disabled="isLoadingAppointments">
                                        <i class="bi bi-search me-1"></i>
                                        {{ isLoadingAppointments ? 'Searching...' : 'Search' }}
                                    </button>
                                </div>
                            </div>
                        </div>

                        <!-- Appointments Table -->
                        <div v-if="isLoadingAppointments" class="text-center py-5">
                            <div class="spinner-border text-primary" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>

                        <div v-else-if="appointments.length > 0" class="table-responsive">
                            <table class="table table-hover mb-0 text-center">
                                <thead class="table-primary fw-semibold text-center">
                                    <tr>
                                        <th class="border-0">Date & Time</th>
                                        <th class="border-0">Patient Name</th>
                                        <th class="border-0">Age</th>
                                        <th class="border-0">Contact</th>
                                        <th class="border-0">Visit Type</th>
                                        <th class="border-0">Status</th>
                                        <th class="border-0 text-center">Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="apt in appointments" :key="apt.id"
                                        style="border-top: 1px solid #e7e7e7;">
                                        <td class="border-0 py-3">
                                            <small class="text-muted d-block">{{ formatDate(apt.appointment_datetime) }}</small>
                                            <strong>{{ formatTime(apt.appointment_datetime) }}</strong>
                                        </td>
                                        <td class="border-0 py-3"><strong>{{ apt.patient_name }}</strong></td>
                                        <td class="border-0 py-3">{{ apt.patient_age }}</td>
                                        <td class="border-0 py-3">+91 {{ apt.patient_contact }}</td>
                                        <td class="border-0 py-3"><span class="badge border border-secondary text-secondary small">{{ apt.visit_type }}</span></td>
                                        <td class="border-0 py-3">
                                            <span :class="['badge small', statusBadgeClass(apt.status)]">{{ apt.status }}</span>
                                        </td>
                                        <td class="border-0 py-3 text-center">
                                            <button v-if="!apt.has_treatment && apt.status !== 'completed' && apt.status !== 'cancelled'"
                                                @click="openTreatmentModal(apt)" class="btn btn-success btn-sm me-1"
                                                title="Add diagnosis">
                                                <i class="bi bi-plus-circle"></i> Add Diagnosis
                                            </button>
                                            <button @click="viewPatientHistory(apt.patient_id)"
                                                class="btn btn-warning btn-sm me-1" title="View patient history">
                                                <i class="bi bi-file-earmark-medical"></i> View History
                                            </button>
                                            <button v-if="apt.status !== 'completed' && apt.status !== 'cancelled'"
                                                @click="handleCompleteAppointment(apt.id)"
                                                class="btn btn-primary btn-sm me-1" title="Mark as completed">
                                                <i class="bi bi-check-circle"></i> Complete
                                            </button>
                                            <button v-if="apt.status !== 'cancelled' && apt.status !== 'completed'"
                                                @click="handleCancelAppointment(apt.id)"
                                                class="btn btn-outline-danger btn-sm" title="Cancel appointment">
                                                <i class="bi bi-x-circle"></i> Cancel
                                            </button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        <div v-else class="text-center p-5">
                            <i class="bi bi-calendar-x" style="font-size:3rem;color:#d9d9d9;"></i>
                            <p class="text-muted fw-semibold mt-3">No appointments found for the selected filter.</p>
                        </div>

                    </div>
                </div>

                <!-- ─── My Patients Section ─────────────────────────────── -->
                <div v-if="activeSection === 'patients'" class="card border-0 shadow mb-5">
                    <div class="card-header bg-primary text-white border-0 p-4">
                        <div class="d-flex justify-content-between align-items-center">
                            <h5 class="m-0 fw-bold">
                                <i class="bi bi-people text-white"></i> My Patients
                            </h5>
                            <span class="badge border border-primary text-white small text-dark">{{ doctorPatients.length }} patients</span>
                        </div>
                    </div>
                    <div class="card-body p-0">
                        <div v-if="doctorPatients.length > 0" class="table-responsive">
                            <table class="table table-hover mb-0">
                                <thead class="table-light fw-semibold">
                                    <tr>
                                        <th class="border-0">#</th>
                                        <th class="border-0">Name</th>
                                        <th class="border-0">Age</th>
                                        <th class="border-0">Gender</th>
                                        <th class="border-0">Contact</th>
                                        <th class="border-0">Email</th>
                                        <th class="border-0">Last Visit</th>
                                        <th class="border-0 text-center">Action</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="(patient, index) in doctorPatients" :key="patient.id"
                                        style="border-top: 1px solid #e7e7e7;">
                                        <td class="border-0 py-3 text-muted">{{ index + 1 }}</td>
                                        <td class="border-0 py-3">
                                            <div class="d-flex align-items-center gap-2">
                                                <div class="rounded-circle bg-light d-flex align-items-center justify-content-center"
                                                    style="width: 36px; height: 36px; flex-shrink: 0;">
                                                    <i class="bi bi-person-circle text-primary"
                                                        style="font-size: 1.2rem;"></i>
                                                </div>
                                                <strong>{{ patient.name }}</strong>
                                            </div>
                                        </td>
                                        <td class="border-0 py-3">{{ patient.age }} yrs</td>
                                        <td class="border-0 py-3">{{ patient.gender }}</td>
                                        <td class="border-0 py-3">+91 {{ patient.contact }}</td>
                                        <td class="border-0 py-3">
                                            <small class="text-muted">{{ patient.email }}</small>
                                        </td>
                                        <td class="border-0 py-3">
                                            <small class="text-muted">{{ patient.last_visit ?
                                                formatDate(patient.last_visit) : 'N/A'
                                                }}</small>
                                        </td>
                                        <td class="border-0 py-3 text-center">
                                            <button @click="viewPatientHistory(patient.id)"
                                                class="btn btn-outline-primary btn-sm">
                                                <i class="bi bi-file-earmark-medical me-1"></i> View History
                                            </button>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                        <div v-else class="text-center p-5">
                            <i class="bi bi-person-x" style="font-size:3rem;color:#d9d9d9;"></i>
                            <p class="text-muted fw-semibold mt-3">No patients found. Patients will appear once
                                appointments are booked.
                            </p>
                        </div>
                    </div>
                </div>

            </div>

            <!-- Treatment Modal -->
            <div v-if="showTreatmentModal" class="modal d-block" tabindex="-1"
                style="background-color: rgba(0,0,0,0.5)">
                <div class="modal-dialog modal-lg modal-dialog-centered">
                    <div class="modal-content border-0 rounded-4 shadow-lg">
                        <div class="modal-header bg-primary text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                <i class="bi bi-clipboard2-pulse me-2"></i>Add Diagnosis
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showTreatmentModal = false"></button>
                        </div>
                        <div class="modal-body p-4">

                            <!-- Patient & Appointment Info card -->
                            <div v-if="treatmentAppointment" class="card border-0 shadow-sm rounded-3 mb-4">
                                <div class="card-body py-3 px-4">
                                    <h6 class="fw-bold mb-3 text-primary">
                                        <i class="bi bi-person-lines-fill me-2"></i>Patient details :
                                    </h6>
                                    <table class="table table-borderless mb-0">
                                        <tbody>
                                            <tr>
                                                <td style="width:40%;">Patient Name</td>
                                                <td class="fw-semibold text-small py-1">{{
                                                    treatmentAppointment.patient_name }}
                                                </td>
                                            </tr>
                                            <tr>
                                                <td>Age</td>
                                                <td class="fw-semibold py-1">{{ treatmentAppointment.patient_age }} yrs
                                                </td>
                                            </tr>
                                            <tr>
                                                <td>Contact</td>
                                                <td class="fw-semibold py-1">+91 {{ treatmentAppointment.patient_contact
                                                }}</td>
                                            </tr>
                                            <tr>
                                                <td>Appointment Date & Time</td>
                                                <td class="fw-semibold py-1">{{
                                                    formatDateTime(treatmentAppointment.appointment_datetime) }}</td>
                                            </tr>
                                            <tr>
                                                <td>Visit Type</td>
                                                <td class="py-1">
                                                    <span
                                                        class="badge border border-primary text-primary fw-semibold">{{
                                                            treatmentAppointment.visit_type
                                                        }}</span>
                                                </td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </div>

                            <!-- Diagnosis Form -->
                            <form @submit.prevent="submitTreatment">
                                <div class="mb-3">
                                    <label class="form-label fw-semibold"><i
                                            class="bi bi-clipboard2-pulse text-primary me-2"></i>Diagnosis <span
                                            class="text-danger">*</span></label>
                                    <textarea v-model="treatmentForm.diagnosis" class="form-control" rows="3"
                                        placeholder="Enter diagnosis details..." required></textarea>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label fw-semibold"><i
                                            class="bi bi-capsule text-primary me-2"></i>Prescribed
                                        Medicines</label>
                                    <textarea v-model="treatmentForm.prescription" class="form-control" rows="3"
                                        placeholder="List medicines and dosage..."></textarea>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label fw-semibold"><i
                                            class="bi bi-journal-text text-primary me-2"></i>Treatment Notes</label>
                                    <textarea v-model="treatmentForm.notes" class="form-control" rows="2"
                                        placeholder="Additional treatment notes, instructions..."></textarea>
                                </div>
                            </form>
                        </div>
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button type="button" class="btn btn-outline-danger" @click="showTreatmentModal = false">
                                Cancel
                            </button>
                            <button type="button" class="btn btn-primary px-4" @click="submitTreatment">
                                <i class="bi bi-check-circle me-1"></i>Save Diagnosis
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Patient History Modal -->
            <div v-if="showHistoryModal" class="modal d-block" tabindex="-1"
                style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
                @click.self="showHistoryModal = false">
                <div class="modal-dialog modal-xl modal-dialog-scrollable modal-dialog-centered">
                    <div class="modal-content border-0 rounded-4 shadow-lg">
                        <div class="modal-header bg-primary text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                <i class="bi bi-person-lines-fill me-2"></i>Patient Medical History
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showHistoryModal = false"></button>
                        </div>
                        <div class="modal-body p-4" v-if="patientHistory">

                            <!-- Patient Info Card -->
                            <div class="card border-0 shadow-sm rounded-3 mb-4">
                                <div class="card-body py-3 px-4">
                                    <h6 class="fw-bold text-primary mb-3">
                                        <i class="bi bi-person-circle me-2"></i>Patient Information
                                    </h6>
                                    <div class="row g-2">
                                        <div class="col-md-4">
                                            <div class="row g-1 mb-1">
                                                <div class="col-3 text-muted small fw-semibold">Name : </div>
                                                <div class="col-3 fw-semibold">{{ patientHistory.patient.name }}</div>
                                            </div>
                                            <div class="row g-1 mb-1">
                                                <div class="col-3 text-muted small fw-semibold">Age : </div>
                                                <div class="col-3 fw-semibold">{{ patientHistory.patient.age }} Years
                                                </div>
                                            </div>
                                            <div class="row g-1">
                                                <div class="col-3 text-muted small fw-semibold">Gender : </div>
                                                <div class="col-3 fw-semibold">{{ patientHistory.patient.gender }}</div>
                                            </div>
                                        </div>
                                        <div class="col-md-6">
                                            <div class="row g-1 mb-1">
                                                <div class="col-3 text-muted small fw-semibold">Contact : </div>
                                                <div class="col-5 fw-semibold">+91 {{ patientHistory.patient.contact }}
                                                </div>
                                            </div>
                                            <div class="row g-1 mb-1">
                                                <div class="col-3 text-muted small fw-semibold">Email : </div>
                                                <div class="col-5 fw-semibold">{{ patientHistory.patient.email }}</div>
                                            </div>
                                            <div class="row g-1">
                                                <div class="col-3 text-muted small fw-semibold">Address : </div>
                                                <div class="col-7 fw-semibold">{{ patientHistory.patient.address || '—'
                                                    }}</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Section Title -->
                            <h6 class="fw-bold mb-3">
                                <i class="bi bi-clock-history me-2 text-primary"></i>
                                Appointment History
                                <span class="badge border border-primary text-primary ms-2">{{ patientHistory.history.length }}</span>
                            </h6>

                            <!-- No History -->
                            <div v-if="patientHistory.history.length === 0" class="text-center py-5 text-muted">
                                <i class="bi bi-calendar-x" style="font-size:3rem;color:#d9d9d9;"></i>
                                <p class="mt-3 fw-semibold">No appointment history found for this patient.</p>
                            </div>

                            <!-- Per-appointment cards -->
                            <div v-for="(record, index) in patientHistory.history" :key="record.id" class="mb-4">
                                <!-- Card header: appointment number + date -->
                                <div class="d-flex align-items-center mb-2 px-1">
                                    <span class="badge border border-secondary text-secondary me-2">#{{ index + 1 }}</span>
                                    <span class="fw-semibold me-2">{{ formatDate(record.appointment_date) }}</span>
                                    <span class="text-muted small">Dr. {{ record.doctor_name }}
                                        ({{ record.doctor_specialization }})</span>
                                </div>

                                <div class="row g-3">
                                    <!-- Appointment Info -->
                                    <div class="col-md-5">
                                        <div class="card border-0 shadow-sm rounded-3 h-100">
                                            <div class="card-body py-3 px-4">
                                                <h6 class="fw-bold text-primary mb-3" style="font-size:0.85rem;">
                                                    <i class="bi bi-calendar2-check me-2"></i>Appointment
                                                </h6>
                                                <div class="row g-1 mb-1">
                                                    <div class="col-5 text-muted small fw-semibold">Doctor</div>
                                                    <div class="col-7 fw-semibold small">Dr. {{ record.doctor_name }}
                                                    </div>
                                                </div>
                                                <div class="row g-1 mb-1">
                                                    <div class="col-5 text-muted small fw-semibold">Specialization</div>
                                                    <div class="col-7 fw-semibold small">{{ record.doctor_specialization
                                                        }}</div>
                                                </div>
                                                <div class="row g-1 mb-1">
                                                    <div class="col-5 text-muted small fw-semibold">Visit Type</div>
                                                    <div class="col-7">
                                                        <span class="badge border border-primary text-primary small">{{
                                                            record.visit_type }}</span>
                                                    </div>
                                                </div>
                                                <div class="row g-1">
                                                    <div class="col-5 text-muted small fw-semibold">Status</div>
                                                    <div class="col-7">
                                                        <span :class="['badge', statusBadgeClass(record.status)]">{{
                                                            record.status
                                                            }}</span>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    <!-- Treatment Info -->
                                    <div class="col-md-7">
                                        <div class="card border-0 shadow-sm rounded-3 h-100">
                                            <div class="card-body py-3 px-4">
                                                <h6 class="fw-bold text-success mb-3" style="font-size:0.85rem;">
                                                    <i class="bi bi-clipboard2-pulse me-2"></i>Treatment Information
                                                </h6>
                                                <div v-if="record.treatment">
                                                    <div class="mb-2">
                                                        <label class="text-muted small fw-semibold d-block">
                                                            <i
                                                                class="bi bi-clipboard2-pulse text-success me-1"></i>Diagnosis
                                                        </label>
                                                        <p class="mb-0 fw-semibold small">{{ record.treatment.diagnosis
                                                            || '—' }}
                                                        </p>
                                                    </div>
                                                    <hr class="my-2">
                                                    <div class="mb-2">
                                                        <label class="text-muted small fw-semibold d-block">
                                                            <i class="bi bi-capsule text-success me-1"></i>Prescribed
                                                            Medicines
                                                        </label>
                                                        <p class="mb-0 fw-semibold small">{{
                                                            record.treatment.prescription || '—' }}
                                                        </p>
                                                    </div>
                                                    <hr class="my-2">
                                                    <div>
                                                        <label class="text-muted small fw-semibold d-block">
                                                            <i
                                                                class="bi bi-journal-text text-success me-1"></i>Treatment
                                                            Notes
                                                        </label>
                                                        <p class="mb-0 fw-semibold small">{{ record.treatment.notes ||
                                                            '—' }}</p>
                                                    </div>
                                                </div>
                                                <div v-else
                                                    class="text-muted small d-flex align-items-center h-100 py-3">
                                                    <i class="bi bi-info-circle me-2"></i>No treatment details recorded
                                                    for this
                                                    appointment.
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <!-- Divider between records -->
                                <hr v-if="index < patientHistory.history.length - 1"
                                    class="mt-4 border-dashed opacity-25">
                            </div>

                        </div>
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button type="button" class="btn btn-outline-secondary" @click="showHistoryModal = false">
                                <i class="bi bi-x-circle me-1"></i>Close
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Availability Modal -->
            <div v-if="showAvailabilityModal" class="modal d-block" tabindex="-1" style="background: rgba(0,0,0,0.55)">
                <div class="modal-dialog modal-lg modal-dialog-centered">
                    <div class="modal-content shadow-lg border-0 rounded-4">

                        <!-- Header -->
                        <div class="modal-header bg-success text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                Update Availability — Dr. {{ dashboardData.doctor.name }}
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showAvailabilityModal = false"></button>
                        </div>

                        <!-- Body -->
                        <div class="modal-body p-3">
                            <p class="text-muted mb-3 small">
                                <i class="bi bi-info-circle me-1"></i>
                                Click a shift to enable or disable it for that day. (Note: You cannot disable a shift
                                once it is enabled.)
                            </p>

                            <!-- Shift Card Grid: 2 cards per row -->
                            <div class="row g-2">
                                <div v-for="day in availabilityDates" :key="day.date" class="col-12 col-md-6">
                                    <div class="card border-0 rounded-3 shadow-sm mb-1">
                                        <div class="card-body d-flex align-items-center gap-2 py-2 px-2">

                                            <!-- Date -->
                                            <div class="fw-semibold text-dark" style="min-width: 90px;">
                                                {{ day.display }}
                                            </div>

                                            <!-- Morning toggle -->
                                            <div class="flex-fill text-center">
                                                <input type="checkbox" class="btn-check" :id="`morning-${day.date}`"
                                                    v-model="weeklyAvailability[day.date].morning">
                                                <label :for="`morning-${day.date}`" class="btn btn-sm w-100"
                                                    :class="weeklyAvailability[day.date]?.morning ? 'btn-warning' : 'btn-outline-secondary'">
                                                    <i class="bi bi-sunrise me-1"></i>
                                                    <span>Morning{{ weeklyAvailability[day.date]?.morning ? ' ✓' : ''
                                                    }}</span>
                                                    <small class="d-block text-muted fw-normal">9AM – 1PM</small>
                                                </label>
                                            </div>

                                            <!-- Evening toggle -->
                                            <div class="flex-fill text-center">
                                                <input type="checkbox" class="btn-check" :id="`evening-${day.date}`"
                                                    v-model="weeklyAvailability[day.date].evening">
                                                <label :for="`evening-${day.date}`" class="btn btn-sm w-100"
                                                    :class="weeklyAvailability[day.date]?.evening ? 'btn-primary' : 'btn-outline-secondary'">
                                                    <i class="bi bi-moon-stars me-1"></i>
                                                    <span>Evening{{ weeklyAvailability[day.date]?.evening ? ' ✓' : ''
                                                    }}</span>
                                                    <small class="d-block text-muted fw-normal">6PM – 9PM</small>
                                                </label>
                                            </div>

                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Footer -->
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button class="btn btn-outline-danger" @click="showAvailabilityModal = false">
                                Cancel
                            </button>
                            <button class="btn btn-outline-success px-4" @click="submitAvailability">
                                <i class="bi bi-check-circle me-1"></i> Save Changes
                            </button>
                        </div>

                    </div>
                </div>
            </div>

        </div>

        <!-- Treatment Details View Modal -->
        <div v-if="showTreatmentViewModal" class="modal d-block" tabindex="-1"
            style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
            @click.self="showTreatmentViewModal = false">
            <div class="modal-dialog modal-lg modal-dialog-centered">
                <div class="modal-content border-0 rounded-4 shadow-lg">
                    <div class="modal-header bg-primary text-white rounded-top-4">
                        <h5 class="modal-title fw-bold">
                            <i class="bi bi-file-medical me-2"></i>Treatment Details
                        </h5>
                        <button type="button" class="btn-close btn-close-white"
                            @click="showTreatmentViewModal = false"></button>
                    </div>
                    <div class="modal-body p-4" v-if="selectedTreatmentView">

                        <!-- Appointment Info -->
                        <div class="card border-0 shadow-sm rounded-3 mb-4">
                            <div class="card-body py-3 px-4">
                                <h6 class="fw-bold text-primary mb-3">
                                    <i class="bi bi-calendar2-check me-2"></i>Appointment Information
                                </h6>
                                <div class="row g-1 align-items-center mb-1">
                                    <div class="col-2 text-muted small fw-semibold">Patient</div>
                                    <div class="col-5 fw-semibold">{{ selectedTreatmentView.patient_name }}</div>
                                </div>
                                <div class="row g-1 align-items-center mb-1">
                                    <div class="col-2 text-muted small fw-semibold">Date &amp; Time</div>
                                    <div class="col-5 fw-semibold">{{
                                        formatDateTime(selectedTreatmentView.appointment_datetime)
                                    }}</div>
                                </div>
                                <div class="row g-1 align-items-center mb-1">
                                    <div class="col-2 text-muted small fw-semibold">Visit Type</div>
                                    <div class="col-5 fw-semibold">{{ selectedTreatmentView.visit_type }}</div>
                                </div>
                                <div class="row g-1 align-items-center">
                                    <div class="col-2 text-muted small fw-semibold">Status</div>
                                    <div class="col-5">
                                        <span :class="['badge', statusBadgeClass(selectedTreatmentView.status)]">
                                            {{ selectedTreatmentView.status }}
                                        </span>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- Treatment Info -->
                        <div class="card border-0 shadow-sm rounded-3">
                            <div class="card-body py-3 px-4">
                                <h6 class="fw-bold text-success mb-3">
                                    <i class="bi bi-clipboard2-pulse me-2"></i>Treatment Information
                                </h6>
                                <div v-if="selectedTreatmentView.treatment">
                                    <div class="mb-3">
                                        <label class="text-muted small fw-semibold">
                                            <i class="bi bi-clipboard2-pulse text-success me-1"></i>Diagnosis
                                        </label>
                                        <p class="mb-0 fw-semibold">{{ selectedTreatmentView.treatment.diagnosis || '—'
                                        }}</p>
                                    </div>
                                    <hr class="my-2">
                                    <div class="mb-3">
                                        <label class="text-muted small fw-semibold">
                                            <i class="bi bi-capsule text-success me-1"></i>Prescribed Medicines
                                        </label>
                                        <p class="mb-0 fw-semibold">{{ selectedTreatmentView.treatment.prescription ||
                                            '—' }}
                                        </p>
                                    </div>
                                    <hr class="my-2">
                                    <div>
                                        <label class="text-muted small fw-semibold">
                                            <i class="bi bi-journal-text text-success me-1"></i>Treatment Notes
                                        </label>
                                        <p class="mb-0 fw-semibold">{{ selectedTreatmentView.treatment.notes || '—' }}
                                        </p>
                                    </div>
                                </div>
                                <div v-else class="text-muted">
                                    <i class="bi bi-info-circle me-1"></i>No treatment details recorded.
                                </div>
                            </div>
                        </div>

                    </div>
                    <div class="modal-footer border-0 px-4 pb-4">
                        <button type="button" class="btn btn-outline-secondary" @click="showTreatmentViewModal = false">
                            <i class="bi bi-x-circle me-1"></i>Close
                        </button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Profile Edit Modal -->
        <div v-if="showProfileModal" class="modal d-block" tabindex="-1"
            style="background: rgba(0,0,0,0.55)"
            @click.self="showProfileModal = false">
            <div class="modal-dialog modal-lg modal-dialog-centered">
                <div class="modal-content shadow-lg border-0 rounded-4">

                    <!-- Header -->
                    <div class="modal-header bg-primary text-white rounded-top-4">
                        <h5 class="modal-title fw-bold">
                            <i class="bi bi-person-circle me-2"></i>Edit My Profile
                        </h5>
                        <button type="button" class="btn-close btn-close-white"
                            @click="showProfileModal = false"></button>
                    </div>

                    <!-- Body -->
                    <div class="modal-body p-4">
                        <div class="row g-3">
                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-person me-1 text-primary"></i> Full Name
                                </label>
                                <input type="text" class="form-control" :value="profileReadOnly.name" disabled />
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-award me-1 text-primary"></i> Specialization
                                </label>
                                <input type="text" class="form-control" :value="profileReadOnly.specialization" disabled />
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-mortarboard me-1 text-primary"></i> Qualification
                                </label>
                                <input type="text" class="form-control" :value="profileReadOnly.qualification" disabled />
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-briefcase me-1 text-primary"></i> Experience (years)
                                </label>
                                <input type="text" class="form-control" :value="profileReadOnly.experience" disabled />
                            </div>

                            <div class="col-12"><hr class="my-1" /></div>

                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-telephone me-1 text-primary"></i> Contact Number
                                </label>
                                <input type="text" class="form-control" v-model="profileForm.contact"
                                    placeholder="10-digit mobile number" maxlength="10" />
                            </div>
                            <div class="col-md-6">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-envelope me-1 text-primary"></i> Email Address
                                </label>
                                <input type="email" class="form-control" v-model="profileForm.email"
                                    placeholder="your@email.com" />
                            </div>

                            <div class="col-12"><hr class="my-1" /></div>

                            <div class="col-md-4">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-lock me-1 text-primary"></i> Current Password
                                </label>
                                <input type="password" class="form-control" v-model="profileForm.current_password"
                                    placeholder="Enter current password" />
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-shield-lock me-1 text-primary"></i> New Password
                                </label>
                                <input type="password" class="form-control" v-model="profileForm.new_password"
                                    placeholder="Min 8 characters" />
                            </div>
                            <div class="col-md-4">
                                <label class="form-label fw-semibold">
                                    <i class="bi bi-shield-check me-1 text-primary"></i> Confirm Password
                                </label>
                                <input type="password" class="form-control" v-model="profileForm.confirm_password"
                                    placeholder="Repeat new password" />
                            </div>
                        </div>

                        <!-- Feedback messages -->
                        <div v-if="profileError" class="alert alert-danger mt-3 mb-0 py-2">
                            <i class="bi bi-exclamation-circle me-1"></i>{{ profileError }}
                        </div>
                        <div v-if="profileSuccess" class="alert alert-success mt-3 mb-0 py-2">
                            <i class="bi bi-check-circle me-1"></i>{{ profileSuccess }}
                        </div>
                    </div>

                    <!-- Footer -->
                    <div class="modal-footer border-0 px-4 pb-4">
                        <button type="button" class="btn btn-outline-danger"
                            @click="showProfileModal = false">
                            <i class="bi bi-x-circle me-1"></i> Cancel
                        </button>
                        <button type="button" class="btn btn-outline-primary px-4" @click="submitProfileUpdate"
                            :disabled="profileLoading">
                            <span v-if="profileLoading" class="spinner-border spinner-border-sm me-1"></span>
                            <i v-else class="bi bi-check-circle me-1"></i>
                            {{ profileLoading ? 'Saving...' : 'Save Changes' }}
                        </button>
                    </div>
                </div>
            </div>
        </div>

        <!-- Footer -->
        <DashboardFooter />
    </div>
</template>
