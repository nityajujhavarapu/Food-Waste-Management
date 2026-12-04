export default function StatCard({ icon: Icon, label, value, note, tone = "green" }) {
  return (
    <article className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{label}</p>
          <p className="mt-3 text-3xl font-semibold tracking-tight text-ink">{value ?? "—"}</p>
        </div>
        <span className={`grid h-11 w-11 place-items-center rounded-xl ${tone === "amber" ? "bg-amber-50 text-amber-700" : "bg-forest-50 text-forest-600"}`}>
          <Icon size={20} strokeWidth={1.8} />
        </span>
      </div>
      <p className="mt-4 text-xs text-slate-400">{note}</p>
    </article>
  );
}
