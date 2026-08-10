// Clone API-shaped mock data without relying on the newer structuredClone API.
// All current mock records contain JSON-safe values, so this method works in
// older browsers and embedded WebViews used during prototype demonstrations.
export function cloneData(value) {
  return JSON.parse(JSON.stringify(value))
}
