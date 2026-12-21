// Charts for the research page.
export function SignatureMatrix() {
  return (
    <div className="site-panel site-stack">
      <div>
        <small>Same scale · one dot per byte</small>
        <h3>ML-DSA-44 next to Ed25519</h3>
      </div>
      <div className="site-matrix">
        <small>ML-DSA-44 signature · 2,420 bytes</small>
        <small>Ed25519 signature · 64 bytes</small>
      </div>
      <small>Signature lengths in bytes</small>
    </div>
  );
}
export function StatBlock({
  value,
  unit,
  label,
  source,
}: {
  value: string;
  unit?: string;
  label: string;
  source: string;
}) {
  return (
    <div className="site-stat">
      <strong>{value}</strong> {unit}
      <p>{label}</p>
      <small>{source}</small>
    </div>
  );
}
