import { createApp } from 'vue'
import { createPinia } from 'pinia'
import 'leaflet/dist/leaflet.css'
import './style.css'
import App from './App.vue'
import router from './router'
import { persistedStatePlugin } from './plugins/persistedState'

// Register application-wide plugins once so views can share state and navigation.
const pinia = createPinia()
pinia.use(persistedStatePlugin)
createApp(App).use(pinia).use(router).mount('#app')
