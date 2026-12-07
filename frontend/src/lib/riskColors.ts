export function riskColor(risk: number): string {
  if (risk >= 70) return "#b91c1c"; // high (red-700)
  if (risk >= 45) return "#d97706"; // medium (amber-600)
  if (risk >= 20) return "#eab308"; // low-moderate (yellow-500)
  return "#0f766e"; // low/clear (teal-700)
}

export function riskLabel(risk: number): string {
  if (risk >= 70) return "Critical";
  if (risk >= 45) return "High";
  if (risk >= 20) return "Moderate";
  return "Low";
}
