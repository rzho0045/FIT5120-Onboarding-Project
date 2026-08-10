// Default journey values keep the prototype immediately usable during demos.
export const defaultJourney = {
  startingPoint: 'Flinders Street Station',
  destination: 'State Library Victoria',
  crowdLevel: 'low',
  routePriority: 'lowest-sensory-load',
}

// UI options are centralised so labels and API values cannot drift apart.
export const crowdOptions = [
  { value: 'low', label: 'Low', description: 'Quietest available streets' },
  { value: 'moderate', label: 'Moderate', description: 'Some busier areas are okay' },
  { value: 'high', label: 'High', description: 'Prioritise direct travel' },
]

export const priorityOptions = [
  { value: 'lowest-sensory-load', label: 'Lowest Sensory Load' },
  { value: 'balanced', label: 'Balanced Route' },
  { value: 'shortest-time', label: 'Shortest Travel Time' },
]
