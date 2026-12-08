export function riskColor(risk: number): string {
  if (risk >= 70) return "#8f426f"; // critical · plum
  if (risk >= 45) return "#8a4b00"; // high · orange-brown
  if (risk >= 20) return "#005b96"; // moderate · blue
  return "#006b50"; // low · green-teal
}

export function riskLabel(risk: number): string {
  if (risk >= 70) return "Critical";
  if (risk >= 45) return "High";
  if (risk >= 20) return "Moderate";
  return "Low";
}
