import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Clock3, MapPin, Package, Pencil, Plus, Search, XCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";
import {
  donationImageUrl,
  donationStatusClass,
  donationStatusLabel,
  formatDateTime,
} from "../utils/donations";

const initialFilters = {
  search: "",
  category: "",
  min_quantity: "",
  max_quantity: "",
  location: "",
  expiry_hours: "",
  sort: "newest",
};

export default function Donations() {
  const { user } = useAuth();
  const [donations, setDonations] = useState([]);
  const [categories, setCategories] = useState([]);
  const [filters, setFilters] = useState(initialFilters);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/donations/categories")
      .then(({ data }) => setCategories(data))
      .catch((reason) => setError(getErrorMessage(reason)));
  }, []);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(async () => {
      setLoading(true);
      const params = new URLSearchParams();
      for (const key of ["search", "category", "min_quantity", "max_quantity", "location", "sort"]) {
        if (filters[key]) params.set(key, filters[key]);
      }
      if (filters.expiry_hours) {
        const expiry = new Date(Date.now() + Number(filters.expiry_hours) * 60 * 60 * 1000);
        params.set("expires_before", expiry.toISOString());
      }
      try {
        const { data } = await api.get(`/donations?${params.toString()}`);
        if (active) {
          setDonations(data);
          setError("");
        }
      } catch (reason) {
        if (active) setError(getErrorMessage(reason));
      } finally {
        if (active) setLoading(false);
      }
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [filters]);

  async function cancelDonation(donation) {
    if (!window.confirm(`Cancel "${donation.title}"? Recipients will be notified and the listing will remain in your history.`)) return;
    try {
      await api.delete(`/donations/${donation.id}`);
      setDonations((current) => current.map((item) => item.id === donation.id ? { ...item, status: "cancelled" } : item));
    } catch (reason) {
      setError(getErrorMessage(reason));
    }
  }

  function setFilter(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  const isDonor = user.role === "donor";

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-ink">
            {isDonor ? "My food donations" : user.role === "recipient" ? "Discover available food" : "Platform donations"}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {isDonor ? "Create listings and track every donation through collection." : "Search local surplus and request the quantity your community needs."}
          </p>
        </div>
        {isDonor && <Link to="/donations/new" className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-forest-600 px-4 text-sm font-semibold text-white hover:bg-forest-700"><Plus size={17} />List food</Link>}
      </div>

      <section className="rounded-2xl border border-slate-100 bg-white p-4 shadow-card">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          <label className="relative sm:col-span-2 xl:col-span-2">
            <Search size={17} className="absolute left-3 top-3 text-slate-400" />
            <input aria-label="Search food name" className="form-input pl-9" placeholder="Search food name" value={filters.search} onChange={(event) => setFilter("search", event.target.value)} />
          </label>
          <Select label="Category" value={filters.category} onChange={(value) => setFilter("category", value)}>
            <option value="">All categories</option>{categories.map((category) => <option key={category} value={category}>{category}</option>)}
          </Select>
          <Select label="Minimum quantity" value={filters.min_quantity} onChange={(value) => setFilter("min_quantity", value)}>
            <option value="">Any amount</option>{[1, 5, 10, 25, 50].map((amount) => <option key={amount} value={amount}>{amount}+ units</option>)}
          </Select>
          <Select label="Expiry window" value={filters.expiry_hours} onChange={(value) => setFilter("expiry_hours", value)}>
            <option value="">Any expiry</option><option value="6">Next 6 hours</option><option value="24">Next 24 hours</option><option value="72">Next 3 days</option>
          </Select>
          <Select label="Sort donations" value={filters.sort} onChange={(value) => setFilter("sort", value)}>
            <option value="newest">Newest first</option><option value="expiry">Expiring soon</option>
          </Select>
          <label className="relative lg:col-span-2 xl:col-span-2">
            <MapPin size={16} className="absolute left-3 top-3 text-slate-400" />
            <input aria-label="Filter by pickup location" className="form-input pl-9" placeholder="Filter by pickup location" value={filters.location} onChange={(event) => setFilter("location", event.target.value)} />
          </label>
          <label className="relative">
            <input aria-label="Maximum quantity" type="number" min="0" step="0.1" className="form-input" placeholder="Max quantity" value={filters.max_quantity} onChange={(event) => setFilter("max_quantity", event.target.value)} />
          </label>
          {Object.values(filters).some((value) => value && value !== "newest") && <button onClick={() => setFilters(initialFilters)} className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-500 hover:text-ink"><XCircle size={16} />Clear filters</button>}
        </div>
      </section>

      {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
      {loading ? <p className="py-12 text-center text-sm text-slate-500">Loading donations…</p> : donations.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-16 text-center">
          <span className="mx-auto grid h-12 w-12 place-items-center rounded-xl bg-forest-50 text-forest-600"><Package size={22} /></span>
          <h3 className="mt-4 font-semibold text-ink">{isDonor ? "No donations match these filters" : "No available food found"}</h3>
          <p className="mx-auto mt-1 max-w-sm text-sm text-slate-500">{isDonor ? "Create a listing or clear filters to see your donation history." : "Try another search or check back as local donors add new food."}</p>
          {isDonor && <Link to="/donations/new" className="mt-5 inline-flex items-center gap-2 rounded-lg bg-forest-600 px-4 py-2 text-sm font-semibold text-white hover:bg-forest-700"><Plus size={16} />Create donation</Link>}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {donations.map((donation) => <DonationCard key={donation.id} donation={donation} isDonor={isDonor} onCancel={cancelDonation} />)}
        </div>
      )}
    </div>
  );
}

function DonationCard({ donation, isDonor, onCancel }) {
  const image = donationImageUrl(donation.image_url);
  return (
    <article className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-card">
      {image ? <img src={image} alt="" className="h-40 w-full object-cover" /> : <div className="grid h-32 place-items-center bg-gradient-to-br from-forest-50 to-emerald-100 text-forest-600"><Package size={28} strokeWidth={1.5} /></div>}
      <div className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div><p className="text-xs font-semibold uppercase tracking-wide text-forest-700">{donation.category}</p><h3 className="mt-1 text-lg font-semibold text-ink">{donation.title}</h3></div>
          <span className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-semibold ${donationStatusClass(donation.status)}`}>{donationStatusLabel(donation.status)}</span>
        </div>
        <p className="mt-2 line-clamp-2 min-h-10 text-sm leading-5 text-slate-500">{donation.description || "No description provided."}</p>
        <div className="mt-4 grid grid-cols-2 gap-3">
          <Info label="Available" value={`${donation.available_quantity} ${donation.quantity_unit}`} />
          <Info label="Total listed" value={`${donation.quantity_total} ${donation.quantity_unit}`} />
          <Info label="Expires" value={formatDateTime(donation.expires_at)} icon={Clock3} />
          <Info label="Pickup" value={donation.pickup_address} icon={MapPin} />
        </div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-4">
          <Link to={`/donations/${donation.id}`} className="text-sm font-semibold text-forest-700 hover:text-forest-900">View details</Link>
          {isDonor && donation.status !== "cancelled" && donation.status !== "delivered" && (
            <div className="flex gap-2">
              <Link to={`/donations/${donation.id}/edit`} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"><Pencil size={14} />Edit</Link>
              <button onClick={() => onCancel(donation)} className="rounded-lg border border-red-100 px-3 py-2 text-xs font-semibold text-red-600 hover:bg-red-50">Cancel listing</button>
            </div>
          )}
        </div>
      </div>
    </article>
  );
}

function Info({ label, value, icon: Icon }) {
  return <div className="min-w-0"><p className="text-[11px] text-slate-400">{label}</p><p className="mt-1 flex items-center gap-1.5 truncate text-xs font-medium text-slate-600">{Icon && <Icon size={13} className="shrink-0 text-slate-400" />}{value}</p></div>;
}

function Select({ label, value, onChange, children }) {
  return <select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)} className="form-input">{children}</select>;
}
