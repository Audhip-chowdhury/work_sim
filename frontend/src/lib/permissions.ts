export type AppRole =
  | "platform_admin"
  | "tenant_admin"
  | "talent_acquisition"
  | "hr_ops"
  | "ld_performance"
  | "compensation_analytics"
  | "employee";

/** Full sidebar shown to all authenticated users while role gating is disabled. */
export function sidebarItemsAll(): { label: string; path: string }[] {
  return [
    { label: "Home", path: "/" },
    { label: "Directory", path: "/employees" },
    { label: "Recruitment", path: "/recruitment/requisitions" },
    { label: "Leave", path: "/leave" },
    { label: "Lifecycle", path: "/lifecycle" },
    { label: "Compliance", path: "/compliance" },
    { label: "My leave", path: "/me/leave" },
    { label: "Jobs", path: "/me/jobs" },
    { label: "Users", path: "/admin/users" },
    { label: "Organizational Structure", path: "/admin/org" },
    { label: "Tenant", path: "/admin/tenant" },
    { label: "Inbox", path: "/inbox" },
  ];
}

/** Kept for future RBAC re-enable. */
export function sidebarItemsForRole(role: string | null): { label: string; path: string }[] {
  return sidebarItemsAll();
}
