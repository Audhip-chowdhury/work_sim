import { useTenantStore } from "@/stores/tenantStore";

export function useTenant() {
  const activeTenantId = useTenantStore((s) => s.activeTenantId);
  const tenants = useTenantStore((s) => s.tenants);
  return { activeTenantId, tenants };
}
