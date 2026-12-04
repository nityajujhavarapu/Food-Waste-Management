import { useState } from "react";
import { Building2, MapPin, Phone, Save, UserRound } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";

export default function Profile() {
  const { user, setUser } = useAuth();
  const [form, setForm] = useState({
    full_name: user.full_name,
    phone: user.phone || "",
    address: user.address || "",
    latitude: user.latitude ?? "",
    longitude: user.longitude ?? "",
    required_categories: user.required_categories || "",
    dietary_requirements: user.dietary_requirements || "any",
    quantity_requirement: user.quantity_requirement ?? "",
    pickup_window_hours: user.pickup_window_hours ?? 24,
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setSaving(true);
    setMessage("");
    setError("");
    try {
      const payload = {
        ...form,
        latitude: form.latitude === "" ? null : Number(form.latitude),
        longitude: form.longitude === "" ? null : Number(form.longitude),
        quantity_requirement: form.quantity_requirement === "" ? 0 : Number(form.quantity_requirement),
        pickup_window_hours: form.pickup_window_hours === "" ? 24 : Number(form.pickup_window_hours),
      };
      const { data } = await api.patch("/auth/me", payload);
      setUser((current) => ({ ...current, ...data }));
      setMessage("Your profile has been updated.");
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setSaving(false);
    }
  }

  return <div className="mx-auto max-w-3xl space-y-6"><div><h2 className="text-xl font-semibold tracking-tight text-ink">Organization profile</h2><p className="mt-1 text-sm text-slate-500">Manage the contact details associated with your account.</p></div>
    <div className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-card"><div className="flex items-center gap-4 border-b border-slate-100 p-6"><span className="grid h-14 w-14 place-items-center rounded-2xl bg-forest-50 text-forest-700"><Building2 size={24} /></span><div><h3 className="font-semibold text-ink">{user.organization_name || "FoodLoop administrator"}</h3><p className="mt-1 text-sm capitalize text-slate-500">{user.organization_type || user.role} · {user.email}</p></div></div>
      <div className="grid gap-4 border-b border-slate-100 bg-slate-50/50 p-6 sm:grid-cols-2"><Info icon={MapPin} label="Address" value={user.address || "Not provided"} />{user.service_area && <Info icon={MapPin} label="Service area" value={user.service_area} />}<Info icon={UserRound} label="Account role" value={user.role} /></div>
      <form onSubmit={submit} className="space-y-5 p-6">
        <h3 className="text-sm font-semibold text-ink">Personal contact</h3>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          <label className="block text-sm font-medium text-slate-700">Phone number<span className="mt-2 flex items-center gap-2"><Phone size={16} className="absolute ml-3 text-slate-400" /><input type="tel" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="form-input pl-10" /></span></label>
          <Field label="Organization address" value={form.address} maxLength={300} onChange={(e) => setForm({ ...form, address: e.target.value })} className="sm:col-span-2" />
          <Field label="Latitude" type="number" min="-90" max="90" step="0.000001" value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} />
          <Field label="Longitude" type="number" min="-180" max="180" step="0.000001" value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} />
          {user.role === "recipient" && <>
            <Field label="Required categories (comma-separated)" value={form.required_categories} maxLength={1000} onChange={(e) => setForm({ ...form, required_categories: e.target.value })} className="sm:col-span-2" />
            <label className="block text-sm font-medium text-slate-700">Dietary requirement<select value={form.dietary_requirements} onChange={(e) => setForm({ ...form, dietary_requirements: e.target.value })} className="form-input mt-2"><option value="any">Any</option><option value="vegetarian">Vegetarian</option><option value="non_vegetarian">Non-vegetarian</option></select></label>
            <Field label="Typical quantity requirement" type="number" min="0" step="0.001" value={form.quantity_requirement} onChange={(e) => setForm({ ...form, quantity_requirement: e.target.value })} />
            <Field label="Pickup window (hours)" type="number" min="1" max="168" value={form.pickup_window_hours} onChange={(e) => setForm({ ...form, pickup_window_hours: e.target.value })} />
          </>}
        </div>
        {message && <p role="status" className="text-sm text-forest-700">{message}</p>}
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button disabled={saving} className="inline-flex items-center gap-2 rounded-xl bg-forest-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60"><Save size={16} />{saving ? "Saving…" : "Save changes"}</button>
      </form>
    </div>
  </div>;
}

function Info({ icon: Icon, label, value }) {
  return <div className="flex gap-3"><Icon size={16} className="mt-0.5 text-slate-400" /><div><p className="text-xs text-slate-400">{label}</p><p className="mt-1 text-sm font-medium capitalize text-slate-700">{value}</p></div></div>;
}

function Field({ label, ...props }) {
  return <label className="block text-sm font-medium text-slate-700">{label}<input className="form-input mt-2" {...props} /></label>;
}
