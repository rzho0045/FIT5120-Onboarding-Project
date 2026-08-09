// Mock session data represents the future live navigation endpoint payload.
export const mockNavigationSession = {
  instruction: 'Continue straight for 250 m',
  nextInstruction: 'Then turn left onto Little Collins Street',
  remainingMinutes: 18,
  remainingDistance: '1.3 km',
  sensoryLoad: 'Low',
  crowdLevel: 'Low',
  currentStreet: 'Queen Street',
}

// Alternative route data is shared by the live alert and comparison page.
export const mockAlternativeRoutes = {
  current: {
    name: 'Current Route', remainingMinutes: 14, remainingDistance: '1.0 km',
    sensoryLoad: 'High', crowdLevel: 'High', affectedArea: 'Swanston Street',
  },
  alternative: {
    name: 'Calmer Alternative', remainingMinutes: 19, remainingDistance: '1.4 km',
    sensoryLoad: 'Low', additionalMinutes: 5,
  },
  lowestExposure: {
    name: 'Quieter Street Option', remainingMinutes: 21, remainingDistance: '1.6 km',
    sensoryLoad: 'Moderate', affectedArea: 'Elizabeth Street',
  },
}
