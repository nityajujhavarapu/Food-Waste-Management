import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { Bell, ChevronDown, CircleHelp, ClipboardList, LayoutDashboard, LogOut, Menu, PackageCheck, ShieldCheck, Sparkles, Sprout, UserRound, X } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

const roleLabels = { donor: "Food donor", recipient: "Recipient organization", admin: "Administrator" };

export default function AppLayout() {
  const { user, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [unread, setUnread] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    let active = true;
    const load = () => api.get("/notifications/unread-count").then(({ data }) => { if (active) setUnread(data.count); }).catch(() => {});
    load();
    const timer = setInterval(load, 30000);
    return () => { active = false; clearInterval(timer); };
  }, []);

  const links = [
    { to: "/dashboard", label: "Overview", icon: LayoutDashboard },
    ...(user.role === "donor" ? [{ to: "/donations", label: "My donations", icon: PackageCheck }] : [{ to: "/donations", label: user.role === "recipient" ? "Discover food" : "All donations", icon: PackageCheck }]),
    ...(user.role === "recipient" ? [{ to: "/matching", label: "Recommended for you", icon: Sparkles }] : []),
    { to: "/requests", label: user.role === "recipient" ? "My requests" : "Donation requests", icon: ClipboardList },
    { to: "/profile", label: "Organization profile", icon: UserRound },
  ];
  if (user.role === "admin") links.push({ to: "/admin", label: "Platform overview", icon: ShieldCheck });
  const title = location.pathname === "/dashboard"
    ? "Overview"
    : location.pathname === "/donations/new"
      ? "Add donation"
      : location.pathname.endsWith("/edit")
        ? "Edit donation"
        : location.pathname.startsWith("/donations/")
          ? "Donation details"
          : links.find((item) => item.to === location.pathname)?.label || "Workspace";

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  return (
    <div className="min-h-screen bg-[#f7f9f6]">
      {menuOpen && <button aria-label="Close navigation" className="fixed inset-0 z-30 bg-slate-900/30 lg:hidden" onClick={() => setMenuOpen(false)} />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-[260px] flex-col border-r border-slate-100 bg-white px-5 transition-transform lg:translate-x-0 ${menuOpen ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="flex h-[84px] items-center justify-between border-b border-slate-100">
          <NavLink to="/dashboard" className="flex items-center gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-forest-600 text-white"><Sprout size={22} /></span>
            <span><span className="block text-lg font-bold tracking-tight text-ink">foodloop</span><span className="block text-[10px] font-semibold uppercase tracking-[.15em] text-slate-400">Good food, shared</span></span>
          </NavLink>
          <button className="lg:hidden" onClick={() => setMenuOpen(false)} aria-label="Close menu"><X size={20} /></button>
        </div>
        <div className="mt-7 rounded-xl bg-forest-50 px-3 py-3">
          <p className="text-[10px] font-semibold uppercase tracking-[.13em] text-forest-600">Your workspace</p>
          <p className="mt-1 truncate text-sm font-semibold text-ink">{user.organization_name || "FoodLoop"}</p>
          <p className="mt-0.5 text-xs text-slate-500">{roleLabels[user.role]}</p>
        </div>
        <nav className="mt-8 space-y-1">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.14em] text-slate-400">Workspace</p>
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} onClick={() => setMenuOpen(false)} className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${isActive ? "bg-forest-50 text-forest-700" : "text-slate-500 hover:bg-slate-50 hover:text-ink"}`}>
              <Icon size={18} strokeWidth={1.8} />{label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto pb-5">
          <div className="mb-3 rounded-xl border border-slate-100 p-3">
            <div className="flex items-center gap-2 text-sm font-medium text-ink"><CircleHelp size={17} className="text-forest-600" />Need a hand?</div>
            <p className="mt-1 text-xs leading-5 text-slate-500">Our team is here to help your organization get started.</p>
            <a href="mailto:support@foodloop.local" className="mt-2 inline-block text-xs font-semibold text-forest-700">Contact support</a>
          </div>
          <button onClick={handleLogout} className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-500 hover:bg-red-50 hover:text-red-600"><LogOut size={18} />Sign out</button>
        </div>
      </aside>
      <div className="lg:pl-[260px]">
        <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-slate-100 bg-white/90 px-5 backdrop-blur md:px-9">
          <div className="flex items-center gap-3">
            <button className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden" onClick={() => setMenuOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
            <div><p className="text-[11px] font-medium text-slate-400">Workspace / <span className="text-slate-600">{title}</span></p><h1 className="mt-0.5 text-lg font-semibold tracking-tight text-ink">{title}</h1></div>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={() => navigate("/notifications")} className="relative rounded-xl border border-slate-100 p-2.5 text-slate-500 hover:bg-slate-50" aria-label="Notifications"><Bell size={18} />{unread > 0 && <span className="absolute -right-1 -top-1 grid h-5 min-w-5 place-items-center rounded-full bg-amber-500 px-1 text-[10px] font-bold text-white">{unread > 99 ? "99+" : unread}</span>}</button>
            <div className="hidden h-8 border-l border-slate-200 sm:block" />
            <button onClick={() => navigate("/profile")} className="flex items-center gap-2.5 rounded-xl p-1.5 text-left hover:bg-slate-50">
              <span className="grid h-9 w-9 place-items-center rounded-full bg-forest-100 text-sm font-semibold text-forest-700">{user.full_name?.slice(0, 1).toUpperCase()}</span>
              <span className="hidden sm:block"><span className="block max-w-[140px] truncate text-sm font-semibold text-ink">{user.full_name}</span><span className="block text-xs capitalize text-slate-400">{user.role}</span></span><ChevronDown size={15} className="hidden text-slate-400 sm:block" />
            </button>
          </div>
        </header>
        <main className="mx-auto max-w-[1440px] px-5 py-7 md:px-9 md:py-9"><Outlet /></main>
      </div>
    </div>
  );
}
