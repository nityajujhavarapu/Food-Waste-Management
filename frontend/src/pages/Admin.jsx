import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Download, RefreshCcw, ShieldCheck, Trash2 } from "lucide-react";
import api, { getErrorMessage } from "../services/api";

const colors = ["#3d8b54", "#e2a23a", "#6b8f71", "#8fa88f"];

export default function Admin() {
  const [analytics, setAnalytics] = useState(null);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [analyticsResponse, usersResponse] = await Promise.all([api.get("/admin/analytics"), api.get("/admin/users")]);
      setAnalytics(analyticsResponse.data); setUsers(usersResponse.data);
    } catch (reason) { setError(getErrorMessage(reason)); }
    finally { setLoading(false); }
  }

  useEffect(() => { load(); }, []);

  async function seedDemo() {
    setWorking(true); setError(""); setMessage("");
    try {
      const { data } = await api.post("/admin/demo/seed");
      setMessage(`Demo restored: ${data.donations} donations and ${data.requests} requests.`);
      await load();
    } catch (reason) { setError(getErrorMessage(reason)); }
    finally { setWorking(false); }
  }

  async function resetDemo() {
    if (!window.confirm("Reset seeded demonstration records only? Genuine accounts and data will be preserved.")) return;
    setWorking(true); setError(""); setMessage("");
    try {
      const { data } = await api.post("/admin/demo/reset");
      setMessage(`Demo reset complete. Removed ${data.deleted_users || 0} demo users and ${data.deleted_donations || 0} demo donations.`);
      await load();
    } catch (reason) { setError(getErrorMessage(reason)); }
    finally { setWorking(false); }
  }

  async function toggleUser(user) {
    setWorking(true); setError("");
    try { await api.patch(`/admin/users/${user.id}/status`, { is_active: !user.is_active }); await load(); }
    catch (reason) { setError(getErrorMessage(reason)); }
    finally { setWorking(false); }
  }

  async function exportCsv() {
    try {
      const response = await api.get("/admin/export/csv", { responseType: "blob" });
      const url = URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = url; link.download = "foodloop-donations.csv"; link.click();
      URL.revokeObjectURL(url);
    } catch (reason) { setError(getErrorMessage(reason)); }
  }

  if (loading) return <p className="text-sm text-slate-500">Loading platform analytics…</p>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div><h2 className="text-xl font-semibold tracking-tight text-ink">Platform overview</h2><p className="mt-1 text-sm text-slate-500">Live database-backed administration and demonstration controls.</p></div>
        <div className="flex flex-wrap gap-2">
          <button onClick={load} disabled={working} className="inline-flex h-10 items-center gap-2 rounded-lg border border-slate-200 px-3 text-sm font-semibold text-slate-600"><RefreshCcw size={16} />Refresh</button>
          <button onClick={exportCsv} className="inline-flex h-10 items-center gap-2 rounded-lg border border-slate-200 px-3 text-sm font-semibold text-slate-600"><Download size={16} />Export CSV</button>
          <button onClick={seedDemo} disabled={working} className="h-10 rounded-lg bg-forest-600 px-3 text-sm font-semibold text-white">Restore demo</button>
          <button onClick={resetDemo} disabled={working} className="inline-flex h-10 items-center gap-2 rounded-lg border border-red-200 px-3 text-sm font-semibold text-red-600"><Trash2 size={16} />Reset demo</button>
        </div>
      </div>
      {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}
      {message && <p role="status" className="rounded-xl border border-forest-100 bg-forest-50 px-4 py-3 text-sm text-forest-800">{message}</p>}
      <div className="rounded-2xl border border-forest-100 bg-forest-50/60 p-5">
        <div className="flex items-start gap-3"><ShieldCheck size={19} className="mt-0.5 text-forest-700" /><div><p className="text-sm font-semibold text-forest-900">Administrator access active</p><p className="mt-1 text-sm text-forest-800/80">{analytics?.summary?.completed_deliveries || 0} delivered requests, {analytics?.summary?.pending_requests || 0} pending requests, and {analytics?.summary?.estimated_meals || 0} estimated meals served.</p></div></div>
      </div>
      <div className="grid gap-5 lg:grid-cols-2">
        <ChartCard title="Food category distribution"><ResponsiveContainer width="100%" height={260}><BarChart data={analytics?.category_distribution || []}><CartesianGrid stroke="#eef2ed" vertical={false} /><XAxis dataKey="category" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#3d8b54" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></ChartCard>
        <ChartCard title="Successful versus expired"><ResponsiveContainer width="100%" height={260}><PieChart><Pie data={analytics?.successful_vs_expired || []} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={85} label>{(analytics?.successful_vs_expired || []).map((_, index) => <Cell key={index} fill={colors[index]} />)}</Pie><Tooltip /><Legend /></PieChart></ResponsiveContainer></ChartCard>
        <ChartCard title="Donor contributions"><ResponsiveContainer width="100%" height={260}><BarChart data={analytics?.donor_contributions || []} layout="vertical"><CartesianGrid stroke="#eef2ed" horizontal={false} /><XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 10 }} /><Tooltip /><Bar dataKey="value" fill="#6b8f71" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer></ChartCard>
        <ChartCard title="NGO collection statistics"><ResponsiveContainer width="100%" height={260}><BarChart data={analytics?.ngo_collections || []}><CartesianGrid stroke="#eef2ed" vertical={false} /><XAxis dataKey="name" tick={{ fontSize: 10 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="value" fill="#d8b35a" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></ChartCard>
      </div>
      <ChartCard title="Monthly redistribution trend"><ResponsiveContainer width="100%" height={280}><BarChart data={analytics?.monthly_trends || []}><CartesianGrid stroke="#eef2ed" vertical={false} /><XAxis dataKey="month" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="donations" fill="#3d8b54" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></ChartCard>
      <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card">
        <h3 className="font-semibold text-ink">User directory</h3>
        <div className="mt-4 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-xs text-slate-400"><th className="py-2">Organization</th><th className="py-2">Email</th><th className="py-2">Role</th><th className="py-2">Status</th><th className="py-2 text-right">Action</th></tr></thead><tbody>{users.map((user) => <tr key={user.id} className="border-b border-slate-50 last:border-0"><td className="py-3 font-medium text-ink">{user.organization_name}</td><td className="py-3 text-slate-500">{user.email}</td><td className="py-3 capitalize text-slate-600">{user.role}</td><td className="py-3"><span className={`rounded-full px-2 py-1 text-xs ${user.is_active ? "bg-forest-50 text-forest-700" : "bg-red-50 text-red-700"}`}>{user.is_active ? "Active" : "Inactive"}</span></td><td className="py-3 text-right">{user.role !== "admin" && <button disabled={working} onClick={() => toggleUser(user)} className="text-xs font-semibold text-forest-700">{user.is_active ? "Deactivate" : "Activate"}</button>}</td></tr>)}</tbody></table></div>
      </section>
      <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card"><h3 className="font-semibold text-ink">Demonstration accounts</h3><p className="mt-1 text-sm text-slate-500">All accounts use password <strong>Demo@123</strong>.</p><div className="mt-3 grid gap-2 text-sm text-slate-600 md:grid-cols-2">{["greenleaf@foodloop.demo","freshmart@foodloop.demo","campus@foodloop.demo","helpinghands@foodloop.demo","hopefoundation@foodloop.demo","careshare@foodloop.demo","admin@foodloop.demo"].map((email) => <code key={email} className="rounded-lg bg-slate-50 px-3 py-2">{email}</code>)}</div></section>
    </div>
  );
}

function ChartCard({ title, children }) {
  return <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card"><h3 className="font-semibold text-ink">{title}</h3><div className="mt-4">{children}</div></section>;
}
