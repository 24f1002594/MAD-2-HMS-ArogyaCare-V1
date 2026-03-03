<script setup>
import { useRouter } from 'vue-router';
import { useUserStore } from '@/stores/user.js';

const props = defineProps({
  /** Optional display prefix shown before the username, e.g. "Dr. " */
  prefix: { type: String, default: '' },
  /** Unique id for the collapsible navbar (must differ per page) */
  navbarId: { type: String, default: 'dashboardNavbar' }
});

const router = useRouter();
const userStore = useUserStore();

const handleLogout = () => {
  userStore.logout();
  router.push('/hms/login');
};
</script>

<template>
  <nav class="navbar navbar-expand-lg bg-primary text-white shadow p-3">
    <div class="container-fluid">
      <router-link class="navbar-brand h1 mb-0 text-white" to="/">
        <i class="bi bi-h-square fs-5 me-2"></i>
        <strong>Aarogya Care</strong>
      </router-link>
      <button
        class="navbar-toggler border-0"
        type="button"
        data-bs-toggle="collapse"
        :data-bs-target="`#${navbarId}`"
      >
        <span class="navbar-toggler-icon"></span>
      </button>
      <div class="collapse navbar-collapse" :id="navbarId">
        <ul class="navbar-nav me-auto gap-1"></ul>
        <div class="d-flex align-items-center gap-3">
          <span class="text-light d-flex align-items-center gap-1">
            <i class="bi bi-person-fill"></i>
            <span><strong>{{ prefix }}{{ userStore.user?.username }}</strong></span>
          </span>
          <span class="text-white">|</span>
          <a href="#" class="nav-link text-light d-flex align-items-center" @click.prevent="handleLogout">
            <i class="bi bi-box-arrow-right me-1"></i>
            <span><strong>Logout</strong></span>
          </a>
        </div>
      </div>
    </div>
  </nav>
</template>
