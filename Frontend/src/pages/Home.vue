<template>
  <div>

    <!-- Emergency Banner -->
    <div class="bg-danger text-white text-center py-2 small fw-semibold">
      <i class="bi bi-hospital-fill me-1"></i>
      Emergency? Call 108 | 24/7 Hospital Support Available
    </div>

    <!-- Hero Section -->
    <div class="bg-primary text-white py-5">
      <div class="container">
        <div class="row align-items-center">

          <div class="col-lg-6">
            <h1 class="display-4 fw-bold mb-3 text-white">
              Aarogya Care
            </h1>
            <h2 class="display-6 fw-bold mb-3 text-white">
              Your Health, Our Priority!
            </h2>
            <p class="lead mb-4">
              Smart hospital system for appointments, records, and care —
              all in one secure place.
            </p>

            <router-link to="/hms/login" class="btn btn-light btn-lg me-2">
              <i class="bi bi-box-arrow-in-right me-1"></i>
              Patient Login
            </router-link>

            <router-link to="/hms/register" class="btn btn-outline-light btn-lg">
              <i class="bi bi-person-plus me-1"></i>
              Register
            </router-link>
          </div>

          <div class="col-lg-6 text-center d-none d-lg-block">
            <i class="bi bi-heart-pulse-fill text-white" style="font-size: 12rem;"></i>
          </div>

        </div>
      </div>
    </div>

    <!-- Live Stats Section -->
    <div class="bg-light py-5">
      <div class="container">
        <div class="row text-center">

          <div class="col-md-3" v-for="stat in stats" :key="stat.label">
            <i :class="stat.icon + ' display-6 text-primary mb-2 d-block'"></i>
            <h2 class="fw-bold text-primary">{{ stat.value }}</h2>
            <p class="text-muted">{{ stat.label }}</p>
          </div>

        </div>
      </div>
    </div>

    <!-- CTA Section -->
    <div class="bg-success text-white text-center py-5">
      <div class="container">
        <h2 class="fw-bold mb-3">
          <i class="bi bi-calendar2-check me-2"></i>
          Book Your Appointment Today
        </h2>
        <p class="mb-4">
          Trusted doctors. Modern care. Instant scheduling.
        </p>

        <router-link to="/hms/login" class="btn btn-light btn-lg">
          <i class="bi bi-calendar-plus me-1"></i>
          Book Now
        </router-link>
      </div>
    </div>

    <!-- Department Grid -->
    <div class="container py-5">
      <h2 class="text-center mb-4">Departments</h2>

      <div class="row g-4">
        <div v-for="dept in departments" :key="dept.name" class="col-6 col-md-3">
          <div class="card border-0 shadow-sm text-center p-4">
            <i :class="dept.icon + ' display-6 text-primary mb-2'"></i>
            <h6>{{ dept.name }}</h6>
          </div>
        </div>
      </div>
    </div>



  </div>
</template>

<script>
export default {
  name: "CreativeHMSHome",

  data() {
    return {
      stats: [
        { label: "Doctors", value: "120+", icon: "bi bi-person-badge" },
        { label: "Patients Served", value: "15K+", icon: "bi bi-people" },
        { label: "Departments", value: "18", icon: "bi bi-grid" },
        { label: "Appointments Daily", value: "350+", icon: "bi bi-calendar-check" },
      ],

      departments: [
        { name: "Cardiology", icon: "bi bi-heart-pulse" },
        { name: "Neurology", icon: "bi bi-lightning" },
        { name: "Orthopedics", icon: "bi bi-person-walking" },
        { name: "Pediatrics", icon: "bi bi-emoji-smile" },
        { name: "Dermatology", icon: "bi bi-droplet" },
        { name: "Radiology", icon: "bi bi-camera" },
        { name: "Oncology", icon: "bi bi-activity" },
        { name: "Emergency", icon: "bi bi-exclamation-triangle" },
      ],
    };
  },
};
</script>