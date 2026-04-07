import { NavLink } from "react-router-dom";
import { sidebarItemsAll } from "@/lib/permissions";

export function Sidebar({ role: _role }: { role: string | null }) {
  const items = sidebarItemsAll();
  return (
    <aside className="w-56 shrink-0 bg-primary text-white h-full min-h-0 flex flex-col overflow-hidden">
      <div className="shrink-0 p-4 font-semibold text-lg border-b border-white/10">WorkSim</div>
      <nav className="flex-1 min-h-0 overflow-y-auto p-2 space-y-1">
        {items.map((it) => (
          <NavLink
            key={it.path}
            to={it.path}
            className={({ isActive }) =>
              `block rounded px-3 py-2 text-sm ${isActive ? "bg-white/20" : "hover:bg-white/10"}`
            }
          >
            {it.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
}
