import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard,
  Search,
  FileText,
  Video,
  Upload,
  Clock,
  Settings,
  Sparkles,
} from "lucide-react";
import { cn } from "../lib/utils";

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/research", label: "Research", icon: Search },
  { to: "/planning", label: "Planning", icon: FileText },
  { to: "/script", label: "Script", icon: Sparkles },
  { to: "/production", label: "Production", icon: Video },
  { to: "/upload", label: "Upload", icon: Upload },
  { to: "/history", label: "History", icon: Clock },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout() {
  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 glass border-r border-glass-border flex flex-col">
        <div className="p-5 border-b border-glass-border">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-accent/20 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-accent" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-white tracking-tight">
                YT AI Agent
              </h1>
              <p className="text-[10px] text-muted">Dashboard v0.4</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200",
                  isActive
                    ? "bg-accent/15 text-accent shadow-sm"
                    : "text-gray-400 hover:text-white hover:bg-glass-hover"
                )
              }
            >
              <item.icon className="w-4 h-4 flex-shrink-0" />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-glass-border">
          <div className="flex items-center gap-2 text-xs text-muted">
            <div className="w-2 h-2 rounded-full bg-success animate-pulse" />
            Backend connected
          </div>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        <Outlet />
      </main>
    </div>
  );
}
