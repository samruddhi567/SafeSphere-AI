// Default standalone fallback data for cloud deployments (Vercel) when local Python API is not running

export const DEFAULT_SUMMARY = {
  total_workers: 10,
  active_incidents: 3,
  avg_co_ppm: 14.8,
  avg_latency_ms: 142,
  system_status: 'OPERATIONAL',
  alerts_by_severity: {
    CRITICAL: 1,
    HIGH: 2,
    MEDIUM: 1,
    LOW: 0
  },
  zone_status: {
    'Zone-A': { status: 'Low Risk', workers: 3, compliant: true },
    'Zone-B': { status: 'Critical', workers: 2, compliant: false },
    'Zone-C': { status: 'High Warning', workers: 3, compliant: false },
    'Zone-D': { status: 'Normal', workers: 2, compliant: true }
  }
}

export const DEFAULT_WORKERS = [
  { worker_id: 'W001', name: 'Rajesh Sharma', zone: 'Zone-A', latitude: 28.5120, longitude: 77.2135, heart_rate: 76, spo2: 98.5, has_helmet: true, has_vest: true, risk_score: 0.12 },
  { worker_id: 'W002', name: 'Amit Singh', zone: 'Zone-A', latitude: 28.5135, longitude: 77.2148, heart_rate: 98, spo2: 97.0, has_helmet: false, has_vest: false, risk_score: 0.74 },
  { worker_id: 'W003', name: 'Suresh Kumar', zone: 'Zone-A', latitude: 28.5115, longitude: 77.2120, heart_rate: 82, spo2: 98.0, has_helmet: true, has_vest: true, risk_score: 0.18 },
  { worker_id: 'W004', name: 'Deepak Verma', zone: 'Zone-B', latitude: 28.5142, longitude: 77.2185, heart_rate: 185, spo2: 89.0, has_helmet: true, has_vest: true, risk_score: 0.95 },
  { worker_id: 'W005', name: 'Vikram Patel', zone: 'Zone-B', latitude: 28.5150, longitude: 77.2195, heart_rate: 112, spo2: 96.0, has_helmet: true, has_vest: true, risk_score: 0.45 },
  { worker_id: 'W006', name: 'Manoj Tiwari', zone: 'Zone-C', latitude: 28.5085, longitude: 77.2210, heart_rate: 142, spo2: 91.5, has_helmet: true, has_vest: false, risk_score: 0.82 },
  { worker_id: 'W007', name: 'Anil Gupta', zone: 'Zone-C', latitude: 28.5090, longitude: 77.2225, heart_rate: 88, spo2: 97.5, has_helmet: true, has_vest: true, risk_score: 0.25 },
  { worker_id: 'W008', name: 'Pooja Devi', zone: 'Zone-C', latitude: 28.5078, longitude: 77.2202, heart_rate: 92, spo2: 98.0, has_helmet: true, has_vest: true, risk_score: 0.31 },
  { worker_id: 'W009', name: 'Sunil Rao', zone: 'Zone-D', latitude: 28.5055, longitude: 77.2155, heart_rate: 74, spo2: 99.0, has_helmet: true, has_vest: true, risk_score: 0.08 },
  { worker_id: 'W010', name: 'Kavita Nair', zone: 'Zone-D', latitude: 28.5062, longitude: 77.2168, heart_rate: 80, spo2: 98.2, has_helmet: true, has_vest: true, risk_score: 0.10 }
]

export const DEFAULT_INCIDENTS = [
  {
    id: 1,
    type: 'FALLEN_WORKER',
    severity: 'CRITICAL',
    camera_id: 'CAM02',
    sensor_id: null,
    worker_id: 'W004',
    description: 'CRITICAL: Worker Deepak Verma fallen posture detected in Zone-B. Zero mobility and elevated pulse (185 bpm).',
    ai_recommendation: 'OSHA 1910.151 Standard: 1. Deploy on-site medical team with cervical collar. 2. Verify worker airway and pulse. 3. Halt crane activity within 25m perimeter.',
    resolved: false,
    timestamp: new Date().toISOString()
  },
  {
    id: 2,
    type: 'PPE_VIOLATION',
    severity: 'HIGH',
    camera_id: 'CAM01',
    sensor_id: null,
    worker_id: 'W002',
    description: 'HIGH: Worker Amit Singh missing mandatory hard hat and safety vest in active crane operating zone.',
    ai_recommendation: 'OSHA 1910.135 Head Protection Directive: 1. Alert Zone-A safety supervisor. 2. Trigger wearable vibration beacon. 3. Restrict entry to heavy-equipment staging area.',
    resolved: false,
    timestamp: new Date(Date.now() - 45000).toISOString()
  },
  {
    id: 3,
    type: 'GAS_LEAK',
    severity: 'HIGH',
    camera_id: null,
    sensor_id: 'GAS03',
    worker_id: null,
    description: 'HIGH: Toxic H2S concentration (28.4 ppm) detected in Zone-C exceeding OSHA PEL (20 ppm).',
    ai_recommendation: 'OSHA 1910.120 HAZWOPER Protocol: 1. Trigger Zone-C evacuation alarm. 2. Activate emergency ventilation scrubbers. 3. Dispatch response team with SCBA gear.',
    resolved: false,
    timestamp: new Date(Date.now() - 120000).toISOString()
  },
  {
    id: 4,
    type: 'CARDIAC_DISTRESS',
    severity: 'MEDIUM',
    camera_id: null,
    sensor_id: null,
    worker_id: 'W006',
    description: 'MEDIUM: Worker Manoj Tiwari heart rate sustained at 142 bpm with SpO2 at 91.5% in high-temperature chemical area.',
    ai_recommendation: 'OSHA Heat Stress Protocol: Direct worker to Zone-C cooling station immediately for hydration and vitals check.',
    resolved: false,
    timestamp: new Date(Date.now() - 300000).toISOString()
  }
]

export const DEFAULT_SENSORS = [
  { id: 1, sensor_id: 'GAS01', co_ppm: 12.4, ch4_fraction: 0.12, h2s_ppm: 1.2, temperature_c: 28.5, humidity_pct: 54, is_anomaly: false, anomaly_score: 0.05, timestamp: new Date(Date.now() - 360000).toISOString() },
  { id: 2, sensor_id: 'GAS02', co_ppm: 14.1, ch4_fraction: 0.15, h2s_ppm: 2.0, temperature_c: 31.0, humidity_pct: 52, is_anomaly: false, anomaly_score: 0.08, timestamp: new Date(Date.now() - 300000).toISOString() },
  { id: 3, sensor_id: 'GAS03', co_ppm: 85.4, ch4_fraction: 2.15, h2s_ppm: 28.4, temperature_c: 82.5, humidity_pct: 48, is_anomaly: true, anomaly_score: 0.94, timestamp: new Date(Date.now() - 240000).toISOString() },
  { id: 4, sensor_id: 'GAS04', co_ppm: 9.8, ch4_fraction: 0.08, h2s_ppm: 0.8, temperature_c: 26.2, humidity_pct: 58, is_anomaly: false, anomaly_score: 0.02, timestamp: new Date(Date.now() - 180000).toISOString() },
  { id: 5, sensor_id: 'GAS05', co_ppm: 16.5, ch4_fraction: 0.22, h2s_ppm: 3.1, temperature_c: 33.4, humidity_pct: 50, is_anomaly: false, anomaly_score: 0.11, timestamp: new Date(Date.now() - 120000).toISOString() },
  { id: 6, sensor_id: 'GAS06', co_ppm: 110.2, ch4_fraction: 3.80, h2s_ppm: 42.1, temperature_c: 95.0, humidity_pct: 42, is_anomaly: true, anomaly_score: 0.98, timestamp: new Date(Date.now() - 60000).toISOString() },
  { id: 7, sensor_id: 'GAS07', co_ppm: 11.0, ch4_fraction: 0.10, h2s_ppm: 1.1, temperature_c: 27.0, humidity_pct: 55, is_anomaly: false, anomaly_score: 0.04, timestamp: new Date().toISOString() }
]
