import { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { formatDateTime } from "../utils/donations";

export default function Notifications() {
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    try {
      const { data } = await api.get("/notifications");
      setItems(data);
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); const timer = setInterval(load, 30000); return () => clearInterval(timer); }, []);

  async function markAll() {
    await api.post("/notifications/read-all");
    await load();
  }

  async function markOne(id) {
    await api.patch(`/notifications/${id}/read`);
    await load();
  }

  return (
    <div className="space-y-5">
      <div className="flex items-end justify-between gap-3">
        <div><h2 className="text-xl font-semibold tracking-tight text-ink">Notifications</h2><p className="mt-1 text-sm text-slate-500">Donation, pickup and expiry updates.</p></div>
        <button onClick={markAll} className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-50"><CheckCheck size={16} />Mark all read</button>
      </div>
      {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {loading ? <p className="py-12 text-center text-sm text-slate-500">Loading notifications…</p> : items.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white py-16 text-center"><Bell className="mx-auto text-slate-300" /><p className="mt-3 text-sm text-slate-500">No notifications yet.</p></div>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-card">
          {items.map((item) => (
            <button key={item.id} onClick={() => !item.is_read && markOne(item.id)} className={`flex w-full items-start gap-3 border-b border-slate-100 px-5 py-4 text-left last:border-0 ${item.is_read ? "bg-white" : "bg-forest-50/40"}`}>
              <span className={`mt-1 h-2 w-2 shrink-0 rounded-full ${item.is_read ? "bg-slate-200" : "bg-forest-500"}`} />
              <div className="min-w-0 flex-1"><div className="flex items-center justify-between gap-3"><p className="text-sm font-semibold text-ink">{item.title}</p><span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] capitalize text-slate-500">{item.category}</span></div><p className="mt-1 text-sm text-slate-600">{item.message}</p><p className="mt-1 text-xs text-slate-400">{formatDateTime(item.created_at)}</p></div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
