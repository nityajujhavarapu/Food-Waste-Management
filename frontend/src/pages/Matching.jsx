import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, MapPin, Package, Sparkles } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";
import { formatDateTime } from "../utils/donations";

export default function Matching() {
  const { user } = useAuth();
  const [items, setItems] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (user.role !== "recipient") return;
    api.get("/matching/recommendations").then(({ data }) => setItems(data)).catch((reason) => setError(getErrorMessage(reason)));
  }, [user.role]);

  if (user.role !== "recipient") return <div className="rounded-2xl border border-slate-100 bg-white p-6"><h2 className="text-lg font-semibold text-ink">NGO matching</h2><p className="mt-2 text-sm text-slate-500">Open a donation to see ranked NGO recommendations.</p></div>;
  return (
    <div className="space-y-5">
      <div><h2 className="text-xl font-semibold tracking-tight text-ink">Recommended donations</h2><p className="mt-1 text-sm text-slate-500">Ranked by expiry, distance, quantity, category and pickup suitability.</p></div>
      {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      {items.length === 0 ? <p className="rounded-2xl border border-dashed border-slate-200 bg-white py-16 text-center text-sm text-slate-500">No compatible recommendations right now.</p> : (
        <div className="grid gap-4 lg:grid-cols-2">{items.map((item) => {
          const match = item.matches[0];
          return <article key={item.donation_id} className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card"><div className="flex items-start justify-between gap-3"><div><span className="rounded-full bg-forest-50 px-2 py-1 text-[11px] font-semibold text-forest-700">{item.expiry_level}</span><h3 className="mt-3 font-semibold text-ink">{item.title}</h3><p className="mt-1 text-sm text-slate-500">{item.category}</p></div><div className="grid h-16 w-16 shrink-0 place-items-center rounded-full border-4 border-forest-100 text-center"><span><b className="block text-lg text-forest-700">{match.overall_score}</b><span className="text-[9px] text-slate-400">/ 100</span></span></div></div>
            <div className="mt-4 grid grid-cols-2 gap-3 text-xs"><div className="flex gap-2 text-slate-600"><Package size={15} className="text-forest-600" />{item.available_quantity} {item.quantity_unit}</div><div className="flex gap-2 text-slate-600"><MapPin size={15} className="text-forest-600" />{match.distance_km == null ? "Distance unavailable" : `${match.distance_km} km away`}</div></div>
            <p className="mt-3 rounded-lg bg-slate-50 p-3 text-xs leading-5 text-slate-600"><Sparkles size={13} className="mr-1 inline text-forest-600" />{match.explanation}</p>
            <div className="mt-3 flex items-center justify-between"><span className="text-xs text-slate-400">Expires {formatDateTime(item.expires_at)}</span><Link to={`/donations/${item.donation_id}`} className="inline-flex items-center gap-1 text-sm font-semibold text-forest-700">View<ArrowRight size={15} /></Link></div>
          </article>;
        })}</div>
      )}
    </div>
  );
}
