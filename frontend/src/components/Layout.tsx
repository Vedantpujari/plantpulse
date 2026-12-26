import React, { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bell,
  ChevronDown,
  Cpu,
  LayoutGrid,
  Lightbulb,
  LogOut,
  Search,
  ShieldCheck,
  UploadCloud,
  User as UserIcon,
  Wrench,
  Zap,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { RoleBadge } from "./Badges";

const PRIMARY_TABS = [
  { to: "/", label: "Overview", icon: LayoutGrid, end: true },
  { to: "/production", label: "Reports", icon: BarChart3 },
  { to: "/machines", label: "Machines", icon: Cpu },
  { to: "/anomalies", label: "Insights", icon: Lightbulb },
];

const MORE_ROUTES = [
  { to: "/quality", label: "Quality & Defects", icon: ShieldCheck },
  { to: "/energy", label: "Energy Efficiency", icon: Zap },
  { to: "/maintenance", label: "Maintenance CMMS", icon: Wrench },
  { to: "/imports", label: "Import & Exports", icon: UploadCloud },
];

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [moreOpen, setMoreOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const moreRef = useRef<HTMLDivElement>(null);
  const profileRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (moreRef.current && !moreRef.current.contains(e.target as Node)) setMoreOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target as Node)) setProfileOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  useEffect(() => {
    setMoreOpen(false);
    setProfileOpen(false);
    setSearchOpen(false);
  }, [location.pathname]);

  const isMoreActive = MORE_ROUTES.some((r) => location.pathname.startsWith(r.to));
  const allJumpItems = [...PRIMARY_TABS, ...MORE_ROUTES].filter((item) =>
    item.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
  );

  return (
    <div className="min-h-screen px-2 py-2 sm:px-4 sm:py-4 lg:px-6 lg:py-5">
      {/* Outer pure-black rounded Insighta dashboard shell */}
      <div className="insight-shell mx-auto max-w-[1440px] rounded-[26px] px-4 pb-6 pt-3.5 sm:px-6 lg:px-7">
        {/* Top Bar matching reference: Brand left | Centered white pill tabs | Icons right */}
        <header className="relative flex flex-wrap items-center justify-between gap-3 pb-4 pt-1">
          <NavLink to="/" className="flex items-center gap-2.5">
            <span className="text-[19px] font-semibold tracking-tight text-white">
              PlantPulse
            </span>
          </NavLink>

          {/* Centered navigation pill bar */}
          <nav
            aria-label="Primary navigation"
            className="order-3 flex w-full flex-wrap items-center justify-center gap-1 rounded-full border border-white/[0.08] bg-[#121217] p-1 md:order-2 md:w-auto"
          >
            {PRIMARY_TABS.map((tab) => {
              const Icon = tab.icon;
              return (
                <NavLink
                  key={tab.to}
                  to={tab.to}
                  end={tab.end}
                  className={({ isActive }) =>
                    `inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-[12.5px] font-medium transition-all duration-200 ${
                      isActive
                        ? "bg-white text-[#0B0B0F] shadow-sm"
                        : "text-[#9B9BA8] hover:bg-white/[0.06] hover:text-white"
                    }`
                  }
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{tab.label}</span>
                </NavLink>
              );
            })}

            {/* More dropdown to keep ALL PlantPulse pages 1-click accessible */}
            <div ref={moreRef} className="relative">
              <button
                type="button"
                onClick={() => setMoreOpen((v) => !v)}
                className={`inline-flex items-center gap-1 rounded-full px-3.5 py-1.5 text-[12.5px] font-medium transition-all ${
                  isMoreActive
                    ? "bg-white text-[#0B0B0F]"
                    : "text-[#9B9BA8] hover:bg-white/[0.06] hover:text-white"
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
                <span>Ops</span>
                <ChevronDown className="h-3 w-3 opacity-80" />
              </button>

              {moreOpen && (
                <div className="insight-card absolute right-0 top-11 z-50 w-52 rounded-2xl border border-white/12 p-1.5 shadow-2xl">
                  {MORE_ROUTES.map((item) => {
                    const Icon = item.icon;
                    return (
                      <NavLink
                        key={item.to}
                        to={item.to}
                        className={({ isActive }) =>
                          `flex items-center gap-2.5 rounded-xl px-3 py-2 text-xs font-medium transition-colors ${
                            isActive
                              ? "bg-[#7B5CFF]/25 text-white"
                              : "text-[#B4B4C2] hover:bg-white/[0.07] hover:text-white"
                          }`
                        }
                      >
                        <Icon className="h-3.5 w-3.5 text-[#A18CFF]" />
                        {item.label}
                      </NavLink>
                    );
                  })}
                </div>
              )}
            </div>
          </nav>

          {/* Right circular icon cluster + violet avatar */}
          <div className="order-2 flex items-center gap-2 md:order-3">
            <button
              type="button"
              onClick={() => setSearchOpen((v) => !v)}
              title="Quick navigate"
              className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-[#14141A] text-[#C4C4D0] transition-all hover:border-[#A18CFF]/50 hover:text-white"
            >
              <Search className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => navigate("/anomalies")}
              title="Explainable Alerts"
              className="relative flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-[#14141A] text-[#C4C4D0] transition-all hover:border-[#A18CFF]/50 hover:text-white"
            >
              <Bell className="h-4 w-4" />
              <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-[#A18CFF]" />
            </button>

            <div ref={profileRef} className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((v) => !v)}
                className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-[#A995FF] to-[#6B46F5] text-white shadow-[0_0_16px_rgba(123,92,255,0.45)] transition-transform hover:scale-105"
                title={user?.full_name || "Account"}
              >
                <UserIcon className="h-4 w-4" />
              </button>

              {profileOpen && (
                <div className="insight-card absolute right-0 top-12 z-50 w-60 rounded-2xl border border-white/12 p-3 shadow-2xl">
                  <p className="truncate text-xs font-semibold text-white">{user?.full_name}</p>
                  <p className="truncate text-[11px] text-[#8E8E9D]">{user?.email}</p>
                  {user && (
                    <div className="mt-2">
                      <RoleBadge role={user.role} />
                    </div>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      logout();
                      navigate("/login");
                    }}
                    className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl border border-white/10 bg-white/[0.06] px-3 py-1.5 text-xs font-medium text-[#D6D6E2] hover:bg-white/[0.12] hover:text-white"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Quick Jump Search Popover */}
          {searchOpen && (
            <div className="insight-card absolute right-0 top-14 z-50 w-72 rounded-2xl border border-white/14 p-3 shadow-2xl">
              <input
                autoFocus
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Jump to module..."
                className="w-full rounded-xl border border-white/10 bg-[#0A0A0E] px-3 py-2 text-xs text-white outline-none focus:border-[#8B6BFF]"
              />
              <div className="mt-2 max-h-48 space-y-1 overflow-y-auto">
                {allJumpItems.map((item) => (
                  <button
                    key={item.to}
                    type="button"
                    onClick={() => navigate(item.to)}
                    className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-xs text-[#C6C6D4] hover:bg-[#7B5CFF]/20 hover:text-white"
                  >
                    <item.icon className="h-3.5 w-3.5 text-[#A18CFF]" />
                    {item.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </header>

        <main className="in-pages animate-insight-in min-w-0">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
