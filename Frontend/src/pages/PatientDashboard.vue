<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useUserStore } from "@/stores/user.js";
import DashboardNavbar from "@/components/DashboardNavbar.vue";
import DashboardFooter from "@/components/DashboardFooter.vue";

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

// State
const dashboardData = ref(null);
const loading = ref(true);
const activeSection = ref('appointments');
const showSearchModal = ref(false);
const showBookingModal = ref(false);
const showProfileModal = ref(false);
const showTreatmentDetailsModal = ref(false);
const showRescheduleModal = ref(false);

// Search state
const searchFilters = ref({
    search: '',
    specialization: ''
});
const searchResults = ref([]);
const searchingDoctors = ref(false);

// Booking state
const selectedDoctor = ref(null);
const availableDates = ref([]);       // [{id, date, shift}] from API
const availableSlots = ref([]);       // [{time_slot, datetime}] from slots endpoint
const bookingStep = ref(1);           // 1 = pick date+shift, 2 = pick time slot
const selectedDateShift = ref(null);  // {date, shift} currently chosen
const bookingForm = ref({
    doctor_id: null,
    appointment_datetime: '',
    visit_type: 'consultation'
});

// Profile state
const profileForm = ref({
    name: '',
    age: '',
    gender: '',
    contact: '',
    email: '',
    address: ''
});

// Treatment details state
const selectedTreatmentDetails = ref(null);

// Reschedule state
const rescheduleAppointmentId = ref(null);
const rescheduleDateTime = ref('');
const rescheduleAvailableDates = ref([]);   // [{id, date, shift}]
const rescheduleAvailableSlots = ref([]);   // [{time_slot, datetime}]
const rescheduleStep = ref(1);             // 1 = pick date+shift, 2 = pick time slot
const rescheduleSelectedDateShift = ref(null);

// Appointment list state
const appointmentFilter = ref('all');
const appointments = ref([]);
const isLoadingAppointments = ref(false);

// Treatment History state
const treatmentHistory = ref([]);
const isTreatmentHistoryLoading = ref(false);

const loadTreatmentHistory = async () => {
    if (treatmentHistory.value.length > 0) return; // already loaded
    isTreatmentHistoryLoading.value = true;
    try {
        const data = await userStore.fetchPatientTreatmentHistory();
        treatmentHistory.value = Array.isArray(data) ? data : [];
    } catch (error) {
        console.error('Failed to load treatment history:', error);
    } finally {
        isTreatmentHistoryLoading.value = false;
    }
};

// CSV Export state
const isExporting = ref(false);
const exportStatus = ref(null);  // null | 'pending' | 'processing' | 'completed' | 'failed'
const exportMessage = ref('');
let exportPollInterval = null;

async function handleExportHistory() {
    if (isExporting.value) return;
    isExporting.value = true;
    exportStatus.value = 'pending';
    exportMessage.value = 'Queuing your export...';
    try {
        const result = await userStore.exportTreatmentHistory();
        const taskId = result.task_id;

        // Poll for completion every 3 seconds
        exportPollInterval = setInterval(async () => {
            try {
                const statusResult = await userStore.checkExportStatus(taskId);
                exportStatus.value = statusResult.status;
                exportMessage.value = statusResult.message;

                if (statusResult.status === 'completed' || statusResult.status === 'failed') {
                    clearInterval(exportPollInterval);
                    isExporting.value = false;
                }
            } catch {
                clearInterval(exportPollInterval);
                isExporting.value = false;
                exportStatus.value = 'failed';
                exportMessage.value = 'Could not check export status. Please try again.';
            }
        }, 3000);
    } catch (err) {
        isExporting.value = false;
        exportStatus.value = 'failed';
        exportMessage.value = err.message || 'Export failed. Please try again.';
    }
}

// Toast notification state
const toast = ref({ show: false, message: '', type: 'success' });

let toastTimer = null;
const showToast = (message, type = 'success') => {
    clearTimeout(toastTimer);
    toast.value = { show: true, message, type };
    toastTimer = setTimeout(() => { toast.value.show = false; }, 5000);
};

// Computed
const patientName = computed(() => dashboardData.value?.patient?.name || 'Patient');
const uniqueSpecializations = computed(() => dashboardData.value?.specializations || []);

// Format functions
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

const formatDateHeader = (dateString) => {
    const date = new Date(dateString);
    const today = new Date();
    const tomorrow = new Date(today);
    tomorrow.setDate(tomorrow.getDate() + 1);

    // Check if it's today
    if (date.toDateString() === today.toDateString()) {
        return `Today, ${date.toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}`;
    }
    // Check if it's tomorrow
    if (date.toDateString() === tomorrow.toDateString()) {
        return `Tomorrow, ${date.toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}`;
    }
    // Otherwise show day name with date
    return date.toLocaleDateString('en-IN', {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
        year: 'numeric'
    });
};

const formatTimeSlot = (timeString) => {
    // Convert 24-hour format to 12-hour AM/PM format
    const [hours, minutes] = timeString.split(':');
    const hour = parseInt(hours);
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const displayHour = hour % 12 || 12;
    return `${displayHour}:${minutes} ${ampm}`;
};

const formatTime = (isoString) => {
    if (!isoString) return '';
    const date = new Date(isoString);
    return date.toLocaleTimeString('en-IN', {
        hour: '2-digit',
        minute: '2-digit'
    });
};

const getStatusBadgeClass = (status) => {
    switch (status) {
        case 'completed': return 'border border-success text-success';
        case 'cancelled': return 'border border-danger text-danger';
        case 'scheduled': return 'border border-primary text-primary';
        case 'confirmed': return 'border border-info text-info';
        default: return 'border border-secondary text-secondary';
    }
};

// Methods
const loadDashboardData = async () => {
    loading.value = true;
    try {
        const data = await userStore.fetchPatientDashboardStats();
        dashboardData.value = data;
        if (data.patient) {
            profileForm.value = {
                name: data.patient.name || '',
                age: data.patient.age || '',
                gender: data.patient.gender || '',
                contact: data.patient.contact || '',
                email: data.patient.email || '',
                address: data.patient.address || ''
            };
        }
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
        const data = await userStore.fetchPatientAppointments(appointmentFilter.value);
        appointments.value = Array.isArray(data) ? data : [];
    } catch (error) {
        console.error('Failed to load appointments:', error);
    } finally {
        isLoadingAppointments.value = false;
    }
};

const openSearchModal = (preserveFilters = false) => {
    if (!preserveFilters) {
        searchFilters.value = { search: '', specialization: '' };
    }
    showSearchModal.value = true;
    handleSearchDoctors();
};

const handleSearchDoctors = async () => {
    searchingDoctors.value = true;
    try {
        const results = await userStore.searchDoctors(searchFilters.value);
        searchResults.value = results;
    } catch (error) {
        alert(`Error: ${error.message}`);
    } finally {
        searchingDoctors.value = false;
    }
};

const openBookingModal = async (doctor) => {
    selectedDoctor.value = doctor;
    try {
        const data = await userStore.fetchDoctorAvailabilityForPatient(doctor.id);
        availableDates.value = data.available_dates || [];
        availableSlots.value = [];
        selectedDateShift.value = null;
        bookingStep.value = 1;
        bookingForm.value = {
            doctor_id: doctor.id,
            appointment_datetime: '',
            visit_type: 'consultation'
        };
        showSearchModal.value = false;
        showBookingModal.value = true;
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const selectBookingDateShift = async (dateShiftEntry) => {
    selectedDateShift.value = dateShiftEntry;
    bookingForm.value.appointment_datetime = '';
    availableSlots.value = [];
    bookingStep.value = 2;
    try {
        const slots = await userStore.fetchDoctorAvailableSlots(
            bookingForm.value.doctor_id,
            dateShiftEntry.date,
            dateShiftEntry.shift
        );
        availableSlots.value = slots;
    } catch (error) {
        alert(`Error loading slots: ${error.message}`);
    }
};

const handleBookAppointment = async () => {
    if (!bookingForm.value.appointment_datetime) {
        alert('Please select an appointment time');
        return;
    }

    try {
        await userStore.bookAppointment(bookingForm.value);
        alert('Appointment booked successfully!');
        showBookingModal.value = false;
        await Promise.all([loadDashboardData(), loadAppointments()]);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const openProfileModal = () => {
    if (dashboardData.value?.patient) {
        profileForm.value = {
            name: dashboardData.value.patient.name || '',
            age: dashboardData.value.patient.age || '',
            gender: dashboardData.value.patient.gender || '',
            contact: dashboardData.value.patient.contact || '',
            email: dashboardData.value.patient.email || '',
            address: dashboardData.value.patient.address || ''
        };
        showProfileModal.value = true;
    }
};

const handleUpdateProfile = async () => {
    try {
        await userStore.updatePatientProfile(profileForm.value);
        alert('Profile updated successfully!');
        showProfileModal.value = false;
        await loadDashboardData();
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const viewTreatmentDetails = (appointment) => {
    selectedTreatmentDetails.value = appointment;
    showTreatmentDetailsModal.value = true;
};

const openRescheduleModal = async (appointment) => {
    rescheduleAppointmentId.value = appointment.id;
    rescheduleDateTime.value = '';
    rescheduleStep.value = 1;
    rescheduleSelectedDateShift.value = null;
    rescheduleAvailableSlots.value = [];

    try {
        const data = await userStore.fetchDoctorAvailabilityForPatient(appointment.doctor_id);
        rescheduleAvailableDates.value = data.available_dates || [];
        showRescheduleModal.value = true;
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const selectRescheduleDateShift = async (dateShiftEntry) => {
    rescheduleSelectedDateShift.value = dateShiftEntry;
    rescheduleDateTime.value = '';
    rescheduleAvailableSlots.value = [];
    rescheduleStep.value = 2;
    try {
        // We need the doctor_id — get it from the appointments list
        const apt = appointments.value?.find(
            a => a.id === rescheduleAppointmentId.value
        );
        if (!apt) return;
        const slots = await userStore.fetchDoctorAvailableSlots(
            apt.doctor_id,
            dateShiftEntry.date,
            dateShiftEntry.shift
        );
        rescheduleAvailableSlots.value = slots;
    } catch (error) {
        alert(`Error loading slots: ${error.message}`);
    }
};

const handleRescheduleAppointment = async () => {
    if (!rescheduleDateTime.value) {
        alert('Please select a new appointment time');
        return;
    }

    try {
        await userStore.rescheduleAppointment(rescheduleAppointmentId.value, rescheduleDateTime.value);
        alert('Appointment rescheduled successfully!');
        showRescheduleModal.value = false;
        await Promise.all([loadDashboardData(), loadAppointments()]);
    } catch (error) {
        alert(`Error: ${error.message}`);
    }
};

const handleCancelAppointment = async (appointmentId) => {
    if (!confirm('Are you sure you want to cancel this appointment?')) return;

    try {
        await userStore.cancelAppointment(appointmentId);
        alert('Appointment cancelled successfully');
        await Promise.all([loadDashboardData(), loadAppointments()]);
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
        <DashboardNavbar navbarId="patientNavbar" />

        <div class="container-fluid">

            <!-- Toast Notification -->
            <div v-if="toast.show"
                :class="['alert', `alert-${toast.type}`, 'position-fixed', 'top-0', 'end-0', 'm-3', 'shadow', 'rounded-3', 'd-flex', 'align-items-center', 'gap-2']"
                style="z-index: 9999; min-width: 320px; max-width: 420px;" role="alert">
                <i
                    :class="['bi', toast.type === 'success' ? 'bi-check-circle-fill' : toast.type === 'danger' ? 'bi-x-circle-fill' : toast.type === 'warning' ? 'bi-exclamation-triangle-fill' : 'bi-info-circle-fill']"></i>
                <span class="flex-grow-1">{{ toast.message }}</span>
                <button type="button" class="btn-close" @click="toast.show = false" aria-label="Close"></button>
            </div>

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
                        Welcome back, {{ patientName }}!
                    </h3>
                    <p class="text-dark p-2 mb-0">
                        Find doctors, book appointments, view your medical history, and manage your health — all from
                        your patient dashboard.
                    </p>
                </div>

                <!-- Stats Cards -->
                <div class="row g-3 mb-4">
                    <div class="col-6 col-md-4">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #20c997;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-calendar-day" style="font-size: 2.5rem;"></i>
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
                    <div class="col-6 col-md-4">
                        <div class="card text-light border-0 shadow rounded-4" style="background-color: #fd7e14;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-calendar-check" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Upcoming Appointments</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.upcoming_count }}</h2>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                    <div class="col-6 col-md-4">
                        <div class="card text-white border-0 shadow rounded-4" style="background-color: #0d6efd;">
                            <div class="card-body p-4">
                                <div class="d-flex align-items-center gap-3">
                                    <div>
                                        <i class="bi bi-check-circle" style="font-size: 2.5rem;"></i>
                                    </div>
                                    <div>
                                        <h6 class="card-title mb-1" style="font-size: 1rem;">Completed Appointments</h6>
                                        <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                                            dashboardData.past_count }}</h2>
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
                            <button @click="openSearchModal(false)" class="btn btn-outline-success rounded-3 p-2 m-2">
                                <i class="bi bi-search-heart me-1"></i> Find a Doctor
                            </button>
                            <button @click="openProfileModal" class="btn btn-outline-primary rounded-3 p-2 m-2">
                                <i class="bi bi-person-gear me-1"></i> Edit Profile
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Nav Tabs -->
                <ul class="nav nav-tabs bg-white rounded-4 mb-4">
                    <li class="nav-item">
                        <a class="nav-link" :class="activeSection === 'find' ? 'active fw-semibold' : 'text-muted'"
                            href="#" @click.prevent="activeSection = 'find'">
                            <i class="bi bi-search-heart me-1"></i> Find Doctors
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" :class="activeSection === 'appointments' ? 'active fw-semibold' : 'text-muted'"
                            href="#" @click.prevent="activeSection = 'appointments'">
                            <i class="bi bi-calendar-check me-1"></i> Appointments
                        </a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" :class="activeSection === 'history' ? 'active fw-semibold' : 'text-muted'"
                            href="#" @click.prevent="activeSection = 'history'; loadTreatmentHistory()">
                            <i class="bi bi-clipboard2-pulse me-1"></i> Treatment History
                        </a>
                    </li>
                </ul>
            

                <!-- Find a Doctor -->
                <div v-if="activeSection === 'find'" class="card bg-primary shadow-lg p-5 mb-4">
                    <div class="card-body p-4">
                        <div class="d-flex justify-content-between align-items-center">
                            <div class="text-white">
                                <h2 class="fw-bold mb-2">Find a Doctor</h2>
                                <p class="mb-0 opacity-75">Browse our network of experienced doctors and book your
                                    appointment
                                    instantly</p>
                            </div>
                            <button @click="openSearchModal(false)"
                                class="btn btn-light btn-lg px-5 rounded-3 fw-semibold">
                                <i class="bi bi-search"></i> Browse Doctors
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Specializations Available -->
                <div v-if="activeSection === 'find'" class="card border-0 shadow mb-4">
                    <div class="card-body p-4">
                        <h5 class="mb-4 fw-bold">
                            <i class="bi bi-funnel"></i> Available Specializations
                        </h5>
                        <div class="d-flex flex-wrap gap-2">
                            <span v-for="spec in uniqueSpecializations" :key="spec"
                                class="btn btn-outline-primary rounded-pill" style="cursor: pointer;"
                                @click="searchFilters.specialization = spec; openSearchModal(true)">
                                {{ spec }}
                            </span>
                            <span v-if="uniqueSpecializations.length === 0" class="text-muted">
                                No specializations available
                            </span>
                        </div>
                    </div>
                </div>

                <!-- Appointments -->
                <div v-if="activeSection === 'appointments'" class="card border-0 shadow mb-4">
                    <div class="card-header bg-primary text-white border-0 p-4">
                        <div class="d-flex justify-content-between align-items-center flex-wrap gap-2">
                            <h5 class="m-0 fw-bold">
                                <i class="bi bi-calendar-event text-white"></i> Appointments
                            </h5>
                            <button
                                @click="handleExportHistory"
                                :disabled="isExporting"
                                class="btn btn-light btn-sm fw-semibold"
                                title="Export your complete treatment history as a CSV sent to your email">
                                <span v-if="isExporting" class="spinner-border spinner-border-sm me-1" role="status"></span>
                                <i v-else class="bi bi-download me-1"></i>
                                {{ isExporting ? 'Exporting...' : 'Export History' }}
                            </button>
                        </div>
                    </div>

                    <!-- Export status banner -->
                    <div v-if="exportStatus" class="px-4 pt-3">
                        <div :class="['alert', 'py-2', 'mb-0',
                            exportStatus === 'completed' ? 'alert-success' :
                            exportStatus === 'failed'    ? 'alert-danger'  :
                            'alert-info']" role="alert">
                            <i :class="[
                                'bi me-2',
                                exportStatus === 'completed' ? 'bi-check-circle-fill' :
                                exportStatus === 'failed'    ? 'bi-x-circle-fill'     :
                                'bi-hourglass-split'
                            ]"></i>
                            {{ exportMessage }}
                        </div>
                    </div>

                    <!-- Filter Row -->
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

                    <div class="card-body p-1">
                        <div v-if="isLoadingAppointments" class="text-center py-5">
                            <div class="spinner-border text-primary" role="status">
                                <span class="visually-hidden">Loading...</span>
                            </div>
                        </div>

                        <div v-else-if="appointments.length > 0" class="table-responsive">
                            <table class="table table-hover mb-0">
                                <thead class="table-primary border-rounded fw-semibold text-align-center">
                                    <tr class="border-0 text-center">
                                        <th class="border-0">Date & Time</th>
                                        <th class="border-0">Doctor</th>
                                        <th class="border-0">Specialization</th>
                                        <th class="border-0">Visit Type</th>
                                        <th class="border-0">Status</th>
                                        <th class="border-0">Treatment</th>
                                        <th class="border-0">Actions</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    <tr v-for="apt in appointments" :key="apt.id" class="border-0 text-center">
                                        <td class="border-0">{{ formatDateTime(apt.appointment_datetime) }}</td>
                                        <td class="border-0"><strong>Dr. {{ apt.doctor_name }}</strong></td>
                                        <td class="border-0">{{ apt.doctor_specialization }}</td>
                                        <td class="border-0"><span class="badge border border-secondary text-secondary small">{{ apt.visit_type }}</span></td>
                                        <td class="border-0">
                                            <span :class="['badge', getStatusBadgeClass(apt.status)]">
                                                {{ apt.status }}
                                            </span>
                                        </td>
                                        <td class="border-0">
                                            <span v-if="apt.has_treatment" class="badge border border-success text-success small">
                                                <i class="bi bi-check-circle"></i> Available
                                            </span>
                                            <span v-else class="badge border border-secondary text-muted small">N/A</span>
                                        </td>
                                        <td class="border-0 text-center">
                                            <button v-if="apt.status === 'scheduled'" @click="openRescheduleModal(apt)"
                                                class="btn btn-warning btn-sm me-1" title="Reschedule appointment">
                                                <small><i class="bi bi-arrow-repeat"></i> Reschedule</small>
                                            </button>
                                            <button v-if="apt.status === 'scheduled'" @click="handleCancelAppointment(apt.id)"
                                                class="btn btn-danger btn-sm me-1" title="Cancel appointment">
                                                <small><i class="bi bi-x-circle"></i> Cancel</small>
                                            </button>
                                            <button v-if="apt.has_treatment" @click="viewTreatmentDetails(apt)"
                                                class="btn btn-info btn-sm" title="View treatment details">
                                                <i class="bi bi-file-text"></i> View
                                            </button>
                                            <span v-if="!apt.has_treatment && apt.status !== 'scheduled'" class="text-muted">-</span>
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                        <div v-else class="text-center p-5">
                            <div><i class="bi bi-calendar-x"></i></div>
                            <p class="text-muted fw-semibold mb-3">No appointments found for the selected filter.</p>
                            <button @click="openSearchModal(false)" class="btn btn-success rounded-3 px-4">
                                <i class="bi bi-plus-circle me-2"></i> Book an Appointment
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Treatment History -->
                <div v-if="activeSection === 'history'" class="mb-4">
                    <div class="card border-0 shadow">
                        <div class="card-header bg-primary text-white border-0 p-4">
                            <h5 class="m-0 fw-bold">
                                <i class="bi bi-clipboard2-pulse me-2"></i>Treatment History
                            </h5>
                        </div>
                        <div class="card-body p-4">

                            <!-- Loading -->
                            <div v-if="isTreatmentHistoryLoading" class="text-center py-5">
                                <div class="spinner-border text-primary" role="status">
                                    <span class="visually-hidden">Loading...</span>
                                </div>
                            </div>

                            <!-- Empty state -->
                            <div v-else-if="treatmentHistory.length === 0" class="text-center py-5 text-muted">
                                <i class="bi bi-clipboard-x" style="font-size:3rem;color:#d9d9d9;"></i>
                                <p class="mt-3 fw-semibold">No appointment history found.</p>
                                <p class="small">Your appointment and treatment details will appear here once booked.</p>
                            </div>

                            <!-- Records -->
                            <div v-else>
                                <h6 class="fw-bold mb-3">
                                    <i class="bi bi-clock-history me-2 text-primary"></i>
                                    Appointment History
                                    <span class="badge border border-primary text-primary small ms-2">{{ treatmentHistory.length }}</span>
                                </h6>

                                <div v-for="(record, index) in treatmentHistory" :key="record.id" class="mb-4">
                                    <!-- Header row -->
                                    <div class="d-flex align-items-center mb-2 px-1">
                                        <span class="badge border border-secondary text-secondary small me-2">#{{ index + 1 }}</span>
                                        <span class="fw-semibold me-2">{{ record.appointment_date ? new Date(record.appointment_date).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' }) : '—' }}</span>
                                        <span class="text-muted small">Dr. {{ record.doctor_name }} ({{ record.doctor_specialization }})</span>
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
                                                        <div class="col-7 fw-semibold small">Dr. {{ record.doctor_name }}</div>
                                                    </div>
                                                    <div class="row g-1 mb-1">
                                                        <div class="col-5 text-muted small fw-semibold">Specialization</div>
                                                        <div class="col-7 fw-semibold small">{{ record.doctor_specialization }}</div>
                                                    </div>
                                                    <div class="row g-1 mb-1">
                                                        <div class="col-5 text-muted small fw-semibold">Visit Type</div>
                                                        <div class="col-7">
                                                            <span class="badge border border-primary text-primary small">{{ record.visit_type || '—' }}</span>
                                                        </div>
                                                    </div>
                                                    <div class="row g-1">
                                                        <div class="col-5 text-muted small fw-semibold">Status</div>
                                                        <div class="col-7">
                                                            <span :class="['badge border small', record.status === 'completed' ? 'border-success text-success' : record.status === 'cancelled' ? 'border-danger text-danger' : 'border-primary text-primary']">
                                                                {{ record.status }}
                                                            </span>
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
                                                                <i class="bi bi-clipboard2-pulse text-success me-1"></i>Diagnosis
                                                            </label>
                                                            <p class="mb-0 fw-semibold small">{{ record.treatment.diagnosis || '—' }}</p>
                                                        </div>
                                                        <hr class="my-2">
                                                        <div class="mb-2">
                                                            <label class="text-muted small fw-semibold d-block">
                                                                <i class="bi bi-capsule text-success me-1"></i>Prescribed Medicines
                                                            </label>
                                                            <p class="mb-0 fw-semibold small">{{ record.treatment.prescription || '—' }}</p>
                                                        </div>
                                                        <hr class="my-2">
                                                        <div>
                                                            <label class="text-muted small fw-semibold d-block">
                                                                <i class="bi bi-journal-text text-success me-1"></i>Treatment Notes
                                                            </label>
                                                            <p class="mb-0 fw-semibold small">{{ record.treatment.notes || '—' }}</p>
                                                        </div>
                                                    </div>
                                                    <div v-else class="text-muted small d-flex align-items-center h-100 py-3">
                                                        <i class="bi bi-info-circle me-2"></i>No treatment details recorded for this appointment.
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    <hr v-if="index < treatmentHistory.length - 1" class="mt-4 opacity-25">
                                </div>
                            </div>

                        </div>
                    </div>
                </div>

                <!-- Edit Profile -->
            </div>


            <!-- Search Doctors Modal -->
            <div v-if="showSearchModal" class="modal d-block" tabindex="-1" style="background-color: rgba(0,0,0,0.6)">
                <div class="modal-dialog modal-xl">
                    <div class="modal-content">
                        <div class="modal-header bg-primary text-white">
                            <h5 class="modal-title"><strong> Search Doctors</strong></h5>
                            <button type="button" class="btn-close" @click="showSearchModal = false"></button>
                        </div>
                        <div class="modal-body">
                            <!-- Search Filters -->
                            <div class="card border-0 shadow-sm mb-4">
                                <div class="card-body p-4">
                                    <h6 class="mb-4 fw-bold text-primary">
                                        <i class="bi bi-funnel"></i> Filter & Search
                                    </h6>
                                    <div class="row g-3">

                                        <div class="col-md-4 ">
                                            <label class="form-label fw-semibold mb-2">
                                                <i class="bi bi-person-badge"></i> Search by Doctor Name
                                            </label>
                                            <input v-model="searchFilters.search" type="text" class="form-control"
                                                placeholder="Enter doctor name" @keyup.enter="handleSearchDoctors" />
                                        </div>
                                        <div class="col-md-4">
                                            <label class="form-label fw-semibold mb-2">
                                                <i class="bi bi-stethoscope"></i> Specialization
                                            </label>
                                            <input v-model="searchFilters.specialization" type="text"
                                                class="form-control" placeholder="Enter specialization"
                                                @keyup.enter="handleSearchDoctors" />
                                        </div>
                                        <div class="col-md-4 d-flex align-items-end">
                                            <button @click="handleSearchDoctors"
                                                class="btn btn-primary btn fw-semibold rounded-3">
                                                <i class="bi bi-search"></i> Search
                                            </button>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Search Results -->
                            <div v-if="searchingDoctors" class="text-center p-3">
                                <div class="spinner-border" role="status"></div>
                                <p>Searching doctors...</p>
                            </div>

                            <div v-else-if="searchResults.length > 0">
                                <h6 class="mb-4">Search Results ({{ searchResults.length }} doctors found)</h6>
                                <div class="row g-3">
                                    <div v-for="doctor in searchResults" :key="doctor.id" class="col-12">
                                        <div class="card h-100 border-0 shadow-sm hover-card">
                                            <div class="card-body p-0">
                                                <div class="row g-0 align-items-center">
                                                    <!-- Doctor Image -->
                                                    <div class="col-auto p-4">
                                                        <div class="rounded-circle bg-light d-flex align-items-center justify-content-center"
                                                            style="width: 100px; height: 100px; font-size: 40px;">
                                                            <i class="bi bi-person-circle text-primary"></i>
                                                        </div>
                                                    </div>

                                                    <!-- Doctor Info -->
                                                    <div class="col p-4">
                                                        <!-- Name and Specialty -->
                                                        <div class="d-flex align-items-center gap-2 mb-2">
                                                            <h5 class="mb-0 fw-bold">Dr. {{ doctor.name }}</h5>
                                                            <span class="badge bg-success"
                                                                v-if="doctor.available_slots > 0">
                                                                <i class="bi bi-circle-fill"></i> Available
                                                            </span>
                                                            <span class="badge bg-danger" v-else>
                                                                <i class="bi bi-circle-fill"></i> Unavailable
                                                            </span>
                                                        </div>

                                                        <p class="text-muted mb-3">{{ doctor.specialization }}</p>

                                                        <!-- Main Info Row -->
                                                        <div class="row g-3 mb-3">
                                                            <div class="col-md-2">
                                                                <small class="d-block text-muted">Gender</small>
                                                                <strong>{{ doctor.gender }}</strong>
                                                            </div>
                                                            <div class="col-md-2">
                                                                <small class="d-block text-muted">Experience</small>
                                                                <strong>{{ doctor.experience }} years</strong>
                                                            </div>
                                                            <div class="col-md-3">
                                                                <small class="d-block text-muted">Qualification</small>
                                                                <strong>{{ doctor.qualification }}</strong>
                                                            </div>
                                                            <div class="col-md-2">
                                                                <small class="d-block text-muted">Fee</small>
                                                                <strong>₹{{ doctor.consultation_fee }}</strong>
                                                            </div>
                                                            <div class="col-md-3">
                                                                <small class="d-block text-muted">Available
                                                                    Slots</small>
                                                                <strong
                                                                    :class="doctor.available_slots > 0 ? 'text-success' : 'text-danger'">
                                                                    {{ doctor.available_slots }} slots
                                                                </strong>
                                                            </div>
                                                        </div>

                                                        <!-- Description -->
                                                        <p class="text-muted mb-0 small" v-if="doctor.description">
                                                            <i class="bi bi-chat-left-quote"></i> {{ doctor.description
                                                            }}
                                                        </p>
                                                    </div>

                                                    <!-- Action Button -->
                                                    <div class="col-auto p-4">
                                                        <button @click="openBookingModal(doctor)"
                                                            class="btn btn-success px-4 rounded-3"
                                                            :disabled="doctor.available_slots === 0"
                                                            style="white-space: nowrap;">
                                                            {{ doctor.available_slots > 0 ? 'Book Appointment' :
                                                                'No slots available' }}
                                                        </button>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div v-else-if="searchResults.length === 0 && !searchingDoctors" class="text-center p-3">
                                <p class="text-muted">No doctors found. Try different search criteria.</p>
                            </div>
                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" @click="showSearchModal = false">
                                Close
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Book Appointment Modal -->
            <div v-if="showBookingModal" class="modal d-block" tabindex="-1" style="background: rgba(0,0,0,0.55)">
                <div class="modal-dialog modal-xl modal-dialog-centered">
                    <div class="modal-content shadow-lg border-0 rounded-4">

                        <!-- Header -->
                        <div class="modal-header bg-primary text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                Book Appointment — Dr. {{ selectedDoctor?.name }}
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showBookingModal = false"></button>
                        </div>

                        <!-- Body -->
                        <div class="modal-body p-4">

                            <!-- Doctor Info Card -->
                            <div v-if="selectedDoctor" class="card mb-4 border-0 shadow-sm">
                                <div class="card-body p-4">
                                    <div class="row g-4 align-items-start">
                                        <!-- Left: Doctor Icon -->
                                        <div class="col-md-auto text-center">
                                            <div class="rounded-circle bg-light d-flex align-items-center justify-content-center mx-auto g-2"
                                                style="width: 150px; height: 150px; font-size: 100px;">
                                                <i class="bi bi-person-circle text-primary"></i>
                                            </div>
                                        </div>

                                        <!-- Right: Doctor Details -->
                                        <div class="col">
                                            <h6 class="fw-bold mb-3 text-primary">Doctor Details</h6>
                                            <div class="row g-0 small">
                                                <div class="col-md-6 border-bottom-light py-2">
                                                    <strong>Specialization:</strong> {{ selectedDoctor.specialization }}
                                                </div>
                                                <div class="col-md-6 border-bottom-light py-2">
                                                    <strong>Experience:</strong> {{ selectedDoctor.experience }} years
                                                </div>
                                                <div class="col-md-6 border-bottom-light py-2">
                                                    <strong>Gender:</strong> {{ selectedDoctor.gender }}
                                                </div>
                                                <div class="col-md-6 border-bottom-light py-2">
                                                    <strong>Qualification:</strong> {{ selectedDoctor.qualification }}
                                                </div>
                                                <div class="col-md-6 border-bottom-light py-2">
                                                    <strong>Fee:</strong> ₹{{ selectedDoctor.consultation_fee }}
                                                </div>
                                                <div class="col-12 pt-2">
                                                    <strong>Description:</strong>
                                                    {{ selectedDoctor.description || 'N/A' }}
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <!-- Visit Type -->
                            <div class="mb-4">
                                <label class="form-label fw-semibold">Visit Type</label>
                                <select v-model="bookingForm.visit_type" class="form-select">
                                    <option value="consultation">Consultation</option>
                                    <option value="follow-up">Follow-up</option>
                                    <option value="emergency">Emergency</option>
                                </select>
                            </div>

                            <!-- STEP 1: Pick Date + Shift -->
                            <div v-if="bookingStep === 1">
                                <label class="form-label fw-semibold mb-3">
                                    <i class="bi bi-calendar-check"></i> Step 1: Select a Date &amp; Shift
                                </label>

                                <div v-if="availableDates.length > 0" class="row g-2">
                                    <div v-for="entry in availableDates" :key="entry.id" class="col-6 col-md-4">
                                        <button @click="selectBookingDateShift(entry)"
                                            class="btn btn-outline-primary w-100 py-3 text-start">
                                            <div class="fw-bold">
                                                <i
                                                    :class="['bi me-1', entry.shift === 'morning' ? 'bi-sunrise text-warning' : 'bi-moon-stars text-primary']"></i>
                                                {{ new Date(entry.date + 'T00:00:00').toLocaleDateString('en-IN', {
                                                    weekday: 'short', day: '2-digit', month: 'short'
                                                }) }}
                                            </div>
                                            <small class="text-muted">
                                                {{ entry.shift === 'morning' ? 'Morning (9 AM – 1 PM)' :
                                                    'Evening (6 PM – 9 PM)' }}
                                            </small>
                                        </button>
                                    </div>
                                </div>

                                <div v-else class="alert alert-warning d-flex align-items-center" role="alert">
                                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                                    <div>No available dates for this doctor in the next 7 days.</div>
                                </div>
                            </div>

                            <!-- STEP 2: Pick Time Slot -->
                            <div v-if="bookingStep === 2">
                                <div class="d-flex align-items-center gap-3 mb-3">
                                    <button
                                        @click="bookingStep = 1; availableSlots = []; bookingForm.appointment_datetime = ''"
                                        class="btn btn-sm btn-outline-secondary">
                                        <i class="bi bi-arrow-left"></i> Back
                                    </button>
                                    <label class="form-label fw-semibold mb-0">
                                        <i class="bi bi-clock"></i> Step 2: Select a Time Slot
                                        <span class="text-muted ms-2 small" v-if="selectedDateShift">
                                            ({{ new Date(selectedDateShift.date +
                                                'T00:00:00').toLocaleDateString('en-IN', {
                                                    weekday: 'long', day: '2-digit',
                                                    month: 'short'
                                                }) }}
                                            — {{ selectedDateShift.shift === 'morning' ? 'Morning' : 'Evening' }})
                                        </span>
                                    </label>
                                </div>

                                <div v-if="availableSlots.length > 0" class="row g-2">
                                    <div v-for="(slot, idx) in availableSlots" :key="idx" class="col-6 col-md-3">
                                        <input type="radio" class="btn-check" :id="`slot-${idx}`" :value="slot.datetime"
                                            v-model="bookingForm.appointment_datetime" name="appointment_slot">
                                        <label
                                            class="btn btn-outline-success w-100 d-flex align-items-center justify-content-center py-3"
                                            :for="`slot-${idx}`">
                                            <i class="bi bi-clock me-2"></i>
                                            <span class="fw-semibold">{{ formatTimeSlot(slot.time_slot) }}</span>
                                        </label>
                                    </div>
                                </div>

                                <div v-else class="alert alert-warning d-flex align-items-center" role="alert">
                                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                                    <div>No available time slots for this date and shift. Please go back and choose
                                        another.</div>
                                </div>
                            </div>

                        </div>

                        <!-- Footer -->
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button class="btn btn-outline-danger" @click="showBookingModal = false">
                                Cancel
                            </button>

                            <button class="btn btn-outline-success px-4" @click="handleBookAppointment"
                                :disabled="!bookingForm.appointment_datetime">
                                <i class="bi bi-check-circle me-1"></i> Confirm Booking
                            </button>
                        </div>

                    </div>
                </div>
            </div>

            <!-- Profile Modal -->
            <div v-if="showProfileModal" class="modal d-block" tabindex="-1" style="background: rgba(0,0,0,0.55)">
                <div class="modal-dialog modal-lg modal-dialog-centered">
                    <div class="modal-content shadow-lg border-0 rounded-4">

                        <!-- Header -->
                        <div class="modal-header bg-primary text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                <i class="bi bi-person-gear me-2"></i>Edit Profile
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showProfileModal = false"></button>
                        </div>

                        <!-- Body -->
                        <div class="modal-body p-4">
                            <form @submit.prevent="handleUpdateProfile">
                                <div class="row g-3">
                                    <div class="col-md-6">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-person me-1 text-primary"></i> Full Name
                                        </label>
                                        <input v-model="profileForm.name" type="text" class="form-control"
                                            placeholder="Enter your full name" required />
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-calendar2 me-1 text-primary"></i> Age
                                        </label>
                                        <input v-model="profileForm.age" type="number" class="form-control"
                                            placeholder="Age" required />
                                    </div>
                                    <div class="col-md-3">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-gender-ambiguous me-1 text-primary"></i> Gender
                                        </label>
                                        <select v-model="profileForm.gender" class="form-select" required>
                                            <option value="">Select Gender</option>
                                            <option value="Male">Male</option>
                                            <option value="Female">Female</option>
                                            <option value="Other">Other</option>
                                        </select>
                                    </div>
                                    <div class="col-md-6">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-telephone me-1 text-primary"></i> Contact
                                        </label>
                                        <input v-model="profileForm.contact" type="text" class="form-control"
                                            placeholder="10-digit mobile number" required />
                                    </div>
                                    <div class="col-md-6">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-envelope me-1 text-primary"></i> Email
                                        </label>
                                        <input v-model="profileForm.email" type="email" class="form-control"
                                            placeholder="Email address" required />
                                    </div>
                                    <div class="col-12">
                                        <label class="form-label fw-semibold">
                                            <i class="bi bi-geo-alt me-1 text-primary"></i> Address
                                        </label>
                                        <textarea v-model="profileForm.address" class="form-control" rows="3"
                                            placeholder="Your address"></textarea>
                                    </div>
                                </div>
                            </form>
                        </div>

                        <!-- Footer -->
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button type="button" class="btn btn-outline-danger" @click="showProfileModal = false">
                                <i class="bi bi-x-circle me-1"></i> Cancel
                            </button>
                            <button type="button" class="btn btn-outline-primary px-4" @click="handleUpdateProfile">
                                <i class="bi bi-check-circle me-1"></i> Save Changes
                            </button>
                        </div>

                    </div>
                </div>
            </div>

            <!-- Treatment Details Modal -->
            <div v-if="showTreatmentDetailsModal" class="modal d-block" tabindex="-1"
                style="background-color: rgba(0,0,0,0.5)">
                <div class="modal-dialog modal-lg modal-dialog-centered">
                    <div class="modal-content border-0 rounded-4 shadow-lg">
                        <div class="modal-header bg-primary text-white rounded-top-4">
                            <h5 class="modal-title fw-bold">
                                <i class="bi bi-file-medical me-2"></i>Treatment Details
                            </h5>
                            <button type="button" class="btn-close btn-close-white"
                                @click="showTreatmentDetailsModal = false"></button>
                        </div>
                        <div class="modal-body p-4">
                            <div v-if="selectedTreatmentDetails">

                                <!-- Appointment Info -->
                                <div class="card border-0 shadow-sm rounded-3 mb-4">
                                    <div class="card-body py-3 px-4">
                                        <h6 class="fw-bold text-primary mb-3">
                                            <i class="bi bi-calendar2-check me-2"></i>Appointment Information
                                        </h6>
                                        <div class="row g-1 align-items-center mb-1">
                                            <div class="col-2 text-muted small fw-semibold">Date &amp; Time</div>
                                            <div class="col-5 fw-semibold">{{
                                                formatDateTime(selectedTreatmentDetails.appointment_datetime) }}</div>
                                        </div>
                                        <div class="row g-1 align-items-center mb-1">
                                            <div class="col-2 text-muted small fw-semibold">Doctor</div>
                                            <div class="col-5 fw-semibold">Dr. {{ selectedTreatmentDetails.doctor_name
                                            }}</div>
                                        </div>
                                        <div class="row g-1 align-items-center mb-1">
                                            <div class="col-2 text-muted small fw-semibold">Specialization</div>
                                            <div class="col-5 fw-semibold">{{
                                                selectedTreatmentDetails.doctor_specialization }}</div>
                                        </div>
                                        <div class="row g-1 align-items-center">
                                            <div class="col-2 text-muted small fw-semibold">Status</div>
                                            <div class="col-5">
                                                <span
                                                    :class="['badge', getStatusBadgeClass(selectedTreatmentDetails.status)]">
                                                    {{ selectedTreatmentDetails.status }}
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

                                        <div v-if="selectedTreatmentDetails.treatment">
                                            <div class="mb-3">
                                                <label class="text-muted small fw-semibold">
                                                    <i class="bi bi-clipboard2-pulse text-success me-1"></i>Diagnosis
                                                </label>
                                                <p class="mb-0 fw-semibold">
                                                    {{ selectedTreatmentDetails.treatment.diagnosis || '—' }}
                                                </p>
                                            </div>
                                            <hr class="my-2">
                                            <div class="mb-3">
                                                <label class="text-muted small fw-semibold">
                                                    <i class="bi bi-capsule text-success me-1"></i>Prescribed Medicines
                                                </label>
                                                <p class="mb-0 fw-semibold">
                                                    {{ selectedTreatmentDetails.treatment.prescription || '—' }}
                                                </p>
                                            </div>
                                            <hr class="my-2">
                                            <div>
                                                <label class="text-muted small fw-semibold">
                                                    <i class="bi bi-journal-text text-success me-1"></i>Treatment Notes
                                                </label>
                                                <p class="mb-0 fw-semibold">
                                                    {{ selectedTreatmentDetails.treatment.notes || '—' }}
                                                </p>
                                            </div>
                                        </div>
                                        <div v-else class="text-muted">
                                            <i class="bi bi-info-circle me-1"></i>No treatment details recorded.
                                        </div>
                                    </div>
                                </div>

                            </div>
                        </div>
                        <div class="modal-footer border-0 px-4 pb-4">
                            <button type="button" class="btn btn-outline-secondary"
                                @click="showTreatmentDetailsModal = false">
                                <i class="bi bi-x-circle me-1"></i>Close
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Reschedule Modal -->
            <div v-if="showRescheduleModal" class="modal d-block" tabindex="-1"
                style="background-color: rgba(0,0,0,0.5)">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Reschedule Appointment</h5>
                            <button type="button" class="btn-close" @click="showRescheduleModal = false"></button>
                        </div>
                        <div class="modal-body">

                            <!-- STEP 1: Pick Date + Shift -->
                            <div v-if="rescheduleStep === 1">
                                <label class="form-label fw-semibold mb-3">
                                    <i class="bi bi-calendar-check"></i> Step 1: Select a Date &amp; Shift
                                </label>

                                <div v-if="rescheduleAvailableDates.length > 0" class="row g-2">
                                    <div v-for="entry in rescheduleAvailableDates" :key="entry.id"
                                        class="col-6 col-md-4">
                                        <button @click="selectRescheduleDateShift(entry)"
                                            class="btn btn-outline-primary w-100 py-3 text-start">
                                            <div class="fw-bold">
                                                <i
                                                    :class="['bi me-1', entry.shift === 'morning' ? 'bi-sunrise text-warning' : 'bi-moon-stars text-primary']"></i>
                                                {{ new Date(entry.date + 'T00:00:00').toLocaleDateString('en-IN', {
                                                    weekday: 'short', day: '2-digit', month: 'short'
                                                }) }}
                                            </div>
                                            <small class="text-muted">
                                                {{ entry.shift === 'morning' ? 'Morning (9 AM – 1 PM)' :
                                                    'Evening (6 PM – 9 PM) ' }}
                                            </small>
                                        </button>
                                    </div>
                                </div>

                                <div v-else class="alert alert-warning d-flex align-items-center" role="alert">
                                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                                    <div>No available dates for rescheduling.</div>
                                </div>
                            </div>

                            <!-- STEP 2: Pick Time Slot -->
                            <div v-if="rescheduleStep === 2">
                                <div class="d-flex align-items-center gap-3 mb-3">
                                    <button
                                        @click="rescheduleStep = 1; rescheduleAvailableSlots = []; rescheduleDateTime = ''"
                                        class="btn btn-sm btn-outline-secondary">
                                        <i class="bi bi-arrow-left"></i> Back
                                    </button>
                                    <label class="form-label fw-semibold mb-0">
                                        <i class="bi bi-clock"></i> Step 2: Select New Time Slot
                                        <span class="text-muted ms-2 small" v-if="rescheduleSelectedDateShift">
                                            ({{ new Date(rescheduleSelectedDateShift.date +
                                                'T00:00:00').toLocaleDateString('en-IN', {
                                                    weekday: 'long', day: '2-digit',
                                                    month: 'short'
                                                }) }}
                                            — {{ rescheduleSelectedDateShift.shift === 'morning' ? 'Morning' : 'Evening'
                                            }})
                                        </span>
                                    </label>
                                </div>

                                <div v-if="rescheduleAvailableSlots.length > 0" class="row g-2">
                                    <div v-for="(slot, idx) in rescheduleAvailableSlots" :key="idx"
                                        class="col-6 col-md-3">
                                        <input type="radio" class="btn-check" :id="`reschedule-slot-${idx}`"
                                            :value="slot.datetime" v-model="rescheduleDateTime" name="reschedule_slot">
                                        <label
                                            class="btn btn-outline-success w-100 d-flex align-items-center justify-content-center"
                                            :for="`reschedule-slot-${idx}`" style="transition: all 0.2s ease;">
                                            <i class="bi bi-clock me-2"></i>
                                            <span class="fw-semibold">{{ formatTimeSlot(slot.time_slot) }}</span>
                                        </label>
                                    </div>
                                </div>

                                <div v-else class="alert alert-warning d-flex align-items-center" role="alert">
                                    <i class="bi bi-exclamation-triangle-fill me-2"></i>
                                    <div>No available time slots for this date and shift. Go back and choose another.
                                    </div>
                                </div>
                            </div>

                        </div>
                        <div class="modal-footer">
                            <button type="button" class="btn btn-secondary" @click="showRescheduleModal = false">
                                Cancel
                            </button>
                            <button type="button" class="btn btn-primary" @click="handleRescheduleAppointment"
                                :disabled="!rescheduleDateTime">
                                <i class="bi bi-check-circle me-1"></i> Confirm Reschedule
                            </button>
                        </div>
                    </div>
                </div>
            </div>

        </div>

        <!-- Footer -->
        <DashboardFooter />
    </div>
</template>
