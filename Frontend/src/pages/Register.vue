<script>
import { ref } from "vue";
import { useRouter } from "vue-router";

export default {
  name: 'Register',
  setup() {
    const router = useRouter();

    const name = ref("");
    const username = ref("");
    const email = ref("");
    const age = ref(null);
    const gender = ref("");
    const contact = ref("");
    const password = ref("");

    const errorMessage = ref("");
    const checkUsernameMessage = ref("");
    const checkEmailMessage = ref("");

    const ValidatePassword = () => {
      if (password.value.length < 8) {
        errorMessage.value = "Password must be at least 8 characters long.";
        return false;
      } else {
        errorMessage.value = "";
        return true;
      }
    };

    const ValidateEmail = () => {
      const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailPattern.test(email.value)) {
        return false;
      }
      return true;
    };

    async function CheckUsernameAvailability() {
      if (username.value === "") {
        checkUsernameMessage.value = "";
        return;
      }

      try {
        const response = await fetch(
          "http://127.0.0.1:5000/hms/CheckUsernameAvailability",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: username.value }),
          },
        );

        if (response.ok) {
          const data = await response.json();
          if (data.available) {
            checkUsernameMessage.value = "✓ Username is available";
          } else {
            checkUsernameMessage.value = "✗ Username is already taken";
          }
        } else {
          console.error("Failed to check username availability");
          checkUsernameMessage.value = "✗ Error checking username";
        }
      } catch (error) {
        console.error("Error:", error);
        checkUsernameMessage.value = "✗ Error checking username";
      }
    }

    async function CheckEmailAvailability() {
      if (email.value === "") {
        checkEmailMessage.value = "";
        return;
      }

      const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailPattern.test(email.value)) {
        checkEmailMessage.value = "✗ Please enter a valid email format";
        return;
      }

      try {
        const response = await fetch(
          "http://127.0.0.1:5000/hms/CheckEmailAvailability",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email: email.value }),
          },
        );

        if (response.ok) {
          const data = await response.json();
          if (data.available) {
            checkEmailMessage.value = "✓ Email is available";
          } else {
            checkEmailMessage.value = "✗ Email is already taken";
          }
        } else {
          console.error("Failed to check email availability");
          checkEmailMessage.value = "✗ Error checking email";
        }
      } catch (error) {
        console.error("Error:", error);
        checkEmailMessage.value = "✗ Error checking email";
      }
    }

    async function register() {
      // Validate email format
      if (!ValidateEmail()) {
        alert("Please enter a valid email address!");
        return;
      }

      // Validate password
      if (!ValidatePassword()) {
        alert(
          "Invalid password length! Password must be at least 8 characters long",
        );
        return;
      }

      // Check if username is available
      if (checkUsernameMessage.value.includes("✗")) {
        alert("Username is already taken. Please choose a different username.");
        return;
      }

      // Check if email is available
      if (checkEmailMessage.value.includes("✗")) {
        alert("Email is already taken. Please use a different email.");
        return;
      }

      const registerData = {
        name: name.value,
        username: username.value,
        email: email.value,
        age: age.value,
        gender: gender.value,
        contact: contact.value,
        password: password.value,
      };

      const response = await fetch("http://127.0.0.1:5000/hms/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(registerData),
      });

      if (!response.ok) {
        const errorData = await response.json();
        console.error(errorData);
        alert(`Registration failed: ${errorData.message}`);
        return;
      } else {
        alert("Registration successful!");
        router.push("/hms/login");
      }
    }

    return {
      name,
      username,
      email,
      age,
      gender,
      contact,
      password,
      errorMessage,
      checkUsernameMessage,
      checkEmailMessage,
      ValidatePassword,
      ValidateEmail,
      CheckUsernameAvailability,
      CheckEmailAvailability,
      register
    };
  }
}
</script>

<template>
  <div class="d-flex" style="min-height: 100vh;">

    <!-- Left Panel -->
    <div class="col-md-6 bg-primary text-white d-flex flex-column justify-content-center align-items-center p-5">
      <i class="bi bi-heart-pulse-fill mb-4" style="font-size: 10rem;"></i>
      <h1 class="fw-bold mb-3">Aarogya Care</h1>
      <p class="lead text-center mb-4">
        Join thousands of patients managing their health smarter — anytime, anywhere.
      </p>
      <hr class="border-light w-75 mb-4" />
      <ul class="list-unstyled text-start">
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Easy appointment booking</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Secure personal health records</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> Access to specialist doctors</li>
        <li class="mb-2"><i class="bi bi-check-circle-fill me-2"></i> 24/7 emergency support</li>
      </ul>
    </div>

    <!-- Right Panel — Register Form -->
    <div class="col-md-6 d-flex align-items-center justify-content-center bg-light py-5">
      <div class="w-75">
        <h2 class="fw-bold mb-1">Create Account</h2>
        <p class="text-muted mb-4">Register as a patient to get started.</p>

        <form @submit.prevent="register">

          <div class="row mb-3">
            <div class="col">
              <label for="InputFullName" class="form-label fw-semibold">Full Name</label>
              <input type="text" class="form-control" id="InputFullName" name="name" placeholder="Enter your full name" v-model="name" required />
            </div>

            <div class="col">
              <label for="InputUsername" class="form-label fw-semibold">Username</label>
              <input type="text" class="form-control" id="InputUsername" name="username" placeholder="Choose a username"
                @input="CheckUsernameAvailability" v-model="username" required />
              <div class="form-text">{{ checkUsernameMessage }}</div>
             </div>
          </div>

          <div class="mb-3">
            <label for="InputEmailAddress" class="form-label fw-semibold">Email Address</label>
            <input type="email" class="form-control" id="InputEmailAddress" name="email" placeholder="Enter your email"
              v-model="email" @input="CheckEmailAvailability" required />
            <div class="form-text">{{ checkEmailMessage }}</div>
          </div>

          <div class="row mb-3">
            <div class="col">
              <label for="InputAge" class="form-label fw-semibold">Age</label>
              <input type="number" class="form-control" id="InputAge" name="age" placeholder="Age" v-model="age" min="1" max="75" />
            </div>
            <div class="col">
              <label for="InputGender" class="form-label fw-semibold">Gender</label>
              <select class="form-control" id="InputGender" name="gender" v-model="gender">
                <option value="">Select</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
              </select>
            </div>
          </div>

          <div class="mb-3">
            <label for="InputContact" class="form-label fw-semibold">Contact Number</label>
            <input type="text" class="form-control" id="InputContact" name="contact" placeholder="10-digit mobile number"
              v-model="contact" maxlength="10" required />
          </div>

          <div class="mb-3">
            <label for="InputPassword" class="form-label fw-semibold">Password</label>
            <input type="password" class="form-control" id="InputPassword" name="password" placeholder="Min. 8 characters"
              v-model="password" @input="ValidatePassword" required />
            <div class="form-text text-danger">{{ errorMessage }}</div>
          </div>
          <br>
          <div class="d-grid mb-3">
            <button type="submit" class="btn btn-primary btn-lg">Register</button>
          </div>
         
          <p class="text-center text-muted small">
            Already have an account?
            <RouterLink to="/hms/login" class="text-primary fw-semibold">Login</RouterLink>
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