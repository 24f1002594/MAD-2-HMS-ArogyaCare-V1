<script setup>
import { ref, onMounted, computed } from "vue";
import { useRouter } from "vue-router";
import { useUserStore } from "@/stores/user.js";
import DashboardNavbar from "@/components/DashboardNavbar.vue";
import DashboardFooter from "@/components/DashboardFooter.vue";

const router = useRouter();
const userStore = useUserStore();

const activeSection = ref("doctors");

// Search states for doctors
const doctorSearchInput = ref("");
const doctorSpecializationFilter = ref("");
const searchedDoctors = ref(null);
const isSearchingDoctors = ref(false);

// Search states for patients
const patientSearchInput = ref("");
const patientContactFilter = ref("");
const searchedPatients = ref(null);
const isSearchingPatients = ref(false);

const filterDoctor = computed(() => {
  const doctors = searchedDoctors.value !== null ? searchedDoctors.value : userStore.dashboardStats.doctors;
  if (!doctors || doctors.length === 0) return [];
  return doctors;
});

const filterPatient = computed(() => {
  const patients = searchedPatients.value !== null ? searchedPatients.value : userStore.dashboardStats.patients;
  if (!patients || patients.length === 0) return [];
  return patients;
});

// Search doctors function
async function searchDoctors() {
  if (!doctorSearchInput.value.trim() && !doctorSpecializationFilter.value) {
    searchedDoctors.value = null;
    return;
  }

  isSearchingDoctors.value = true;
  try {
    const filters = {
      search: doctorSearchInput.value,
      specialization: doctorSpecializationFilter.value
    };
    const results = await userStore.searchAdminDoctors(filters);
    searchedDoctors.value = results;
  } catch (error) {
    console.error("Error searching doctors:", error);
    alert("Failed to search doctors. Please try again.");
  } finally {
    isSearchingDoctors.value = false;
  }
}

// Search patients function
async function searchPatients() {
  if (!patientSearchInput.value.trim() && !patientContactFilter.value.trim()) {
    searchedPatients.value = null;
    return;
  }

  isSearchingPatients.value = true;
  try {
    const filters = {
      search: patientSearchInput.value,
      contact: patientContactFilter.value
    };
    const results = await userStore.searchAdminPatients(filters);
    searchedPatients.value = results;
  } catch (error) {
    console.error("Error searching patients:", error);
    alert("Failed to search patients. Please try again.");
  } finally {
    isSearchingPatients.value = false;
  }
}

// Clear search functions
function clearDoctorSearch() {
  doctorSearchInput.value = "";
  doctorSpecializationFilter.value = "";
  searchedDoctors.value = null;
}

function clearPatientSearch() {
  patientSearchInput.value = "";
  patientContactFilter.value = "";
  searchedPatients.value = null;
}

// Appointment management states
const appointmentFilter = ref("upcoming");
const appointments = ref([]);
const isLoadingAppointments = ref(false);

// Fetch appointments
async function loadAppointments() {
  isLoadingAppointments.value = true;
  try {
    const data = await userStore.fetchAdminAppointments({ filter: appointmentFilter.value });
    appointments.value = data;
  } catch (error) {
    console.error("Error loading appointments:", error);
    alert("Failed to load appointments. Please try again.");
  } finally {
    isLoadingAppointments.value = false;
  }
}

// Treatment view modal state
const showTreatmentViewModal = ref(false);
const selectedAppointmentView = ref(null);

// Patient history modal state
const showHistoryModal = ref(false);
const patientHistory = ref(null);

// View appointment details
function viewAppointmentDetails(appointment) {
  selectedAppointmentView.value = appointment;
  showTreatmentViewModal.value = true;
}

// View patient history
async function viewPatientHistory(patientId) {
  try {
    const data = await userStore.fetchAdminPatientHistory(patientId);
    patientHistory.value = data;
    showHistoryModal.value = true;
  } catch (error) {
    alert(`Error loading patient history: ${error.message}`);
  }
}

// Complete appointment
async function completeAppointment(appointmentId) {
  if (!confirm("Mark this appointment as completed?")) {
    return;
  }

  try {
    const data = await userStore.updateAdminAppointmentStatus(appointmentId, 'completed');
    alert(data.message);
    await loadAppointments(); // Refresh the list
  } catch (error) {
    console.error("Error completing appointment:", error);
    alert(`Failed to complete appointment: ${error.message}`);
  }
}

// Cancel appointment
async function cancelAppointment(appointmentId) {
  if (!confirm("Are you sure you want to cancel this appointment?")) {
    return;
  }

  try {
    const data = await userStore.cancelAdminAppointment(appointmentId);
    alert(data.message);
    await loadAppointments(); // Refresh the list
  } catch (error) {
    console.error("Error cancelling appointment:", error);
    alert(`Failed to cancel appointment: ${error.message}`);
  }
}

// Load dashboard data on mount
onMounted(async () => {
  try {
    await userStore.fetchAdminDashboardStats();
    await loadAppointments();
  } catch (error) {
    console.error("Failed to fetch admin dashboard data:", error);
    alert("Failed to load dashboard data. Please try again.");
  }
});

// Action handlers using Pinia store methods
async function handleBlacklistDoctor(doctorId) {
  if (
    !confirm(
      "Are you sure you want to blacklist this doctor? \n \n 1) No future appointments can be booked and current appointments will be still be active. \n\n 2) The doctor dashboard will be disabled."
    )
  ) {
    return;
  }

  try {
    const data = await userStore.blacklistDoctor(doctorId);
    alert(data.message);
  } catch (error) {
    alert(`Failed to blacklist doctor : ${error.message}`);
    console.error("Failed to blacklist doctor:", error);
  }
}

async function handleRestoreDoctor(doctorId) {
  if (!confirm("Are you sure you want to restore this doctor's access?")) {
    return;
  }

  try {
    const data = await userStore.restoreDoctor(doctorId);
    alert(data.message);
  } catch (error) {
    alert(`Failed to restore doctor : ${error.message}`);
    console.error("Failed to restore doctor:", error);
  }
}

async function handleDeleteDoctor(doctorId) {
  if (
    !confirm(
      "Are you sure you want to delete this doctor? Their future appointments will be cancelled."
    )
  ) {
    return;
  }

  try {
    const data = await userStore.deleteDoctor(doctorId);
    alert(data.message);
  } catch (error) {
    alert(`Failed to delete doctor : ${error.message}`);
    console.error("Failed to delete doctor:", error);
  }
}

async function handleBlacklistPatient(patientId) {
  if (
    !confirm(
      "Are you sure you want to blacklist this patient? \n \n 1) No future appointments can be booked. \n 2) The patient dashboard will be disabled."
    )
  ) {
    return;
  }

  try {
    const data = await userStore.blacklistPatient(patientId);
    alert(data.message);
  } catch (error) {
    alert(`Failed to blacklist patient : ${error.message}`);
    console.error("Failed to blacklist patient:", error);
  }
}

async function handleRestorePatient(patientId) {
  if (!confirm("Are you sure you want to restore this patient's access?")) {
    return;
  }

  try {
    const data = await userStore.restorePatient(patientId);
    alert(data.message);
  } catch (error) {
    alert(`Error: ${error.message}`);
  }
}

async function handleDeletePatient(patientId) {
  if (
    !confirm(
      "Are you sure you want to delete this patient? Their future appointments will be cancelled."
    )
  ) {
    return;
  }

  try {
    const data = await userStore.deletePatient(patientId);
    alert(data.message);
  } catch (error) {
    alert(`Error: ${error.message}`);
  }
}

const handleLogout = () => {
  userStore.logout();
  router.push("/hms/login");
};

// ── Add Doctor Modal ────────────────────────────────────────────────────────
const showAddDoctorModal = ref(false);
const addDoctorLoading = ref(false);
const addDoctorError = ref('');
const addDoctorForm = ref({
  name: '', age: '', gender: '', specialization: '', experience: '',
  qualification: '', consultation_fee: '', description: '', contact: '',
  email: '', registration_no: ''
});

function openAddDoctorModal() {
  addDoctorForm.value = {
    name: '', age: '', gender: '', specialization: '', experience: '',
    qualification: '', consultation_fee: '', description: '', contact: '',
    email: '', registration_no: ''
  };
  addDoctorError.value = '';
  showAddDoctorModal.value = true;
}

async function addDoctor() {
  addDoctorError.value = '';
  if (!addDoctorForm.value.name || !addDoctorForm.value.age || !addDoctorForm.value.gender ||
    !addDoctorForm.value.specialization || !addDoctorForm.value.qualification ||
    !addDoctorForm.value.contact || !addDoctorForm.value.email || !addDoctorForm.value.registration_no) {
    addDoctorError.value = 'Please fill in all required fields.';
    return;
  }
  addDoctorLoading.value = true;
  const doctorData = {
    name: addDoctorForm.value.name,
    age: parseInt(addDoctorForm.value.age),
    gender: addDoctorForm.value.gender,
    specialization: addDoctorForm.value.specialization,
    experience: parseInt(addDoctorForm.value.experience) || 0,
    qualification: addDoctorForm.value.qualification,
    consultation_fee: parseFloat(addDoctorForm.value.consultation_fee) || 0,
    description: addDoctorForm.value.description,
    contact: addDoctorForm.value.contact,
    email: addDoctorForm.value.email,
    registration_no: addDoctorForm.value.registration_no
  };
  try {
    await userStore.addDoctor(doctorData);
    showAddDoctorModal.value = false;
    await userStore.fetchAdminDashboardStats();
    alert('Doctor registered successfully.');
  } catch (err) {
    // Real API error (4xx/5xx) — show the backend message
    addDoctorError.value = err.message || 'Failed to add doctor.';
    alert(`Error: ${addDoctorError.value}`);
  } finally {
    addDoctorLoading.value = false;
  }
}

// ── Edit Doctor Modal ────────────────────────────────────────────────────────
const showEditDoctorModal = ref(false);
const selectedDoctor = ref(null);
const editDoctorForm = ref({});

function openEditDoctorModal(doctor) {
  selectedDoctor.value = doctor;
  editDoctorForm.value = {
    name: doctor.name || '',
    age: doctor.age || '',
    gender: doctor.gender || '',
    specialization: doctor.specialization || '',
    experience: doctor.experience || '',
    qualification: doctor.qualification || '',
    consultation_fee: doctor.consultation_fee || '',
    description: doctor.description || '',
    contact: doctor.contact || '',
    email: doctor.email || '',
    registration_no: doctor.registration_no || ''
  };
  showEditDoctorModal.value = true;
}

async function submitEditDoctor() {
  const doctorData = {
    name: editDoctorForm.value.name,
    age: parseInt(editDoctorForm.value.age),
    gender: editDoctorForm.value.gender,
    specialization: editDoctorForm.value.specialization,
    experience: parseInt(editDoctorForm.value.experience) || 0,
    qualification: editDoctorForm.value.qualification,
    consultation_fee: parseFloat(editDoctorForm.value.consultation_fee) || 0,
    description: editDoctorForm.value.description,
    contact: editDoctorForm.value.contact,
    email: editDoctorForm.value.email,
    registration_no: editDoctorForm.value.registration_no
  };
  try {
    await userStore.updateDoctor(selectedDoctor.value.id, doctorData);
    alert('Doctor updated successfully!');
    showEditDoctorModal.value = false;
    await userStore.fetchAdminDashboardStats();
  } catch (error) {
    alert(`Error: ${error.message}`);
  }
}

async function handleDoctorUpdated() {
  showEditDoctorModal.value = false;
  try {
    await userStore.fetchAdminDashboardStats();
  } catch (error) {
    console.error('Failed to refresh after doctor update:', error);
  }
}

// ── Edit Patient Modal ───────────────────────────────────────────────────────
const showEditPatientModal = ref(false);
const selectedPatient = ref(null);
const editPatientForm = ref({});

function openEditPatientModal(patient) {
  selectedPatient.value = patient;
  editPatientForm.value = {
    name: patient.name || '',
    age: patient.age || '',
    gender: patient.gender || '',
    contact: patient.contact || '',
    email: patient.email || '',
    username: patient.username || '',
    password: ''
  };
  showEditPatientModal.value = true;
}

async function submitEditPatient() {
  const patientData = {
    name: editPatientForm.value.name,
    age: parseInt(editPatientForm.value.age),
    gender: editPatientForm.value.gender,
    contact: editPatientForm.value.contact,
    email: editPatientForm.value.email,
    username: editPatientForm.value.username,
    password: editPatientForm.value.password
  };
  try {
    await userStore.updatePatient(selectedPatient.value.id, patientData);
    alert('Patient updated successfully!');
    showEditPatientModal.value = false;
    await userStore.fetchAdminDashboardStats();
  } catch (error) {
    alert(`Error: ${error.message}`);
  }
}

async function handlePatientUpdated() {
  showEditPatientModal.value = false;
  try {
    await userStore.fetchAdminDashboardStats();
  } catch (error) {
    console.error('Failed to refresh after patient update:', error);
  }
}
</script>

<template>
  <div>
    <!-- Navbar -->
    <DashboardNavbar navbarId="adminNavbar" />

    <div class="container-fluid">

      <!-- Loading Spinner -->
      <div v-if="userStore.loading" class="text-center my-5">
        <div class="spinner-border text-primary" role="status">
          <span class="visually-hidden">Loading...</span>
        </div>
        <p class="mt-2">Loading dashboard data...</p>
      </div>

      <!-- Dashboard Content -->
      <div v-else>

        <!-- Welcome Banner -->
        <div class="mb-3 p-4">
          <h3 class="fw-bold mb-1">
            Welcome back, {{ userStore.user?.username || 'Admin' }}!
          </h3>
          <p class="text-dark p-2 mb-0">
            Oversee hospital operations, manage doctors, patients, and keep appointments running smoothly — all from
            one powerful dashboard.
          </p>
        </div>

        <!-- Stats Cards -->
        <div class="row g-4 mb-4">
          <div class="col-6 col-md-3">
            <div class="card bg-success text-white border-0 shadow rounded-4">
              <div class="card-body p-4">
                <div class="d-flex align-items-center gap-3">
                  <div>
                    <i class="bi bi-person-check" style="font-size: 2.5rem;"></i>
                  </div>
                  <div>
                    <h6 class="card-title mb-1" style="font-size: 1rem;">Total Doctors</h6>
                    <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                      userStore.dashboardStats.doctors_count }}
                    </h2>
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
                      userStore.dashboardStats.patients_count
                      }}</h2>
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
                    <i class="bi bi-calendar2-check" style="font-size: 2.5rem;"></i>
                  </div>
                  <div>
                    <h6 class="card-title mb-1" style="font-size: 1rem;">Total Appointments</h6>
                    <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                      userStore.dashboardStats.total_appointments }}</h2>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <div class="col-6 col-md-3">
            <div class="card bg-warning text-white border-0 shadow rounded-4">
              <div class="card-body p-4">
                <div class="d-flex align-items-center gap-3">
                  <div>
                    <i class="bi bi-person-check-fill" style="font-size: 2.5rem;"></i>
                  </div>
                  <div>
                    <h6 class="card-title mb-1" style="font-size: 1rem;">Active Doctors</h6>
                    <h2 class="card-text fw-bold mb-0" style="font-size: 2rem;">{{
                      userStore.dashboardStats.active_doctors_count }}</h2>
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
              <button @click="openAddDoctorModal" class="btn btn-outline-success rounded-3 p-2 m-2">
                <i class="bi bi-person-plus-fill me-1"></i> Add Doctor
              </button>
            </div>
          </div>
        </div>

        <!-- Section Navigation -->
        <ul class="nav nav-tabs bg-white rounded-4 mb-4">
          <li class="nav-item">
            <a class="nav-link" :class="activeSection === 'doctors' ? 'active fw-semibold' : 'text-muted'" href="#"
              @click.prevent="activeSection = 'doctors'">
              <i class="bi bi-person-check"></i> Doctors
            </a>
          </li>
          <li class="nav-item">
            <a class="nav-link" :class="activeSection === 'patients' ? 'active fw-semibold' : 'text-muted'" href="#"
              @click.prevent="activeSection = 'patients'">
              <i class="bi bi-people me-1"></i> Patients
            </a>
          </li>
          <li class="nav-item">
            <a class="nav-link" :class="activeSection === 'appointments' ? 'active fw-semibold' : 'text-muted'" href="#"
              @click.prevent="activeSection = 'appointments'">
              <i class="bi bi-calendar2-event me-1"></i> Appointments
            </a>
          </li>
        </ul>

        <!-- Doctors Table -->
        <div v-if="activeSection === 'doctors'" class="card border-0 shadow mb-4">
          <div class="card-header bg-primary text-white border-0 p-3">
            <h5 class="m-0 fw-bold">
              <i class="bi bi-person-check text-light"></i> Registered Doctors
            </h5>
          </div>
          <div class="card-body p-3">
            <!-- Doctor Search Section -->
            <div class="card shadow-sm border-0 mb-4 rounded-4">
              <div class="card-body p-3">

                <div class=" mb-3">
                  <h6 class="fw-semibold mb-0">
                    <i class="bi bi-search me-2 text-primary"></i>
                    Search Doctors
                  </h6>
                </div>

                <div class="row mx-3 align-items-end">

                  <div class="col-md-3">
                    <label class="form-label small text-muted mb-1">Doctor Name</label>
                    <input type="text" class="form-control form-control-sm" placeholder="Enter doctor name..."
                      v-model="doctorSearchInput" @keyup.enter="searchDoctors" />
                  </div>

                  <div class="col-md-3">
                    <label class="form-label small text-muted mb-1">Specialization</label>
                    <input type="text" class="form-control form-control-sm" placeholder="Enter specialization..."
                      v-model="doctorSpecializationFilter" @keyup.enter="searchDoctors" />
                  </div>

                  <div class="col-md-2 d-flex gap-2">
                    <button @click="searchDoctors" class="btn btn-primary btn-sm flex-fill"
                      :disabled="isSearchingDoctors">
                      <i class="bi bi-search me-1"></i> Search
                    </button>

                    <button v-if="searchedDoctors !== null" @click="clearDoctorSearch"
                      class="btn btn-outline-danger btn-sm flex-fill">
                      <i class="bi bi-x-lg"></i>
                    </button>
                  </div>

                </div>
              </div>
            </div>

            <div v-if="filterDoctor.length > 0">
              <div v-for="doctor in filterDoctor" :key="doctor.id" class="card border-0 shadow-sm mb-2">
                <div class="card-body py-2 px-3">
                  <div class="row align-items-center">
                    <div class="col-auto">
                      <div class="rounded-circle bg-light d-flex align-items-center justify-content-center"
                        style="width: 52px; height: 52px;">
                        <i class="bi bi-person-circle text-success" style="font-size: 1.5rem;"></i>
                      </div>
                    </div>
                    <div class="col">
                      <div class="d-flex align-items-center gap-2 mb-1">
                        <h5 class="mb-0 fw-bold">Dr. {{ doctor.name }}</h5>
                        <span v-if="doctor.status === 'blacklisted'"
                          class="badge border border-danger text-danger bg-danger bg-opacity-10"
                          style="font-size: 0.7rem;">
                          <i class="bi bi-exclamation-circle"></i> Blacklisted
                        </span>
                      </div>
                      <div class="row g-0 mb-1">
                        <div class="col-sm-3">
                          <small class="text-muted">Gender : </small>
                          <small><strong>{{ doctor.gender }}</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Specialization : </small>
                          <small><strong>{{ doctor.specialization }}</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Experience : </small>
                          <small><strong>{{ doctor.experience }}+ Years</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Fee : </small>
                          <small><strong>₹{{ doctor.consultation_fee }}</strong></small>
                        </div>
                      </div>
                      <div class="row g-0">
                        <div class="col-sm-3">
                          <small class="text-muted">Reg ID : </small>
                          <small><strong>{{ doctor.registration_no }}</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Qualification : </small>
                          <small><strong>{{ doctor.qualification }}</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Email : </small>
                          <small><strong>{{ doctor.email }}</strong></small>
                        </div>
                        <div class="col-sm-3">
                          <small class="text-muted">Contact : </small>
                          <small><strong>+91 {{ doctor.contact }}</strong></small>
                        </div>
                      </div>
                    </div>
                    <div class="col-auto text-end">
                      <button @click="openEditDoctorModal(doctor)" class="btn btn-outline-success btn-sm mx-1 mb-2">
                        <i class="bi bi-pencil"></i> Edit
                      </button>
                      <button v-if="doctor.status === 'active'" @click="handleBlacklistDoctor(doctor.id)"
                        class="btn btn-outline-warning btn-sm mx-1 mb-2">
                        <i class="bi bi-lock"></i> Blacklist
                      </button>
                      <button v-if="doctor.status === 'blacklisted'" @click="handleRestoreDoctor(doctor.id)"
                        class="btn btn-outline-primary btn-sm mx-1 mb-2">
                        <i class="bi bi-unlock"></i> Restore
                      </button>
                      <button @click="handleDeleteDoctor(doctor.id)" class="btn btn-outline-danger btn-sm mx-1 mb-2">
                        <i class="bi bi-trash"></i> Delete
                      </button>
                    </div>

                  </div>
                </div>
              </div>
            </div>
            <div v-else class="text-center p-5">
              <div style="font-size: 3rem; color: #d9d9d9; margin-bottom: 1rem;">
                <i class="bi bi-person-x"></i>
              </div>
              <p class="text-muted fw-semibold">No Doctors registered yet. Click "Add Doctor" to get started.</p>
            </div>
          </div>
        </div>

        <!-- Patients Table -->
        <div v-if="activeSection === 'patients'" class="card border-0 shadow mb-3">
          <div class="card-header bg-primary text-white border-0 p-3">
            <h5 class="m-0 fw-bold">
              <i class="bi bi-people text-whitej"></i> Registered Patients
            </h5>
          </div>
          <div class="card-body p-3">
            <!-- Patient Search Section -->
            <div class="card shadow-sm border-0 mb-4 rounded-4">
              <div class="card-body p-3">

                <h6 class="fw-semibold mb-3">
                  <i class="bi bi-search me-2 text-primary"></i>
                  Search Patients
                </h6>

                <div class="row g-3 mx-3 align-items-end">

                  <div class="col-md-3">
                    <label class="form-label small text-muted mb-1">Patient Name</label>
                    <input type="text" class="form-control form-control-sm" placeholder="Enter patient name..."
                      v-model="patientSearchInput" @keyup.enter="searchPatients" />
                  </div>

                  <div class="col-md-3">
                    <label class="form-label small text-muted mb-1">Contact</label>
                    <input type="text" class="form-control form-control-sm" placeholder="Enter contact number..."
                      v-model="patientContactFilter" @keyup.enter="searchPatients" />
                  </div>

                  <div class="col-md-2 d-flex gap-2">
                    <label class="form-label mb-1"></label><br>
                    <button @click="searchPatients" class="btn btn-primary btn-sm flex-fill"
                      :disabled="isSearchingPatients">
                      <i class="bi bi-search me-1"></i> Search
                    </button>

                    <button v-if="searchedPatients !== null" @click="clearPatientSearch"
                      class="btn btn-outline-danger btn-sm flex-fill">
                      <i class="bi bi-x-lg"></i>
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <div v-if="filterPatient.length > 0">
              <div v-for="patient in filterPatient" :key="patient.id" class="card border-0 shadow-sm mb-2">
                <div class="card-body py-2 px-3">
                  <div class="row align-items-center">
                    <div class="col-auto">
                      <div class="rounded-circle bg-light d-flex align-items-center justify-content-center"
                        style="width: 52px; height: 52px;">
                        <i class="bi bi-person-circle text-primary" style="font-size: 1.5rem;"></i>
                      </div>
                    </div>
                    <div class="col">
                      <div class="d-flex align-items-center gap-2 mb-1">
                        <h6 class="mb-0 fw-bold">{{ patient.name }}
                          <span v-if="patient.status === 'blacklisted'" class="badge border border-danger text-danger bg-danger bg-opacity-10 ms-2">
                            <i class="bi bi-exclamation-circle"></i> Blacklisted
                          </span>
                        </h6>
                      </div>
                      <div class="row g-1">
                        <div class="col-md-2">
                          <small class="text-muted">Gender : </small>
                          <small><strong>{{ patient.gender }}</strong></small>
                        </div>
                        <div class="col-md-2">
                          <small class="text-muted">Age : </small>
                          <small><strong>{{ patient.age }} yrs</strong></small>
                        </div>
                        <div class="col-md-4">
                          <small class="text-muted">Email : </small>
                          <small><strong>{{ patient.email }}</strong></small>
                        </div>
                        <div class="col-md-4">
                          <small class="text-muted">Contact : </small>
                          <small><strong>+91{{ patient.contact }}</strong></small>
                        </div>
                      </div>
                    </div>
                    <div class="col-md-4">
                      <div class="d-flex gap-2 flex-wrap">

                        <button @click="openEditPatientModal(patient)" class="btn btn-outline-success btn-sm">
                          <i class="bi bi-pencil"></i> Edit
                        </button>

                        <button v-if="patient.status === 'active'" @click="handleBlacklistPatient(patient.id)"
                          class="btn btn-outline-warning btn-sm">
                          <i class="bi bi-lock"></i> Blacklist
                        </button>

                        <button v-if="patient.status === 'blacklisted'" @click="handleRestorePatient(patient.id)"
                          class="btn btn-outline-primary btn-sm">
                          <i class="bi bi-unlock"></i> Restore
                        </button>

                        <button @click="handleDeletePatient(patient.id)" class="btn btn-outline-danger btn-sm">
                          <i class="bi bi-trash"></i> Delete
                        </button>

                        <button @click="viewPatientHistory(patient.id)" class="btn btn-outline-dark btn-sm">
                          <i class="bi bi-clock-history"></i> View History
                        </button>

                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="text-center p-5">
              <div style="font-size: 3rem; color: #d9d9d9; margin-bottom: 1rem;">
                <i class="bi bi-person-x"></i>
              </div>
              <p class="text-muted fw-semibold">No Patients registered yet.</p>
            </div>
          </div>
        </div>

        <!-- Appointments Management Section -->
        <div v-if="activeSection === 'appointments'" class="card border-0 shadow mb-3">
          <div class="card-header bg-primary text-white border-0 p-3">
            <h5 class="m-0 fw-bold">
              <i class="bi bi-calendar2-event text-white"></i> Appointments Management
            </h5>
          </div>
          <div class="card-body p-4">
            <!-- Appointment Filters -->
            <div class="row g-3 mb-4 align-items-end">
              <div class="col-md-2">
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
                <button @click="loadAppointments" class="btn btn-primary w-100" :disabled="isLoadingAppointments">
                  <i class="bi bi-search me-1"></i>
                  {{ isLoadingAppointments ? 'Searching...' : 'Search' }}
                </button>
              </div>
            </div>

            <!-- Appointments Table -->
            <div v-if="isLoadingAppointments" class="text-center py-5">
              <div class="spinner-border text-primary" role="status">
                <span class="visually-hidden">Loading appointments...</span>
              </div>
            </div>

            <div v-else-if="appointments.length > 0" class="table-responsive">
              <table class="table table-hover mb-0">
                <thead class="table-light fw-semibold">
                  <tr>
                    <th class="border-0">Sr No.</th>
                    <th class="border-0">Patient Name</th>
                    <th class="border-0">Doctor Name</th>
                    <th class="border-0">Department</th>
                    <th class="border-0">Date & Time</th>
                    <th class="border-0">Type</th>
                    <th class="border-0">Status</th>
                    <th class="border-0 text-center">Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(appointment, index) in appointments" :key="appointment.id"
                    style="border-top: 1px solid #e7e7e7;">
                    <td class="border-0 py-3">{{ index + 1 }}</td>
                    <td class="border-0 py-3">
                      <strong>{{ appointment.patient_name || 'N/A' }}</strong>
                    </td>
                    <td class="border-0 py-3">
                      {{ appointment.doctor_name || 'N/A' }}
                    </td>
                    <td class="border-0 py-3">
                      <span class="badge border border-primary text-primary small">{{ appointment.department || 'N/A' }}</span>
                    </td>
                    <td class="border-0 py-3">
                      <small class="text-muted d-block">{{ appointment.date }}</small>
                      <strong>{{ appointment.time }}</strong>
                    </td>
                    <td class="border-0 py-3">
                      <small>{{ appointment.visit_type || '-' }}</small>
                    </td>
                    <td class="border-0 py-3">
                      <span :class="[
                        'badge small',
                        appointment.status === 'scheduled' ? 'border border-primary text-primary' :
                          appointment.status === 'completed' ? 'border border-success text-success' :
                            appointment.status === 'cancelled' ? 'border border-danger text-danger' : 'border border-secondary text-secondary'
                      ]">
                        {{ appointment.status }}
                      </span>
                    </td>
                    <td class="border-0 py-3 text-center">
                      <div class="d-flex justify-content-center gap-2">

                        <button class="btn btn-outline-warning btn-sm" @click="viewAppointmentDetails(appointment)"
                          title="View Details">
                          <i class="bi bi-eye"></i><span> View</span>
                        </button>

                        <button v-if="appointment.status !== 'completed' && appointment.status !== 'cancelled'"
                          class="btn btn-outline-success btn-sm" @click="completeAppointment(appointment.id)"
                          title="Mark as Completed">
                          <i class="bi bi-check-circle"></i><span> Complete</span>
                        </button>

                        <button v-if="appointment.status !== 'cancelled' && appointment.status !== 'completed'" class="btn btn-outline-danger btn-sm"
                          @click="cancelAppointment(appointment.id)" title="Cancel Appointment">
                          <i class="bi bi-x-circle"></i><span> Cancel</span>
                        </button>

                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div v-else class="text-center p-5">
              <div style="font-size: 3rem; color: #d9d9d9; margin-bottom: 1rem;">
                <i class="bi bi-calendar-x"></i>
              </div>
              <p class="text-muted fw-semibold">
                No appointments found for the selected filter.
              </p>
            </div>
          </div>
        </div>

      </div>

      <!-- ── Add Doctor Modal ──────────────────────────────────────────────── -->
      <div v-if="showAddDoctorModal" class="modal d-block" tabindex="-1"
        style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
        @click.self="showAddDoctorModal = false">
        <div class="modal-dialog modal-lg modal-dialog-scrollable">
          <div class="modal-content">
            <div class="modal-header bg-primary">
              <h5 class="modal-title fw-bold text-white">
                <i class="bi bi-person-plus-fill me-2"></i>Add New Doctor
              </h5>
              <button type="button" class="btn-close btn-close-white" @click="showAddDoctorModal = false"></button>
            </div>
            <div class="modal-body p-4">
              <div v-if="addDoctorError" class="alert alert-danger">{{ addDoctorError }}</div>
              <form id="addDoctorForm" @submit.prevent="addDoctor">
                <div class="row">
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Full Name <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="addDoctorForm.name" placeholder="Enter full name"
                        required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Specialization / Department <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="addDoctorForm.specialization"
                        placeholder="e.g. Cardiology" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Qualification <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="addDoctorForm.qualification"
                        placeholder="e.g. MBBS, MD" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Experience (years)</label>
                      <input type="number" class="form-control" v-model="addDoctorForm.experience"
                        placeholder="Years of experience" min="0" />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Consultation Fee</label>
                      <div class="input-group">
                        <span class="input-group-text">₹</span>
                        <input type="number" step="0.01" class="form-control" v-model="addDoctorForm.consultation_fee"
                          placeholder="0.00" min="0" />
                      </div>
                    </div>
                  </div>
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Gender <span class="text-danger">*</span></label>
                      <select class="form-select" v-model="addDoctorForm.gender" required>
                        <option value="" disabled>Select Gender</option>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Age <span class="text-danger">*</span></label>
                      <input type="number" class="form-control" v-model="addDoctorForm.age" placeholder="Minimum 18"
                        min="18" max="100" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Contact <span class="text-danger">*</span></label>
                      <input type="tel" class="form-control" v-model="addDoctorForm.contact"
                        placeholder="10-digit number" pattern="[0-9]{10}" maxlength="10" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Email Address <span class="text-danger">*</span></label>
                      <input type="email" class="form-control" v-model="addDoctorForm.email"
                        placeholder="doctor@example.com" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Registration No <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="addDoctorForm.registration_no" maxlength="10"
                        required />
                    </div>
                  </div>
                  <div class="col-md-12">
                    <div class="mb-3">
                      <label class="form-label">Description</label>
                      <textarea class="form-control" rows="3" v-model="addDoctorForm.description"
                        placeholder="Brief description about the doctor"></textarea>
                    </div>
                  </div>
                </div>
              </form>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-outline-danger" @click="showAddDoctorModal = false">
                <i class="bi bi-x-circle me-1"></i> Cancel
              </button>
              <button type="submit" form="addDoctorForm" class="btn btn-outline-success" :disabled="addDoctorLoading">
                <i class="bi bi-person-plus me-1"></i> {{ addDoctorLoading ? 'Saving...' : 'Add Doctor' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- ── Edit Doctor Modal ─────────────────────────────────────────────── -->
      <div v-if="showEditDoctorModal && selectedDoctor" class="modal d-block" tabindex="-1"
        style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
        @click.self="showEditDoctorModal = false">
        <div class="modal-dialog modal-lg modal-dialog-scrollable">
          <div class="modal-content">
            <div class="modal-header bg-success text-white">
              <h5 class="modal-title fw-bold">
                <i class="bi bi-pencil-square me-2"></i>Edit Doctor
              </h5>
              <button type="button" class="btn-close btn-close-white" @click="showEditDoctorModal = false"></button>
            </div>
            <div class="modal-body p-4">
              <form id="editDoctorForm" @submit.prevent="submitEditDoctor">
                <div class="row">
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Full Name <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="editDoctorForm.name" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Specialization / Department <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="editDoctorForm.specialization" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Qualification <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="editDoctorForm.qualification" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Experience (years)</label>
                      <input type="number" class="form-control" v-model="editDoctorForm.experience" />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Consultation Fee</label>
                      <div class="input-group">
                        <span class="input-group-text">₹</span>
                        <input type="number" step="0.01" class="form-control"
                          v-model="editDoctorForm.consultation_fee" />
                      </div>
                    </div>
                  </div>
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Gender <span class="text-danger">*</span></label>
                      <select class="form-select" v-model="editDoctorForm.gender" required>
                        <option value="" disabled>Select Gender</option>
                        <option value="Male">Male</option>
                        <option value="Female">Female</option>
                        <option value="Other">Other</option>
                      </select>
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Age <span class="text-danger">*</span></label>
                      <input type="number" class="form-control" min="18" max="100" v-model="editDoctorForm.age"
                        required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Contact <span class="text-danger">*</span></label>
                      <input type="tel" class="form-control" pattern="[0-9]{10}" maxlength="10"
                        v-model="editDoctorForm.contact" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Email Address <span class="text-danger">*</span></label>
                      <input type="email" class="form-control" v-model="editDoctorForm.email" required />
                    </div>
                    <div class="mb-3">
                      <label class="form-label">Registration No <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" maxlength="10" v-model="editDoctorForm.registration_no"
                        required />
                    </div>
                  </div>
                  <div class="col-md-12">
                    <div class="mb-3">
                      <label class="form-label">Description</label>
                      <textarea class="form-control" rows="3" v-model="editDoctorForm.description"
                        placeholder="Brief description about the doctor"></textarea>
                    </div>
                  </div>
                </div>
              </form>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-outline-danger" @click="showEditDoctorModal = false">
                <i class="bi bi-x-circle me-1"></i> Cancel
              </button>
              <button type="submit" form="editDoctorForm" class="btn btn-outline-success">
                <i class="bi bi-check-circle me-1"></i> Update Doctor
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- ── Edit Patient Modal ────────────────────────────────────────────── -->
      <div v-if="showEditPatientModal && selectedPatient" class="modal d-block" tabindex="-1"
        style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
        @click.self="showEditPatientModal = false">
        <div class="modal-dialog modal-dialog-scrollable">
          <div class="modal-content">
            <div class="modal-header bg-primary text-white">
              <h5 class="modal-title fw-bold">
                <i class="bi bi-pencil-square me-2"></i>Edit Patient
              </h5>
              <button type="button" class="btn-close btn-close-white" @click="showEditPatientModal = false"></button>
            </div>
            <div class="modal-body p-4">
              <form id="editPatientForm" @submit.prevent="submitEditPatient">
                <div class="row">
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Full Name <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="editPatientForm.name" readonly required />
                    </div>
                  </div>
                  <div class="col-md-6">
                    <div class="mb-3">
                      <label class="form-label">Username <span class="text-danger">*</span></label>
                      <input type="text" class="form-control" v-model="editPatientForm.username" required />
                    </div>
                  </div>
                </div>
                <div class="mb-3">
                  <label class="form-label">Email Address <span class="text-danger">*</span></label>
                  <input type="email" class="form-control" v-model="editPatientForm.email" required />
                </div>
                <div class="row">
                  <div class="col-md-6 mb-3">
                    <label class="form-label">Age <span class="text-danger">*</span></label>
                    <input type="number" class="form-control" v-model="editPatientForm.age" min="1" max="120"
                      required />
                  </div>
                  <div class="col-md-6 mb-3">
                    <label class="form-label">Gender <span class="text-danger">*</span></label>
                    <select class="form-select" v-model="editPatientForm.gender" required>
                      <option value="" disabled>Select</option>
                      <option value="Male">Male</option>
                      <option value="Female">Female</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                </div>
                <div class="mb-3">
                  <label class="form-label">Contact <span class="text-danger">*</span></label>
                  <input type="text" class="form-control" v-model="editPatientForm.contact" maxlength="10" required />
                  <small class="text-muted">10-digit mobile number</small>
                </div>

                <div class="mb-3">
                  <label class="form-label">Password</label>
                  <input type="password" class="form-control" v-model="editPatientForm.password"
                    placeholder="New Password" />
                  <small class="text-muted">Leave blank to keep the existing password</small>
                </div>
              </form>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-outline-danger" @click="showEditPatientModal = false">
                <i class="bi bi-x-circle me-1"></i> Cancel
              </button>
              <button type="submit" form="editPatientForm" class="btn btn-outline-primary">
                <i class="bi bi-check-circle me-1"></i> Update Patient
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- ── Treatment Details View Modal ───────────────────────────────── -->
      <div v-if="showTreatmentViewModal" class="modal d-block" tabindex="-1"
        style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);"
        @click.self="showTreatmentViewModal = false">
        <div class="modal-dialog modal-lg modal-dialog-centered">
          <div class="modal-content border-0 rounded-4 shadow-lg">
            <div class="modal-header bg-primary text-white rounded-top-4">
              <h5 class="modal-title fw-bold">
                <i class="bi bi-file-medical me-2"></i>Treatment Details
              </h5>
              <button type="button" class="btn-close btn-close-white" @click="showTreatmentViewModal = false"></button>
            </div>
            <div class="modal-body p-4" v-if="selectedAppointmentView">

              <!-- Appointment Info -->
              <div class="card border-0 shadow-sm rounded-3 mb-4">
                <div class="card-body py-3 px-4">
                  <h6 class="fw-bold text-primary mb-3">
                    <i class="bi bi-calendar2-check me-2"></i>Appointment Information
                  </h6>
                  <div class="row g-1 align-items-center mb-1">
                    <div class="col-2 text-muted small fw-semibold">Patient</div>
                    <div class="col-5 fw-semibold">{{ selectedAppointmentView.patient_name || 'N/A' }}</div>
                  </div>
                  <div class="row g-1 align-items-center mb-1">
                    <div class="col-2 text-muted small fw-semibold">Doctor</div>
                    <div class="col-5 fw-semibold">Dr. {{ selectedAppointmentView.doctor_name || 'N/A' }}</div>
                  </div>
                  <div class="row g-1 align-items-center mb-1">
                    <div class="col-2 text-muted small fw-semibold">Department</div>
                    <div class="col-5 fw-semibold">{{ selectedAppointmentView.department || 'N/A' }}</div>
                  </div>
                  <div class="row g-1 align-items-center mb-1">
                    <div class="col-2 text-muted small fw-semibold">Date &amp; Time</div>
                    <div class="col-5 fw-semibold">{{ selectedAppointmentView.date }} {{ selectedAppointmentView.time }}
                    </div>
                  </div>
                  <div class="row g-1 align-items-center mb-1">
                    <div class="col-2 text-muted small fw-semibold">Visit Type</div>
                    <div class="col-5 fw-semibold">{{ selectedAppointmentView.visit_type || 'N/A' }}</div>
                  </div>
                  <div class="row g-1 align-items-center">
                    <div class="col-2 text-muted small fw-semibold">Status</div>
                    <div class="col-5">
                      <span
                        :class="['badge border small', selectedAppointmentView.status === 'completed' ? 'border-success text-success' : selectedAppointmentView.status === 'cancelled' ? 'border-danger text-danger' : 'border-primary text-primary']">
                        {{ selectedAppointmentView.status }}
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
                  <div v-if="selectedAppointmentView.treatment">
                    <div class="mb-3">
                      <label class="text-muted small fw-semibold">
                        <i class="bi bi-clipboard2-pulse text-success me-1"></i>Diagnosis
                      </label>
                      <p class="mb-0 fw-semibold">{{ selectedAppointmentView.treatment.diagnosis || '—' }}</p>
                    </div>
                    <hr class="my-2">
                    <div class="mb-3">
                      <label class="text-muted small fw-semibold">
                        <i class="bi bi-capsule text-success me-1"></i>Prescribed Medicines
                      </label>
                      <p class="mb-0 fw-semibold">{{ selectedAppointmentView.treatment.prescription || '—' }}</p>
                    </div>
                    <hr class="my-2">
                    <div>
                      <label class="text-muted small fw-semibold">
                        <i class="bi bi-journal-text text-success me-1"></i>Treatment Notes
                      </label>
                      <p class="mb-0 fw-semibold">{{ selectedAppointmentView.treatment.notes || '—' }}</p>
                    </div>
                  </div>
                  <div v-else class="text-muted">
                    <i class="bi bi-info-circle me-1"></i>No treatment details recorded for this appointment.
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

      <!-- ── Patient History Modal ─────────────────────────────────────── -->
      <div v-if="showHistoryModal" class="modal d-block" tabindex="-1"
        style="background-color: rgba(0,0,0,0.55); backdrop-filter: blur(3px);" @click.self="showHistoryModal = false">
        <div class="modal-dialog modal-xl modal-dialog-scrollable modal-dialog-centered">
          <div class="modal-content border-0 rounded-4 shadow-lg">
            <div class="modal-header bg-primary text-white rounded-top-4">
              <h5 class="modal-title fw-bold">
                <i class="bi bi-person-lines-fill me-2"></i>Patient Medical History
              </h5>
              <button type="button" class="btn-close btn-close-white" @click="showHistoryModal = false"></button>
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
                        <div class="col-3 text-muted small fw-semibold">Name :</div>
                        <div class="col-3 fw-semibold">{{ patientHistory.patient.name }}</div>
                      </div>
                      <div class="row g-1 mb-1">
                        <div class="col-3 text-muted small fw-semibold">Age :</div>
                        <div class="col-3 fw-semibold">{{ patientHistory.patient.age }} Years</div>
                      </div>
                      <div class="row g-1">
                        <div class="col-3 text-muted small fw-semibold">Gender :</div>
                        <div class="col-3 fw-semibold">{{ patientHistory.patient.gender }}</div>
                      </div>
                    </div>
                    <div class="col-md-6">
                      <div class="row g-1 mb-1">
                        <div class="col-3 text-muted small fw-semibold">Contact :</div>
                        <div class="col-5 fw-semibold">+91 {{ patientHistory.patient.contact }}</div>
                      </div>
                      <div class="row g-1 mb-1">
                        <div class="col-3 text-muted small fw-semibold">Email :</div>
                        <div class="col-5 fw-semibold">{{ patientHistory.patient.email }}</div>
                      </div>
                      <div class="row g-1">
                        <div class="col-3 text-muted small fw-semibold">Address :</div>
                        <div class="col-7 fw-semibold">{{ patientHistory.patient.address || '—' }}</div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- Section Title -->
              <h6 class="fw-bold mb-3">
                <i class="bi bi-clock-history me-2 text-primary"></i>
                Appointment History
                <span class="badge border border-primary text-primary small ms-2">{{ patientHistory.history.length }}</span>
              </h6>

              <!-- No History -->
              <div v-if="patientHistory.history.length === 0" class="text-center py-5 text-muted">
                <i class="bi bi-calendar-x" style="font-size:3rem;color:#d9d9d9;"></i>
                <p class="mt-3 fw-semibold">No appointment history found for this patient.</p>
              </div>

              <!-- Per-appointment cards -->
              <div v-for="(record, index) in patientHistory.history" :key="record.id" class="mb-4">
                <!-- Header row -->
                <div class="d-flex align-items-center mb-2 px-1">
                  <span class="badge border border-secondary text-secondary small me-2">#{{ index + 1 }}</span>
                  <span class="fw-semibold me-2">{{ record.appointment_date ? new
                    Date(record.appointment_date).toLocaleDateString('en-IN', {
                      day: '2-digit', month: 'short', year:
                        'numeric'
                    }) : '—' }}</span>
                  <span class="text-muted small">Dr. {{ record.doctor_name }} ({{ record.doctor_specialization
                    }})</span>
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
                            <span class="badge border border-primary text-primary small">{{ record.visit_type }}</span>
                          </div>
                        </div>
                        <div class="row g-1">
                          <div class="col-5 text-muted small fw-semibold">Status</div>
                          <div class="col-7">
                            <span
                              :class="['badge border small', record.status === 'completed' ? 'border-success text-success' : record.status === 'cancelled' ? 'border-danger text-danger' : 'border-primary text-primary']">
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

                <hr v-if="index < patientHistory.history.length - 1" class="mt-4 opacity-25">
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

    </div>

    <!-- Footer -->
    <DashboardFooter />
  </div>
</template>
