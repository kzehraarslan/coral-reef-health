/** Present extreme uncalibrated scores without rounding them to absolute certainty. */
export function formatModelScore(score: number): string {
  if (score <= 0.0001) return '≤%0,01';
  if (score >= 0.9999) return '≥%99,99';
  return score.toLocaleString('tr-TR', { style: 'percent', maximumFractionDigits: 2 });
}
