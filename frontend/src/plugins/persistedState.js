// Persist selected Pinia stores so browser refreshes do not erase a journey.
export function persistedStatePlugin({ store }) {
  const storageKey = `sensory-routes:${store.$id}`
  const savedState = window.sessionStorage.getItem(storageKey)

  if (savedState) {
    try { store.$patch(JSON.parse(savedState)) } catch { window.sessionStorage.removeItem(storageKey) }
  }

  store.$subscribe((_mutation, state) => {
    window.sessionStorage.setItem(storageKey, JSON.stringify(state))
  })
}
