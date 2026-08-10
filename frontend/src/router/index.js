import { createRouter, createWebHistory } from 'vue-router'
import PlanRouteView from '../views/PlanRouteView.vue'
import RouteResultsView from '../views/RouteResultsView.vue'
import LiveNavigationView from '../views/LiveNavigationView.vue'
import AlternativeRouteView from '../views/AlternativeRouteView.vue'

// Each prototype becomes a dedicated route as it is approved and implemented.
const routes = [
  { path: '/', redirect: '/plan' },
  { path: '/plan', name: 'plan-route', component: PlanRouteView },
  { path: '/routes', name: 'route-results', component: RouteResultsView },
  { path: '/navigation', name: 'live-navigation', component: LiveNavigationView },
  { path: '/alternative-route', name: 'alternative-route', component: AlternativeRouteView },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  // Always start a new page at the top of the single-column flow.
  scrollBehavior: () => ({ top: 0 }),
})

export default router
