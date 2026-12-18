export default function StatCard({ label, value, detail }) {
  return (
    <section className="stat-card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {detail && <div className="stat-detail">{detail}</div>}
    </section>
  );
}
