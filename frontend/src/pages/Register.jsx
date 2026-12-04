import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight, Sprout } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";

const initialForm = { full_name: "", email: "", phone: "", password: "", role: "donor", organization_name: "", organization_type: "", address: "", service_area: "" };

export default function Register() {
  const { user, establishSession } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;
  const update = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  async function submit(event) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const { data } = await api.post("/auth/register", form);
      establishSession(data);
      navigate("/dashboard");
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#f7f9f6] px-5 py-8 sm:py-12">
      <div className="mx-auto max-w-2xl">
        <Link to="/login" className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-forest-700"><ArrowLeft size={16} />Back to sign in</Link>
        <div className="mt-7 rounded-3xl border border-slate-100 bg-white p-6 shadow-card sm:p-10">
          <div className="flex items-center gap-3"><span className="grid h-11 w-11 place-items-center rounded-xl bg-forest-50 text-forest-700"><Sprout size={23} /></span><div><p className="text-sm font-semibold text-forest-700">Join FoodLoop</p><h1 className="text-2xl font-semibold tracking-tight text-ink">Create your organization account</h1></div></div>
          <p className="mt-3 text-sm text-slate-500">Let’s set up your organization so good food can find its way to good people.</p>
          <form onSubmit={submit} className="mt-8 space-y-6">
            <fieldset><legend className="mb-3 text-sm font-semibold text-ink">I’m joining as a…</legend><div className="grid grid-cols-2 gap-3">
              {[["donor", "Food donor", "Restaurant, market or event"], ["recipient", "Recipient", "NGO or community group"]].map(([value, name, description]) => <button key={value} type="button" onClick={() => setForm({ ...form, role: value })} className={`rounded-xl border p-4 text-left transition ${form.role === value ? "border-forest-500 bg-forest-50 ring-2 ring-forest-100" : "border-slate-200 hover:border-slate-300"}`}><span className="block text-sm font-semibold text-ink">{name}</span><span className="mt-1 block text-xs text-slate-500">{description}</span></button>)}
            </div></fieldset>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Your full name" value={form.full_name} onChange={update("full_name")} required autoComplete="name" />
              <Field label="Work email" type="email" value={form.email} onChange={update("email")} required autoComplete="email" />
              <Field label="Organization name" value={form.organization_name} onChange={update("organization_name")} required />
              <label className="block text-sm font-medium text-slate-700">Organization type<select required value={form.organization_type} onChange={update("organization_type")} className="form-input mt-2"><option value="">Select type</option>{(form.role === "donor" ? ["Restaurant", "Supermarket", "Hostel", "Event organizer", "Other"] : ["NGO", "Charitable organization", "Food collection organization", "Other"]).map((type) => <option key={type}>{type}</option>)}</select></label>
              <Field label="Phone number" type="tel" value={form.phone} onChange={update("phone")} autoComplete="tel" />
              <Field label="Street address" value={form.address} onChange={update("address")} required autoComplete="street-address" />
              {form.role === "recipient" && <Field label="Service area" value={form.service_area} onChange={update("service_area")} required placeholder="City or neighborhoods served" />}
              <Field label="Password" type="password" value={form.password} onChange={update("password")} required minLength={8} autoComplete="new-password" placeholder="At least 8 characters" />
            </div>
            {error && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
            <button disabled={submitting} className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-forest-600 text-sm font-semibold text-white hover:bg-forest-700 disabled:opacity-60">{submitting ? "Creating account…" : "Create account"}{!submitting && <ArrowRight size={17} />}</button>
            <p className="text-center text-xs leading-5 text-slate-400">By creating an account, you agree to use FoodLoop to support safe and responsible food redistribution.</p>
          </form>
        </div>
      </div>
    </div>
  );
}

function Field({ label, type = "text", ...props }) {
  return <label className="block text-sm font-medium text-slate-700">{label}<input type={type} className="form-input mt-2" {...props} /></label>;
}
