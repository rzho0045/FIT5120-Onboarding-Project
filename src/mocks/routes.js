// Mock route records mirror the intended POST /api/routes/plan response.
export const mockRoutes = [
  {
    id: 'calmest', name: 'Calmest Route', duration: 24, distance: '1.8 km',
    sensoryLoad: 'Low', exposure: 'Low crowd exposure',
    detail: 'Avoids 2 high-density areas',
    comparison: '6 minutes longer than the fastest route', recommended: true,
  },
  {
    id: 'balanced', name: 'Balanced Route', duration: 20, distance: '1.5 km',
    sensoryLoad: 'Low', exposure: 'Moderate crowd exposure',
    detail: 'Passes one busy intersection',
    comparison: 'A balance of comfort and travel time', recommended: false,
  },
  {
    id: 'fastest', name: 'Fastest Route', duration: 16, distance: '1.3 km',
    sensoryLoad: 'High', exposure: 'High crowd exposure',
    detail: 'Includes Swanston Street congestion',
    comparison: 'Fastest available walking route', recommended: false,
  },
]
