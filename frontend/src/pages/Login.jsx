import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ArrowRight, Leaf, LockKeyhole, Mail, Sprout } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, authError, establishSession } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to="/dashboard" replace />;

  async function submit(event) {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const { data } = await api.post("/auth/login", form);
      establishSession(data);
      navigate("/dashboard");
    } catch (reason) {
      setError(getErrorMessage(reason));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="grid min-h-screen bg-white lg:grid-cols-[1fr_1.05fr]">
      <section className="relative hidden overflow-hidden bg-forest-900 p-12 text-white lg:flex lg:flex-col lg:justify-between xl:p-16">
        <div className="absolute -right-32 -top-20 h-[480px] w-[480px] rounded-full border border-white/10" /><div className="absolute -right-16 top-0 h-[350px] w-[350px] rounded-full border border-white/10" />
        <Link to="/" className="relative flex items-center gap-3"><span className="grid h-11 w-11 place-items-center rounded-xl bg-white/10"><Sprout size={24} /></span><span className="text-xl font-bold tracking-tight">foodloop</span></Link>
        <div className="relative max-w-lg pb-8"><span className="mb-5 inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1.5 text-xs font-medium text-forest-100"><Leaf size={14} /> Less waste. More good.</span><h1 className="text-5xl font-semibold leading-[1.13] tracking-tight xl:text-[56px]">A little extra can make a world of difference.</h1><p className="mt-6 max-w-md text-base leading-7 text-forest-100/80">Connect surplus food with the people and communities who need it most.</p><div className="mt-10 flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-full bg-white/10"><ArrowRight size={17} /></span><p className="text-sm text-forest-100/80">A better food system starts together.</p></div></div>
        <p className="relative text-xs text-forest-100/60">© 2025 FoodLoop. Built for a more thoughtful food system.</p>
      </section>
      <section className="flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-[420px]">
          <Link to="/" className="mb-12 inline-flex items-center gap-2 font-bold text-ink lg:hidden"><Sprout size={22} className="text-forest-600" />foodloop</Link>
          <p className="text-sm font-semibold text-forest-600">Welcome back</p><h2 className="mt-2 text-3xl font-semibold tracking-tight text-ink">Sign in to your account</h2><p className="mt-2 text-sm text-slate-500">Your community is making a difference today.</p>
          <form onSubmit={submit} className="mt-9 space-y-5">
            <label className="block text-sm font-medium text-slate-700">Work email<span className="mt-2 flex items-center gap-2 rounded-xl border border-slate-200 px-3.5 focus-within:border-forest-500 focus-within:ring-4 focus-within:ring-forest-50"><Mail size={17} className="text-slate-400" /><input required type="email" autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="you@organization.org" className="h-12 w-full border-0 bg-transparent text-sm outline-none placeholder:text-slate-400" /></span></label>
            <label className="block text-sm font-medium text-slate-700">Password<span className="mt-2 flex items-center gap-2 rounded-xl border border-slate-200 px-3.5 focus-within:border-forest-500 focus-within:ring-4 focus-within:ring-forest-50"><LockKeyhole size={17} className="text-slate-400" /><input required type="password" autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Enter your password" className="h-12 w-full border-0 bg-transparent text-sm outline-none placeholder:text-slate-400" /></span></label>
            {(error || authError) && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error || `Could not restore your saved session: ${authError}`}</p>}
            <button disabled={submitting} className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-forest-600 text-sm font-semibold text-white transition hover:bg-forest-700 disabled:opacity-60">{submitting ? "Signing in…" : "Sign in"}{!submitting && <ArrowRight size={17} />}</button>
          </form>
          <p className="mt-7 text-center text-sm text-slate-500">New to FoodLoop? <Link to="/register" className="font-semibold text-forest-700 hover:text-forest-900">Create an account</Link></p>
        </div>
      </section>
    </div>
  );
}
