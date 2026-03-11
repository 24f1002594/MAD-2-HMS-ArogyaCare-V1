import { ref, computed } from "vue";
import { defineStore } from "pinia";

// Centralised backend origin — change this one value if the Flask server moves
const BASE_URL = "http://127.0.0.1:5000";

export const useUserStore = defineStore("user", () => {
  // Seed reactive state directly from localStorage at store-creation time.
  // This is the HMR-safe fix: Vite's WebSocket reconnects after the tab is
  // idle for a few minutes and hot-reloads this module, resetting token/user
  // to null in-memory.  main.js runs loadFromStorage() only on a full page
  // load — never on an HMR module replacement — so without this seeding the
  // store is empty, the route guard fires, and the user gets redirected to
  // login before they even press Refresh.
  const _storedToken = localStorage.getItem("token");
  const _storedUser  = (() => {
    try { return JSON.parse(localStorage.getItem("user")); } catch { return null; }
  })();

  const user  = ref(_storedUser  ?? null);
  const token = ref(_storedToken ?? null);

  // Dashboard data
  const dashboardStats = ref({
    doctors_count: 0,
    active_doctors_count: 0,
    patients_count: 0,
    total_appointments: 0,
    doctors: [],
    patients: [],
    appointments: []
  });

  const loading = ref(false);

  // Computed properties
  const isAuthenticated = computed(() => !!token.value);
  const userRole = computed(() => user.value?.user_type || null);
  const isAdmin = computed(() => userRole.value === "admin");
  const isDoctor = computed(() => userRole.value === "doctor");
  const isPatient = computed(() => userRole.value === "patient");

  // Helper function to make authenticated API calls
  async function makeAuthRequest(url, options = {}) {
    const defaultHeaders = {
      "Content-Type": "application/json",
      "Authentication-Token": token.value
    };

    const response = await fetch(url, {
      ...options,
      headers: {
        ...defaultHeaders,
        ...options.headers
      }
    });

    // Token invalid or user blacklisted — force logout and redirect
    if (response.status === 401) {
      logout();
      window.location.href = "/hms/login";
      throw new Error("Session expired. Please log in again.");
    }

    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.message || "Request failed");
    }

    return await response.json();
  }

  // Verify the stored token is still valid with the backend.
  // Returns true if valid, false (and clears state) if not.
  async function verifyToken() {
    if (!token.value) return false;
    try {
      const response = await fetch(`${BASE_URL}/hms/me`, {
        headers: {
          "Content-Type": "application/json",
          "Authentication-Token": token.value
        }
      });
      if (!response.ok) {
        logout();
        return false;
      }
      return true;
    } catch {
      return false;
    }
  }

  // Auth methods
  function setUser(userData, authToken) {
    user.value = userData;
    token.value = authToken;
    
    // Persist to localStorage
    localStorage.setItem("token", authToken);
    localStorage.setItem("user_id", userData.id);
    localStorage.setItem("username", userData.username);
    localStorage.setItem("email", userData.email);
    localStorage.setItem("roles", JSON.stringify(userData.roles));
    localStorage.setItem("user_type", userData.user_type);
    localStorage.setItem("user", JSON.stringify(userData));
  }

  function loadFromStorage() {
    const storedToken = localStorage.getItem("token");
    const storedUser = localStorage.getItem("user");

    if (storedToken && storedUser) {
      token.value = storedToken;
      user.value = JSON.parse(storedUser);
    }
  }

  function logout() {
    user.value = null;
    token.value = null;
    dashboardStats.value = {
      doctors_count: 0,
      active_doctors_count: 0,
      patients_count: 0,
      total_appointments: 0,
      doctors: [],
      patients: [],
      appointments: []
    };
    localStorage.clear();
  }

  async function login(username, password) {
    const response = await fetch(`${BASE_URL}/hms/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ username, password })
    });

    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.message || "Login failed");
    }

    const data = await response.json();
    setUser(data.user, data.auth_token);
    
    return data;
  }

  // ── Admin Dashboard Methods ──────────────────────────────────────────────
  async function fetchAdminDashboardStats() {
    loading.value = true;
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/admin_dashboard_stats`);
      
      dashboardStats.value = {
        doctors_count: data.doctors_count || 0,
        active_doctors_count: data.active_doctors_count || 0,
        patients_count: data.patients_count || 0,
        total_appointments: data.total_appointments || 0,
        doctors: data.doctors || [],
        patients: data.patients || [],
        appointments: data.appointments || []
      };

      return dashboardStats.value;
    } catch (error) {
      console.error("Error fetching admin dashboard stats:", error);
      throw error;
    } finally {
      loading.value = false;
    }
  }

  async function blacklistDoctor(doctorId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/blacklist_doctor/${doctorId}`,
        { method: "PATCH" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error blacklisting doctor:", error);
      throw error;
    }
  }

  async function restoreDoctor(doctorId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/restore_doctor/${doctorId}`,
        { method: "PATCH" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error restoring doctor:", error);
      throw error;
    }
  }

  async function deleteDoctor(doctorId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/delete_doctor/${doctorId}`,
        { method: "DELETE" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error deleting doctor:", error);
      throw error;
    }
  }

  async function blacklistPatient(patientId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/blacklist_patient/${patientId}`,
        { method: "PATCH" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error blacklisting patient:", error);
      throw error;
    }
  }

  async function restorePatient(patientId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/restore_patient/${patientId}`,
        { method: "PATCH" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error restoring patient:", error);
      throw error;
    }
  }

  async function deletePatient(patientId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/delete_patient/${patientId}`,
        { method: "DELETE" }
      );
      await fetchAdminDashboardStats();
      return data;
    } catch (error) {
      console.error("Error deleting patient:", error);
      throw error;
    }
  }

  async function addDoctor(doctorData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/add_doctor`,
        {
          method: "POST",
          body: JSON.stringify(doctorData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error adding doctor:", error);
      throw error;
    }
  }

  async function fetchDoctor(doctorId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/${doctorId}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching doctor:", error);
      throw error;
    }
  }

  async function updateDoctor(doctorId, doctorData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/update_doctor/${doctorId}`,
        {
          method: "PUT",
          body: JSON.stringify(doctorData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating doctor:", error);
      throw error;
    }
  }

  async function fetchPatient(patientId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/${patientId}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching patient:", error);
      throw error;
    }
  }

  async function updatePatient(patientId, patientData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/update_patient/${patientId}`,
        {
          method: "PUT",
          body: JSON.stringify(patientData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating patient:", error);
      throw error;
    }
  }

  async function getAdminPatientTreatmentRecords(patientId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/admin/patient/${patientId}/treatment_records`,
        { method: "GET" }
      );
      return data;
    } catch (error) {
      console.error("Error fetching patient treatment records:", error);
      throw error;
    }
  }

  async function fetchAdminPatientHistory(patientId) {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/admin/patient/${patientId}/treatment_records`);
      // Normalise to the same shape used by the history modal
      return {
        patient: data.patient,
        history: data.treatment_records || []
      };
    } catch (error) {
      console.error("Error fetching admin patient history:", error);
      throw error;
    }
  }

  // Admin Search Methods
  async function searchAdminDoctors(filters = {}) {
    try {
      const params = new URLSearchParams();
      if (filters.search) params.append('search', filters.search);
      if (filters.specialization) params.append('specialization', filters.specialization);
      if (filters.status) params.append('status', filters.status);
      
      const url = `${BASE_URL}/hms/admin/search_doctors${params.toString() ? '?' + params.toString() : ''}`;
      const data = await makeAuthRequest(url);
      return data;
    } catch (error) {
      console.error("Error searching doctors:", error);
      throw error;
    }
  }

  async function searchAdminPatients(filters = {}) {
    try {
      const params = new URLSearchParams();
      if (filters.search) params.append('search', filters.search);
      if (filters.contact) params.append('contact', filters.contact);
      if (filters.patient_id) params.append('patient_id', filters.patient_id);
      if (filters.status) params.append('status', filters.status);
      
      const url = `${BASE_URL}/hms/admin/search_patients${params.toString() ? '?' + params.toString() : ''}`;
      const data = await makeAuthRequest(url);
      return data;
    } catch (error) {
      console.error("Error searching patients:", error);
      throw error;
    }
  }

  async function fetchAdminAppointments(filters = {}) {
    try {
      const params = new URLSearchParams();
      if (filters.filter && filters.filter !== 'all') params.append('filter', filters.filter);
      if (filters.status && filters.status !== 'all') params.append('status', filters.status);
      if (filters.type) params.append('type', filters.type);
      if (filters.doctor_id) params.append('doctor_id', filters.doctor_id);
      if (filters.patient_id) params.append('patient_id', filters.patient_id);
      
      const url = `${BASE_URL}/hms/admin/appointments${params.toString() ? '?' + params.toString() : ''}`;
      const data = await makeAuthRequest(url);
      return data;
    } catch (error) {
      console.error("Error fetching appointments:", error);
      throw error;
    }
  }

  async function updateAdminAppointmentStatus(appointmentId, newStatus) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/admin/appointment/${appointmentId}`,
        {
          method: "PUT",
          body: JSON.stringify({ 
            appointment_id: appointmentId,
            status: newStatus 
          })
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating appointment status:", error);
      throw error;
    }
  }

  async function cancelAdminAppointment(appointmentId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/admin/appointment/${appointmentId}`,
        { method: "DELETE" }
      );
      return data;
    } catch (error) {
      console.error("Error cancelling appointment:", error);
      throw error;
    }
  }

  // ── Doctor Dashboard Methods ─────────────────────────────────────────────
  async function fetchDoctorDashboardStats() {
    loading.value = true;
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/doctor_dashboard_stats`);
      return data;
    } catch (error) {
      console.error("Error fetching doctor dashboard stats:", error);
      throw error;
    } finally {
      loading.value = false;
    }
  }

  async function fetchDoctorAppointments(filters = {}) {
    try {
      const params = new URLSearchParams(filters);
      const data = await makeAuthRequest(`${BASE_URL}/hms/doctor/appointments?${params}`);
      return data;
    } catch (error) {
      console.error("Error fetching doctor appointments:", error);
      throw error;
    }
  }

  async function updateAppointmentStatus(appointmentId, status) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/appointments`,
        {
          method: "PUT",
          body: JSON.stringify({
            appointment_id: appointmentId,
            status: status
          })
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating appointment status:", error);
      throw error;
    }
  }

  async function addTreatment(treatmentData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/treatment`,
        {
          method: "POST",
          body: JSON.stringify(treatmentData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error adding treatment:", error);
      throw error;
    }
  }

  async function updateTreatment(treatmentData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/treatment`,
        {
          method: "PUT",
          body: JSON.stringify(treatmentData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating treatment:", error);
      throw error;
    }
  }

  async function fetchDoctorPatients() {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/doctor/patients`);
      return data;
    } catch (error) {
      console.error("Error fetching doctor patients:", error);
      throw error;
    }
  }

  async function fetchPatientHistory(patientId) {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/doctor/patient_history/${patientId}`);
      return data;
    } catch (error) {
      console.error("Error fetching patient history:", error);
      throw error;
    }
  }

  async function fetchDoctorAvailability() {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/doctor/availability`);
      return data;
    } catch (error) {
      console.error("Error fetching doctor availability:", error);
      throw error;
    }
  }

  async function fetchDoctorProfile() {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/profile`);
      return data;
    } catch (error) {
      console.error("Error fetching doctor profile:", error);
      throw error;
    }
  }

  async function updateDoctorProfile(profileData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/profile`,
        {
          method: "PUT",
          body: JSON.stringify(profileData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating doctor profile:", error);
      throw error;
    }
  }

  async function addDoctorAvailability(date, shift) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/availability`,
        {
          method: "POST",
          body: JSON.stringify({ date, shift })
        }
      );
      return data;
    } catch (error) {
      console.error("Error adding doctor availability:", error);
      throw error;
    }
  }

  // ── Patient Dashboard Methods ────────────────────────────────────────────
  async function fetchPatientDashboardStats() {
    loading.value = true;
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/patient_dashboard_stats`);
      return data;
    } catch (error) {
      console.error("Error fetching patient dashboard stats:", error);
      throw error;
    } finally {
      loading.value = false;
    }
  }

  async function fetchPatientProfile() {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/patient/profile`);
      return data;
    } catch (error) {
      console.error("Error fetching patient profile:", error);
      throw error;
    }
  }

  async function updatePatientProfile(profileData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/profile`,
        {
          method: "PUT",
          body: JSON.stringify(profileData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error updating patient profile:", error);
      throw error;
    }
  }

  async function searchDoctors(filters = {}) {
    try {
      const params = new URLSearchParams();
      if (filters.search) params.append('search', filters.search);
      if (filters.specialization) params.append('specialization', filters.specialization);
      const url = `${BASE_URL}/hms/patient/search_doctors${params.toString() ? '?' + params.toString() : ''}`;
      const data = await makeAuthRequest(url);
      return data;
    } catch (error) {
      console.error("Error searching doctors:", error);
      throw error;
    }
  }

  async function fetchDoctorAvailabilityForPatient(doctorId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/doctor_availability/${doctorId}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching doctor availability:", error);
      throw error;
    }
  }

  async function fetchDoctorAvailableSlots(doctorId, date, shift) {
    try {
      const params = new URLSearchParams({ doctor_id: doctorId, date, shift });
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/doctor/slots?${params}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching available slots:", error);
      throw error;
    }
  }

  async function bookAppointment(appointmentData) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/appointments`,
        {
          method: "POST",
          body: JSON.stringify(appointmentData)
        }
      );
      return data;
    } catch (error) {
      console.error("Error booking appointment:", error);
      throw error;
    }
  }

  async function rescheduleAppointment(appointmentId, newDatetime) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/appointment/${appointmentId}`,
        {
          method: "PUT",
          body: JSON.stringify({ appointment_datetime: newDatetime })
        }
      );
      return data;
    } catch (error) {
      console.error("Error rescheduling appointment:", error);
      throw error;
    }
  }

  async function cancelAppointment(appointmentId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/appointment/${appointmentId}`,
        { method: "DELETE" }
      );
      return data;
    } catch (error) {
      console.error("Error cancelling appointment:", error);
      throw error;
    }
  }

  async function exportTreatmentHistory() {
    const data = await makeAuthRequest(`${BASE_URL}/hms/patient/export_history`, {
      method: "POST"
    });
    return data; // { message, task_id }
  }

  async function checkExportStatus(taskId) {
    const data = await makeAuthRequest(
      `${BASE_URL}/hms/patient/export_status/${taskId}`
    );
    return data; // { status, message }
  }

  async function fetchPatientAppointment(appointmentId) {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/appointment/${appointmentId}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching appointment:", error);
      throw error;
    }
  }

  async function fetchPatientAppointments(filter = 'upcoming') {
    try {
      const data = await makeAuthRequest(
        `${BASE_URL}/hms/patient/appointments?filter=${filter}`
      );
      return data;
    } catch (error) {
      console.error("Error fetching patient appointments:", error);
      throw error;
    }
  }

  async function fetchPatientTreatmentHistory() {
    try {
      const data = await makeAuthRequest(`${BASE_URL}/hms/patient/treatment_history`);
      return data;
    } catch (error) {
      console.error("Error fetching treatment history:", error);
      throw error;
    }
  }

  return {
    // State
    user,
    token,
    dashboardStats,
    loading,
    
    // Computed
    isAuthenticated,
    userRole,
    isAdmin,
    isDoctor,
    isPatient,
    
    // Auth methods
    setUser,
    loadFromStorage,
    logout,
    login,
    verifyToken,
    
    // Admin methods
    fetchAdminDashboardStats,
    blacklistDoctor,
    restoreDoctor,
    deleteDoctor,
    blacklistPatient,
    restorePatient,
    deletePatient,
    addDoctor,
    fetchDoctor,
    updateDoctor,
    fetchPatient,
    updatePatient,
    getAdminPatientTreatmentRecords,
    fetchAdminPatientHistory,
    searchAdminDoctors,
    searchAdminPatients,
    fetchAdminAppointments,
    updateAdminAppointmentStatus,
    cancelAdminAppointment,

    // Doctor methods
    fetchDoctorDashboardStats,
    fetchDoctorAppointments,
    updateAppointmentStatus,
    addTreatment,
    updateTreatment,
    fetchDoctorPatients,
    fetchPatientHistory,
    fetchDoctorAvailability,
    addDoctorAvailability,
    fetchDoctorProfile,
    updateDoctorProfile,

    // Patient methods
    fetchPatientDashboardStats,
    fetchPatientProfile,
    updatePatientProfile,
    searchDoctors,
    fetchDoctorAvailabilityForPatient,
    fetchDoctorAvailableSlots,
    bookAppointment,
    rescheduleAppointment,
    cancelAppointment,
    fetchPatientAppointment,
    fetchPatientAppointments,
    fetchPatientTreatmentHistory,
    exportTreatmentHistory,
    checkExportStatus,
  };
});
