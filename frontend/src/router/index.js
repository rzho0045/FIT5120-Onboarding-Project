import { createRouter, createWebHistory } from 'vue-router'
import PlanRouteView from '../views/PlanRouteView.vue'
import RouteResultsView from '../views/RouteResultsView.vue'
import LiveNavigationView from '../views/LiveNavigationView.vue'
import AlternativeRouteView from '../views/AlternativeRouteView.vue'
import { useNavigationStore } from '../stores/navigation'
import { useRoutesStore } from '../stores/routes'

// Each prototype becomes a dedicated route as it is approved and implemented.
const routes = [
  { path: '/', redirect: '/plan' },
  { path: '/plan', name: 'plan-route', component: PlanRouteView },
  { path: '/routes', name: 'route-results', component: RouteResultsView, meta: { requiresRoutes: true } },
  { path: '/navigation', name: 'live-navigation', component: LiveNavigationView, meta: { requiresNavigation: true } },
  { path: '/alternative-route', name: 'alternative-route', component: AlternativeRouteView, meta: { requiresAlternatives: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  // Always start a new page at the top of the single-column flow.
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to) => {
  const routesStore = useRoutesStore()
  const navigationStore = useNavigationStore()
  if (to.meta.requiresRoutes && !routesStore.items.length) return { name: 'plan-route' }
  if (to.meta.requiresNavigation && !navigationStore.session?.id) {
    return routesStore.items.length ? { name: 'route-results' } : { name: 'plan-route' }
  }
  if (to.meta.requiresAlternatives && !navigationStore.alternatives) {
    return navigationStore.session?.id ? { name: 'live-navigation' } : { name: 'plan-route' }
  }
  return true
})

export default router
