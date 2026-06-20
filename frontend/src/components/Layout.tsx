import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const nav = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/signals", label: "Signals" },
  { to: "/journal", label: "Trade Journal" },
  { to: "/analytics", label: "Analytics" },
  { to: "/account", label: "Account" },
  { to: "/settings", label: "Settings" },
];

export default function Layout() {
  const { email, signOut } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="flex">
        <aside className="hidden w-60 shrink-0 border-r border-slate-800 bg-slate-900/60 p-4 md:block">
          <div className="mb-6">
            <div className="text-lg font-bold text-brand">Deriv AI Trader</div>
            <div className="text-xs text-slate-500">Assistant & Auto Trader</div>
          </div>
          <nav className="space-y-1">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `block rounded-lg px-3 py-2 text-sm font-medium transition ${
                    isActive
                      ? "bg-brand/20 text-brand"
                      : "text-slate-400 hover:bg-slate-800 hover:text-slate-100"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </aside>

        <div className="flex-1">
          <header className="flex items-center justify-between border-b border-slate-800 bg-slate-900/40 px-6 py-3">
            <div className="text-sm text-slate-400">Synthetic Indices · AI Analysis</div>
            <div className="flex items-center gap-3 text-sm">
              <span className="text-slate-400">{email}</span>
              <button
                onClick={() => {
                  signOut();
                  navigate("/login");
                }}
                className="rounded-lg border border-slate-700 px-3 py-1 text-slate-300 hover:bg-slate-800"
              >
                Sign out
              </button>
            </div>
          </header>
          <main className="p-6">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}
