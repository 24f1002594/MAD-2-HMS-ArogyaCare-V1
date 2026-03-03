import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useUserStore } from './stores/user'

const app = createApp(App)

const pinia = createPinia()
app.use(pinia)

// Here we Restore user from localStorage BEFORE registering the router
// so the navigation guard sees isAuthenticated=true on page refresh
const userStore = useUserStore()
userStore.loadFromStorage()

app.use(router)

app.mount('#app')
