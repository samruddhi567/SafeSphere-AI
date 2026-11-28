/**
 * Exports a clean, compliance-ready CSV Shift Safety Audit Report.
 */
function csvEscape(val) {
  const str = String(val ?? '').replace(/"/g, '""')
  return `"${str}"`
}

export function exportShiftSafetyReport({ summary, workers, incidents, sensorReadings }) {
  const now = new Date()
  const compliant = workers.filter(w => w.has_helmet && w.has_vest).length
  const compliancePct = workers.length ? Math.round((compliant / workers.length) * 100) : 0
  const anomalies = sensorReadings.filter(r => r.is_anomaly)

  const lines = []
  lines.push(['SafeSphere AI - Shift Safety Audit Report', now.toISOString()].map(csvEscape).join(','))
  lines.push('')
  lines.push(['=== SHIFT SUMMARY ===', 'Value'].map(csvEscape).join(','))
  lines.push(['Total Workers', workers.length].map(csvEscape).join(','))
  lines.push(['PPE Compliance %', `${compliancePct}%`].map(csvEscape).join(','))
  lines.push(['Active Incidents', incidents.filter(i => !i.resolved).length].map(csvEscape).join(','))
  lines.push(['Resolved Incidents', incidents.filter(i => i.resolved).length].map(csvEscape).join(','))
  lines.push(['Avg CO (ppm)', summary?.avg_co_ppm ?? 'N/A'].map(csvEscape).join(','))
  lines.push(['Gas Anomalies Detected', anomalies.length].map(csvEscape).join(','))
  lines.push('')

  lines.push(['=== INCIDENT LOG & OSHA AI RECOMMENDATIONS ==='].map(csvEscape).join(','))
  lines.push(['ID', 'Severity', 'Type', 'Worker', 'Sensor/Cam', 'Status', 'Description', 'AI OSHA Recommendation', 'Timestamp'].map(csvEscape).join(','))
  for (const inc of incidents) {
    lines.push([
      inc.id ?? '',
      inc.severity,
      inc.type,
      inc.worker_id ?? '',
      inc.sensor_id || inc.camera_id || '',
      inc.resolved ? 'RESOLVED' : 'ACTIVE',
      inc.description,
      inc.ai_recommendation ?? '',
      inc.timestamp ?? '',
    ].map(csvEscape).join(','))
  }
  lines.push('')

  lines.push(['=== WORKER PPE & VITALS STATUS ==='].map(csvEscape).join(','))
  lines.push(['Worker ID', 'Name', 'Zone', 'Heart Rate (bpm)', 'SpO2 (%)', 'Helmet', 'Vest', 'Risk Score'].map(csvEscape).join(','))
  for (const w of workers) {
    lines.push([
      w.worker_id,
      w.name ?? '',
      w.zone,
      w.heart_rate,
      w.spo2,
      w.has_helmet ? 'YES' : 'NO',
      w.has_vest ? 'YES' : 'NO',
      `${Math.round((w.risk_score ?? 0) * 100)}%`,
    ].map(csvEscape).join(','))
  }
  lines.push('')

  lines.push(['=== GAS SENSOR ANOMALIES (XGBoost UCI Model) ==='].map(csvEscape).join(','))
  lines.push(['Sensor ID', 'CO (ppm)', 'H2S (ppm)', 'CH4 (LEL)', 'Temp (C)', 'Anomaly Score', 'Timestamp'].map(csvEscape).join(','))
  for (const r of anomalies.slice(0, 50)) {
    lines.push([
      r.sensor_id,
      r.co_ppm,
      r.h2s_ppm,
      r.ch4_fraction,
      r.temperature_c,
      `${Math.round((r.anomaly_score ?? 0) * 100)}%`,
      r.timestamp ?? '',
    ].map(csvEscape).join(','))
  }

  const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `SafeSphere_Shift_Audit_${now.toISOString().slice(0, 10)}.csv`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
