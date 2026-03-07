import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
   {
    path : '/',
    name : 'Home',
    component: () => import('../pages/Home.vue')
   },
   {
    path : '/hms/login',
    name : 'Login',
    component: () => import('../pages/Login.vue')
   },
   {
    path : '/hms/register',
    name : 'Register',
    component: () => import('../pages/Register.vue')
   },
   {
    path : '/hms/admin_dashboard',
    name : 'AdminDashboard',
    component: () => import('../pages/AdminDashboard.vue'),
    meta: { requiresAuth: true, role: 'admin' }
   },
   {
    path : '/hms/doctor_dashboard/:id',
    name : 'DoctorDashboard:id',
    component : () => import('../pages/DoctorDashboard.vue'),
    meta: { requiresAuth: true, role: 'doctor' }
   },
   {
    path : '/hms/patient_dashboard/:id',
    name : 'PatientDashboard:id',
    component : () => import('../pages/PatientDashboard.vue'),
    meta: { requiresAuth: true, role: 'patient' }
   },
  ],
})

// Navigation guard
router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()

  if (to.meta.requiresAuth) {
    // Always verify token with backend — catches blacklisted users whose
    // token is still in localStorage from a previous session.
    const isValid = await userStore.verifyToken()
    if (!isValid) {
      next('/hms/login')
      return
    }
    if (to.meta.role && userStore.userRole !== to.meta.role) {
      next('/')
      return
    }
    next()
  } else {
    next()
  }
})

export default router
