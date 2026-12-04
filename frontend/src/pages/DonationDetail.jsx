import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { ArrowLeft, CalendarClock, Clock3, HandHeart, MapPin, Package, Refrigerator, Scale, Send, Sprout, Utensils } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";
import {
  donationImageUrl,
  donationStatusClass,
  donationStatusLabel,
  formatDateTime,
} from "../utils/donations";

export default function DonationDetail() {
  const { donationId } = useParams();
  const { user } = useAuth();
  const location = useLocation();
  const [donation, setDonation] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(location.state?.notice || "");
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ requested_quantity: "", meals_required: "", pickup_preference: "", preferred_pickup_at: "", message: "" });

  const loadDonation = useCallback(async () => {
    try {
      const { data } = await api.get(`/donations/${donationId}`);
      setDonation(data);
      setError("");
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setLoading(false);
    }
  }, [donationId]);

  useEffect(() => { loadDonation(); }, [loadDonation]);

  async function submitRequest(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await api.post("/requests", {
        donation_id: Number(donationId),
        requested_quantity: form.requested_quantity,
        meals_required: Number(form.meals_required),
        pickup_preference: form.pickup_preference.trim(),
        preferred_pickup_at: form.preferred_pickup_at ? new Date(form.preferred_pickup_at).toISOString() : null,
        message: form.message.trim(),
      });
      setNotice("Your food request was sent to the donor.");
      setForm({ requested_quantity: "", meals_required: "", pickup_preference: "", preferred_pickup_at: "", message: "" });
      await loadDonation();
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <p className="py-12 text-center text-sm text-slate-500">Loading donation details…</p>;
  if (!donation) return <div className="space-y-4"><p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">{error || "Donation not found."}</p><Link to="/donations" className="text-sm font-semibold text-forest-700">Back to donations</Link></div>;

  const isDonor = user.role === "donor" && donation.donor_id === user.id;
  const isRecipient = user.role === "recipient";
  const canRequest = isRecipient && Number(donation.available_quantity) > 0 && ["available", "requested", "accepted", "pickup_scheduled", "picked_up"].includes(donation.status);
  const image = donationImageUrl(donation.image_url);

  return (
    <div className="mx-auto max-w-5xl space-y-5">
      <Link to="/donations" className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-forest-700"><ArrowLeft size={16} />Back to donations</Link>
      {notice && <p role="status" className="rounded-xl border border-forest-100 bg-forest-50 px-4 py-3 text-sm text-forest-700">{notice}</p>}
      {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

      <div className="grid gap-5 lg:grid-cols-[1.55fr_1fr]">
        <article className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-card">
          {image ? <img src={image} alt={donation.title} className="h-64 w-full object-cover md:h-80" /> : <div className="grid h-48 place-items-center bg-gradient-to-br from-forest-50 to-emerald-100 text-forest-600"><Package size={38} strokeWidth={1.4} /></div>}
          <div className="p-5 md:p-7">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div><p className="text-xs font-semibold uppercase tracking-wide text-forest-700">{donation.category}</p><h2 className="mt-1 text-2xl font-semibold tracking-tight text-ink">{donation.title}</h2></div>
              <span className={`rounded-full px-3 py-1.5 text-xs font-semibold ${donationStatusClass(donation.status)}`}>{donationStatusLabel(donation.status)}</span>
            </div>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-600">{donation.description}</p>
            <div className="mt-6 grid gap-4 sm:grid-cols-2">
              <Detail icon={Sprout} label="Food classification" value={donation.dietary_type === "vegetarian" ? "Vegetarian" : "Non-vegetarian"} />
              <Detail icon={Scale} label="Available quantity" value={`${donation.available_quantity} ${donation.quantity_unit} of ${donation.quantity_total} ${donation.quantity_unit}`} />
              <Detail icon={CalendarClock} label="Prepared" value={formatDateTime(donation.prepared_at)} />
              <Detail icon={Clock3} label="Expires" value={formatDateTime(donation.expires_at)} />
              <Detail icon={Refrigerator} label="Storage requirements" value={donation.storage_requirements || "No special requirements"} />
              <Detail icon={MapPin} label="Pickup location" value={donation.pickup_address} />
            </div>
            {donation.additional_instructions && <div className="mt-5 rounded-xl bg-slate-50 p-4"><p className="text-xs font-semibold text-slate-500">Additional pickup instructions</p><p className="mt-1 whitespace-pre-wrap text-sm leading-5 text-slate-700">{donation.additional_instructions}</p></div>}
            <p className="mt-5 text-xs text-slate-400">Listed {formatDateTime(donation.created_at)}</p>
          </div>
        </article>

        <div className="space-y-5">
          <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Shared by</p>
            <p className="mt-2 text-lg font-semibold text-ink">{donation.donor_organization}</p>
            <p className="mt-1 text-sm text-slate-500">{donation.donor_name}</p>
            <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-4 text-sm text-slate-600"><MapPin size={16} className="text-forest-600" />{donation.pickup_address}</div>
          </section>

          {canRequest && <RequestForm donation={donation} form={form} setForm={setForm} submit={submitRequest} submitting={submitting} />}

          {isDonor && <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card"><div className="flex items-center justify-between"><div><h3 className="font-semibold text-ink">Organization requests</h3><p className="mt-1 text-sm text-slate-500">{donation.requests.length} request(s) for this listing</p></div><HandHeart size={20} className="text-forest-600" /></div><Link to="/requests" className="mt-4 inline-flex text-sm font-semibold text-forest-700 hover:text-forest-900">Manage donation requests<ArrowLeft className="ml-1 rotate-180" size={15} /></Link></section>}

          {donation.requests.length > 0 && <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card">
            <h3 className="font-semibold text-ink">{isDonor ? "Request activity" : "Your request"}</h3>
            <div className="mt-4 space-y-3">{donation.requests.map((request) => <div key={request.id} className="rounded-xl border border-slate-100 p-3"><div className="flex items-center justify-between gap-2"><p className="text-sm font-semibold text-ink">{isDonor ? request.recipient_organization : "Your organization"}</p><span className={`rounded-full px-2 py-1 text-[10px] font-semibold ${donationStatusClass(request.status)}`}>{donationStatusLabel(request.status)}</span></div><p className="mt-1 text-xs text-slate-500">{request.requested_quantity} {donation.quantity_unit} · {request.meals_required} meals</p><p className="mt-1 text-xs text-slate-500">{request.pickup_preference}</p></div>)}</div>
          </section>}

          {isDonor && <Link to={`/donations/${donation.id}/edit`} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50">Edit this listing</Link>}
        </div>
      </div>
    </div>
  );
}

function RequestForm({ donation, form, setForm, submit, submitting }) {
  const set = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));
  return (
    <form onSubmit={submit} className="space-y-4 rounded-2xl border border-forest-100 bg-white p-5 shadow-card">
      <div><h3 className="font-semibold text-ink">Request this food</h3><p className="mt-1 text-sm text-slate-500">Available: {donation.available_quantity} {donation.quantity_unit}</p></div>
      <Field label={`Quantity (${donation.quantity_unit})`} type="number" min="0.001" max={donation.available_quantity} step="0.001" required value={form.requested_quantity} onChange={set("requested_quantity")} />
      <Field label="Meals required" type="number" min="1" max="100000" required value={form.meals_required} onChange={set("meals_required")} />
      <Field label="Pickup preference" required maxLength={300} value={form.pickup_preference} onChange={set("pickup_preference")} placeholder="Collect tomorrow morning" />
      <Field label="Preferred pickup date and time" type="datetime-local" value={form.preferred_pickup_at} onChange={set("preferred_pickup_at")} />
      <label className="block text-sm font-medium text-slate-700">Additional notes<textarea maxLength={2000} rows="2" value={form.message} onChange={set("message")} className="form-input mt-2 resize-y" placeholder="Anything the donor should know…" /></label>
      <button disabled={submitting} className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60"><Send size={15} />{submitting ? "Sending request…" : "Send request"}</button>
    </form>
  );
}

function Detail({ icon: Icon, label, value }) {
  return <div className="flex gap-3"><span className="mt-0.5 text-forest-600"><Icon size={17} /></span><div><p className="text-xs text-slate-400">{label}</p><p className="mt-1 whitespace-pre-wrap text-sm font-medium text-slate-700">{value}</p></div></div>;
}

function Field({ label, ...props }) {
  return <label className="block text-sm font-medium text-slate-700">{label}<input className="form-input mt-2" {...props} /></label>;
}