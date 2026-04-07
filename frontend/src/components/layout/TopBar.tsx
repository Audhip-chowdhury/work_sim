import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import { Link } from "react-router-dom";
import { api } from "@/api/client";
import { useAuth } from "@/hooks/useAuth";
import { useAuthStore } from "@/stores/authStore";
import { useInboxStore } from "@/stores/inboxStore";
import { useTenantStore } from "@/stores/tenantStore";

function tenantsMineErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const d = err.response?.data as { detail?: unknown } | undefined;
    if (typeof d?.detail === "string") return d.detail;
    if (err.response?.status === 503) return "Database unavailable — start PostgreSQL and check backend DATABASE_URL.";
  }
  return "Could not load tenants.";
}

export function TopBar() {
  const { isAuthed } = useAuth();
  const tenants = useTenantStore((s) => s.tenants);
  const active = useTenantStore((s) => s.activeTenantId);
  const setActive = useTenantStore((s) => s.setActiveTenantId);
  const logout = useAuthStore((s) => s.logout);
  const unread = useInboxStore((s) => s.unread);

  const tenantsMine = useQuery({
    queryKey: ["tenants", "mine"],
    enabled: isAuthed,
    queryFn: async () => {
      const { data } = await api.get<{ tenants: { tenant_id: string; name: string; role: string; status: string }[] }>(
        "/api/v1/tenants/mine",
      );
      useTenantStore.getState().setTenants(data.tenants);
      if (!useTenantStore.getState().activeTenantId && data.tenants[0]) {
        useTenantStore.getState().setActiveTenantId(data.tenants[0].tenant_id);
      }
      return data.tenants;
    },
    retry: 1,
  });

  // Lightweight /auth/me for email display only — does not gate any UI.
  const { data: meData } = useQuery({
    queryKey: ["me", "role"],
    enabled: Boolean(isAuthed && active),
    queryFn: async () => {
      const { data } = await api.get<{ role: string; user: { id: string; name: string; email: string } }>(
        "/api/v1/auth/me",
      );
      return data;
    },
  });

  return (
    <header className="shrink-0 h-14 bg-white border-b border-gray-200 flex items-center px-4 gap-4 justify-between">
      <div className="text-sm text-gray-600 hidden md:block">Enterprise HR practice</div>
      <div className="flex items-center gap-3 flex-wrap justify-end">
        {tenantsMine.isError && (
          <span
            className="text-xs text-red-600 max-w-[min(28rem,55vw)] text-right leading-snug"
            title={tenantsMineErrorMessage(tenantsMine.error)}
          >
            {tenantsMineErrorMessage(tenantsMine.error)}
          </span>
        )}
        {meData && (
          <span className="text-xs text-gray-500 max-w-[220px] truncate hidden sm:inline" title={meData.user.email}>
            {meData.user.email}
          </span>
        )}
        <select
          className="border rounded px-2 py-1 text-sm"
          value={active || ""}
          onChange={(e) => setActive(e.target.value || null)}
        >
          {tenants.length === 0 && <option value="">Select tenant</option>}
          {tenants.map((t) => (
            <option key={t.tenant_id} value={t.tenant_id}>
              {t.name}
            </option>
          ))}
        </select>
        <Link to="/inbox" className="relative text-sm text-primary">
          Inbox
          {unread > 0 && (
            <span className="absolute -top-2 -right-3 text-xs bg-accent text-white rounded-full px-1.5">
              {unread}
            </span>
          )}
        </Link>
        <button type="button" className="text-sm text-gray-600 hover:text-primary" onClick={() => logout()}>
          Sign out
        </button>
      </div>
    </header>
  );
}
