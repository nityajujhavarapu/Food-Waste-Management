import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Check, Clock3, HandHeart, MapPin, Package, Truck, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api, { getErrorMessage } from "../services/api";
import { donationStatusClass, donationStatusLabel, formatDateTime, toLocalDateTimeInput } from "../utils/donations";

export default function Requests() {
  const { user } = useAuth();
  const [requests, setRequests] = useState([]);
  const [schedules, setSchedules] = useState({});
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const donorView = user.role === "donor" || user.role === "admin";

  async function loadRequests() {
    try {
      const { data } = await api.get("/requests");
      setRequests(data);
      setSchedules((current) => {
        const next = { ...current };
        data.forEach((request) => {
          if (!next[request.id]) {
            const preferred = request.scheduled_at || request.preferred_pickup_at;
            const isFuture = preferred && new Date(preferred).getTime() > Date.now();
            next[request.id] = toLocalDateTimeInput(isFuture ? preferred : new Date(Date.now() + 2 * 60 * 60 * 1000));
          }
        });
        return next;
      });
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadRequests(); }, []);

  async function runAction(requestId, action, body) {
    setBusyId(requestId);
    setError("");
    setNotice("");
    try {
      await api.patch(`/requests/${requestId}/${action}`, body);
      setNotice("Donation request updated.");
      await loadRequests();
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setBusyId(null);
    }
  }

  async function decide(requestId, decision) {
    await runAction(requestId, "decision", { decision });
  }

  async function schedule(requestId) {
    const date = new Date(schedules[requestId]);
    if (Number.isNaN(date.getTime()) || date.getTime() <= Date.now()) {
      setError("Choose a future pickup date and time.");
      return;
    }
    await runAction(requestId, "schedule", { scheduled_at: date.toISOString() });
  }

  async function progress(requestId, status) {
    await runAction(requestId, "progress", { status });
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-ink">{donorView ? "Donation requests" : "My food requests"}</h2>
        <p className="mt-1 text-sm text-slate-500">{donorView ? "Review requested quantities, respond to organizations and coordinate pickups." : "Track donor decisions and collection details for your requests."}</p>
      </div>
      {notice && <p role="status" className="rounded-xl border border-forest-100 bg-forest-50 px-4 py-3 text-sm text-forest-700">{notice}</p>}
      {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
      {loading ? <p className="py-12 text-center text-sm text-slate-500">Loading requests…</p> : requests.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-16 text-center">
          <span className="mx-auto grid h-12 w-12 place-items-center rounded-xl bg-forest-50 text-forest-600"><HandHeart size={22} /></span>
          <h3 className="mt-4 font-semibold text-ink">No requests yet</h3>
          <p className="mx-auto mt-1 max-w-sm text-sm text-slate-500">{donorView ? "Requests from local organizations will appear here." : "Discover available food and send your first request."}</p>
          {!donorView && <Link to="/donations" className="mt-5 inline-flex rounded-lg bg-forest-600 px-4 py-2 text-sm font-semibold text-white hover:bg-forest-700">Discover food</Link>}
        </div>
      ) : (
        <div className="space-y-4">{requests.map((request) => (
          <article key={request.id} className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card md:p-6">
            <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link to={`/donations/${request.donation_id}`} className="text-lg font-semibold text-ink hover:text-forest-700">{request.donation_title}</Link>
                  <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${donationStatusClass(request.status)}`}>{donationStatusLabel(request.status)}</span>
                </div>
                <p className="mt-1 text-sm text-slate-500">{donorView ? `Requested by ${request.recipient_organization}` : `Donated by ${request.donor_organization}`}</p>
                <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  <Info label="Requested quantity" value={`${request.requested_quantity} ${request.quantity_unit}`} icon={Package} />
                  <Info label="Meals needed" value={request.meals_required} icon={HandHeart} />
                  <Info label="Pickup preference" value={request.pickup_preference} icon={MapPin} />
                  <Info label="Preferred pickup" value={formatDateTime(request.preferred_pickup_at)} icon={Clock3} />
                  {request.scheduled_at && <Info label="Scheduled pickup" value={formatDateTime(request.scheduled_at)} icon={Truck} />}
                  <Info label="Submitted" value={formatDateTime(request.created_at)} icon={Clock3} />
                </div>
                {request.message && <p className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-600">{request.message}</p>}
                <Link to={`/donations/${request.donation_id}`} className="mt-4 inline-flex text-sm font-semibold text-forest-700 hover:text-forest-900">View donation details</Link>
              </div>
              <RequestActions
                request={request}
                donorView={donorView}
                scheduleValue={schedules[request.id] || ""}
                onScheduleChange={(value) => setSchedules((current) => ({ ...current, [request.id]: value }))}
                onAccept={() => decide(request.id, "accepted")}
                onReject={() => decide(request.id, "rejected")}
                onSchedule={() => schedule(request.id)}
                onProgress={(nextStatus) => progress(request.id, nextStatus)}
                busy={busyId === request.id}
              />
            </div>
          </article>
        ))}</div>
      )}
    </div>
  );
}

function RequestActions({ request, donorView, scheduleValue, onScheduleChange, onAccept, onReject, onSchedule, onProgress, busy }) {
  if (donorView && request.status === "pending") {
    return <div className="flex shrink-0 gap-2 md:flex-col"><button disabled={busy} onClick={onAccept} className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-forest-600 px-3 py-2 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60"><Check size={15} />Accept</button><button disabled={busy} onClick={onReject} className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-60"><X size={15} />Decline</button></div>;
  }
  if (donorView && request.status === "accepted") {
    return <div className="flex shrink-0 flex-col gap-2"><label className="text-xs font-medium text-slate-500">Pickup date and time<input type="datetime-local" value={scheduleValue} onChange={(event) => onScheduleChange(event.target.value)} className="form-input mt-1" /></label><button disabled={busy} onClick={onSchedule} className="rounded-lg bg-forest-600 px-3 py-2 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60">Schedule pickup</button></div>;
  }
  if (request.status === "pickup_scheduled") return <button disabled={busy} onClick={() => onProgress("picked_up")} className="shrink-0 rounded-lg bg-forest-600 px-3 py-2 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60">Mark picked up</button>;
  if (request.status === "picked_up") return <button disabled={busy} onClick={() => onProgress("delivered")} className="shrink-0 rounded-lg bg-forest-600 px-3 py-2 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60">Mark delivered</button>;
  return null;
}

function Info({ label, value, icon: Icon }) {
  return <div className="flex gap-2"><Icon size={15} className="mt-0.5 shrink-0 text-forest-600" /><div className="min-w-0"><p className="text-[11px] text-slate-400">{label}</p><p className="mt-0.5 truncate text-xs font-medium text-slate-700">{value}</p></div></div>;
}