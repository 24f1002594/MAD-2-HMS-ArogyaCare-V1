<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useUserStore } from '@/stores/user.js';

const userStore = useUserStore();

const username = ref("");
const password = ref("");

const errorMessage = ref("");

const router = useRouter();

const ValidatePassword = () => {
    if (password.value.length < 8) {
        errorMessage.value = "Password must be at least 8 characters long.";
        return false;
    } else {
        errorMessage.value = "";
        return true;
    }
};

async function login() {
    if (!ValidatePassword()) {
        alert("Invalid password length! Password must be at least 8 characters long");
        return;
    }
    
    if (username.value === "" || password.value === "") {
        alert("Please fill in all required fields.");
        return;
    }

    try {        const data = await userStore.login(username.value, password.value);
        
        alert("Login successful!");
        
        // Role-based dashboard routing
        if (data.user.user_type === 'admin') {
            router.push('/hms/admin_dashboard');
        } else if (data.user.user_type === "doctor") {
            router.push(`/hms/doctor_dashboard/${data.user.id}`);
        } else if (data.user.user_type === "patient") {
            router.push(`/hms/patient_dashboard/${data.user.id}`);
        } else {
            router.push('/');
        }
    } catch (error) {
        console.error(error);
        alert(`Login failed: ${error.message}`);
    }
}
</script>

<template>
  <div class="vh-100 d-flex">

    <!-- Left Panel -->
    <div class="col-md-6 bg-primary text-white d-flex flex-column justify-content-center align-items-center p-5">
      <i class="bi bi-heart-pulse-fill mb-4" style="font-size: 10rem;"></i>
      <h1 class="fw-bold mb-3">Aarogya Care</h1>
      <p class="lead text-center mb-4">
        Your trusted Hospital Management System — seamlessly connecting patients, doctors, and care.
      </p>
      <hr class="border-light w-75 mb-4" />
      <ul class="list-unstyled text-start">
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Book appointments instantly</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Access medical records securely</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Connect with specialist doctors</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> 24/7 emergency support</li>
      </ul>
    </div>

    <!-- Right Panel — Login Form -->
    <div class="col-md-6 d-flex align-items-center justify-content-center bg-light">
      <div class="w-75">
        <h2 class="fw-bold mb-1">Welcome Back</h2>
        <p class="text-muted mb-4">Sign in to continue to your dashboard.</p>

        <form @submit.prevent="login">
          <div class="mb-3">
            <label for="InputUsername" class="form-label fw-semibold">Username</label>
            <input type="text" class="form-control" id="InputUsername" placeholder="Enter username"
              name="username" v-model="username" required />
          </div>

          <div class="mb-3">
            <label for="InputPassword" class="form-label fw-semibold">Password</label>
            <input type="password" class="form-control" id="InputPassword" placeholder="Enter password"
              name="password" v-model="password" @input="ValidatePassword" required />
            <div class="form-text text-danger">{{ errorMessage }}</div>
          </div>
          <br>
          <div class="d-grid mb-3">
            <button type="submit" class="btn btn-primary btn-lg">Login</button>
          </div>

          <p class="text-center text-muted small">
            Don't have an account?
            <a href="/hms/register" class="text-primary fw-semibold">Register</a>
          </p>
        </form>
      </div>
    </div>

  </div>
</template>

<style scoped>
input::placeholder {
  font-size: 12px;
  color: gray;
  opacity: 0.7;
}
</style>

