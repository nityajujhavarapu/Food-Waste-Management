import { useMemo } from "react";
import { Link } from "react-router-dom";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { ArrowRight, CheckCircle2, Clock3, HandHeart, Package, Plus, Scale, Sparkles, Truck, UsersRound } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useDashboard } from "../hooks/useDashboard";
import StatCard from "../components/StatCard";

const roleCopy = {
  donor: { heading: "Good morning", description: "Every surplus meal is a chance to make someone’s day a little brighter.", primary: "List surplus food", action: "/donations/new" },
  recipient: { heading: "Welcome back", description: "Find nearby food and turn community generosity into nourishing meals.", primary: "Explore available food", action: "/donations" },
  admin: { heading: "Platform at a glance", description: "A live view of food moving from surplus to the communities that need it.", primary: "View platform overview", action: "/admin" },
};

export default function Dashboard() {
  const { user } = useAuth();
  const { stats, error } = useDashboard();
  const copy = roleCopy[user.role];
  const chartData = useMemo(() => [
    { label: "Food listed", amount: stats?.donations ?? 0 },
    { label: "Available", amount: stats?.available ?? 0 },
    { label: "Requests", amount: stats?.requests ?? 0 },
    { label: "Completed", amount: stats?.completed ?? 0 },
  ], [stats]);
  const cards = user.role === "donor"
    ? [[Package, "Food listings", stats?.donations, "All your donations", "green"], [Clock3, "Available now", stats?.available, "Ready to be picked up", "amber"], [HandHeart, "Requests received", stats?.requests, "From recipient organizations", "green"], [CheckCircle2, "Completed deliveries", stats?.completed, "Successfully shared", "green"], [Clock3, "Expiring soon", stats?.approaching_expiry, "Within 24 hours", "amber"], [Truck, "Active pickups", stats?.active_pickups, "Scheduled or in progress", "green"]]
    : user.role === "recipient"
      ? [[Package, "Available listings", stats?.available, "Food currently available", "green"], [Clock3, "Your requests", stats?.requests, "Requests sent to donors", "amber"], [HandHeart, "Food received", stats?.completed, "Successful collections", "green"], [UsersRound, "People supported", stats?.people_served, "Estimated from completed donations", "green"], [Sparkles, "Matching recommendations", stats?.recommendations, "Suitability-ranked donations", "green"], [Truck, "Active pickups", stats?.active_pickups, "Scheduled or in progress", "amber"]]
      : [[Package, "Total listings", stats?.donations, "Across the platform", "green"], [Clock3, "Available now", stats?.available, "Awaiting collection", "amber"], [HandHeart, "Total requests", stats?.requests, "From recipient organizations", "green"], [UsersRound, "People supported", stats?.people_served, "Estimated from completed donations", "green"], [Clock3, "Expiring soon", stats?.approaching_expiry, "Within 24 hours", "amber"], [Clock3, "Expired donations", stats?.expired, "No longer available", "amber"], [Truck, "Active pickups", stats?.active_pickups, "In progress", "green"], [Sparkles, "Matching recommendations", stats?.recommendations, "Generated matches", "green"]];

  return (
    <div className="space-y-7">
      <section className="relative overflow-hidden rounded-2xl bg-forest-900 px-6 py-7 text-white md:px-9 md:py-9">
        <div className="absolute -right-16 -top-28 h-72 w-72 rounded-full border border-white/10" /><div className="absolute -right-5 -top-16 h-52 w-52 rounded-full border border-white/10" />
        <div className="relative max-w-2xl"><p className="text-sm font-medium text-forest-100">Hello, {user.full_name.split(" ")[0]}</p><h2 className="mt-2 text-2xl font-semibold tracking-tight md:text-3xl">{copy.heading}</h2><p className="mt-2 max-w-lg text-sm leading-6 text-forest-100/80">{copy.description}</p><Link to={copy.action} className="mt-6 inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2.5 text-sm font-semibold text-forest-800 shadow-sm transition hover:bg-forest-50">{user.role === "donor" && <Plus size={16} />}{copy.primary}<ArrowRight size={16} /></Link></div>
      </section>
      {error && <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">Could not load live dashboard data: {error}</p>}
      <section><div className="mb-4 flex items-end justify-between"><div><h2 className="text-base font-semibold text-ink">Your impact</h2><p className="mt-1 text-sm text-slate-500">An up-to-date snapshot of your FoodLoop activity.</p></div><span className="text-xs text-slate-400">Live data</span></div><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{cards.map(([icon, label, value, note, tone]) => <StatCard key={label} icon={icon} label={label} value={value} note={note} tone={tone} />)}</div></section>
      {stats?.quantity_breakdown?.length > 0 && (
        <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card md:p-6">
          <div className="flex items-start justify-between gap-3">
            <div><h2 className="text-base font-semibold text-ink">Waste diversion quantities</h2><p className="mt-1 text-sm text-slate-500">Measured by quantity unit; unlike units are kept separate to avoid double-counting.</p></div>
            <span className="text-xs text-slate-400">People estimate: {stats.people_served_assumption} per delivered request</span>
          </div>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead><tr className="border-b border-slate-100 text-xs text-slate-400"><th className="py-2 pr-4">Unit</th><th className="py-2 pr-4">Available</th><th className="py-2 pr-4">Reserved</th><th className="py-2 pr-4">Requested</th><th className="py-2 pr-4">Collected</th><th className="py-2">Delivered</th></tr></thead>
              <tbody>{stats.quantity_breakdown.map((row) => <tr key={row.quantity_unit} className="border-b border-slate-50 last:border-0"><td className="py-3 pr-4 font-medium capitalize text-ink">{row.quantity_unit}</td><td className="py-3 pr-4 text-slate-600">{row.available_quantity}</td><td className="py-3 pr-4 text-slate-600">{row.reserved_quantity}</td><td className="py-3 pr-4 text-slate-600">{row.requested_quantity}</td><td className="py-3 pr-4 text-slate-600">{row.collected_quantity}</td><td className="py-3 font-semibold text-forest-700">{row.delivered_quantity}</td></tr>)}</tbody>
            </table>
          </div>
        </section>
      )}
      <div className="grid gap-5 xl:grid-cols-[1.6fr_1fr]">
        <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card md:p-6">
          <div className="flex items-start justify-between"><div><h2 className="text-base font-semibold text-ink">Food redistribution</h2><p className="mt-1 text-sm text-slate-500">Your current activity at a glance</p></div><span className="rounded-lg bg-forest-50 p-2 text-forest-600"><Scale size={18} /></span></div>
          <div className="mt-5 h-[225px]">
            <ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 8, right: 5, left: -20, bottom: 0 }}><defs><linearGradient id="impactFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#3d8b54" stopOpacity={0.2} /><stop offset="95%" stopColor="#3d8b54" stopOpacity={0} /></linearGradient></defs><CartesianGrid stroke="#eef2ed" vertical={false} /><XAxis dataKey="label" axisLine={false} tickLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} dy={10} /><YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: "#94a3b8", fontSize: 11 }} /><Tooltip contentStyle={{ borderRadius: 12, borderColor: "#e8eee8", fontSize: 12 }} /><Area type="monotone" dataKey="amount" name="Items" stroke="#3d8b54" strokeWidth={2.5} fill="url(#impactFill)" /></AreaChart></ResponsiveContainer>
          </div>
          <p className="mt-1 text-xs text-slate-400">Counts reflect your current platform totals; activity history will appear as donations are added.</p>
        </section>
        <section className="rounded-2xl border border-slate-100 bg-white p-5 shadow-card md:p-6">
          <h2 className="text-base font-semibold text-ink">Getting started</h2><p className="mt-1 text-sm text-slate-500">A few ways to make an impact today.</p>
          <div className="mt-5 space-y-4">
            {(user.role === "donor" ? [["01", "Share surplus food", "Add a clear description and collection details."], ["02", "Review requests", "Connect with organizations in your area."], ["03", "Confirm collection", "Coordinate a safe pickup time."]] : [["01", "Explore available food", "Browse current donations from local businesses."], ["02", "Request what you need", "Share a short note with the donor."], ["03", "Arrange collection", "Coordinate pickup directly with the donor."]]).map(([number, title, description]) => <div key={number} className="flex gap-3"><span className="grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-forest-50 text-xs font-semibold text-forest-700">{number}</span><div><p className="text-sm font-semibold text-ink">{title}</p><p className="mt-0.5 text-xs leading-5 text-slate-500">{description}</p></div></div>)}
          </div>
          <Link to="/donations" className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-sm font-semibold text-forest-700 hover:text-forest-900">Go to donations<ArrowRight size={16} /></Link>
        </section>
      </div>
      <section className="flex flex-col gap-3 rounded-2xl border border-forest-100 bg-forest-50/60 p-5 sm:flex-row sm:items-center sm:justify-between">
        <div><p className="text-sm font-semibold text-forest-900">Every contribution adds up.</p><p className="mt-1 text-sm text-forest-700/80">Together, local organizations can make good food go further.</p></div><Link to="/profile" className="inline-flex items-center gap-2 text-sm font-semibold text-forest-700">Complete your profile<ArrowRight size={16} /></Link>
      </section>
    </div>
  );
}
