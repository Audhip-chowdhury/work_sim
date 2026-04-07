import { create } from "zustand";

type TenantInfo = { tenant_id: string; name: string; role: string; status: string };

type TenantState = {
  activeTenantId: string | null;
  tenants: TenantInfo[];
  setActiveTenantId: (id: string | null) => void;
  setTenants: (t: TenantInfo[]) => void;
};

export const useTenantStore = create<TenantState>((set) => ({
  activeTenantId: localStorage.getItem("worksim_tenant_id"),
  tenants: [],
  setActiveTenantId: (activeTenantId) => {
    if (activeTenantId) localStorage.setItem("worksim_tenant_id", activeTenantId);
    else localStorage.removeItem("worksim_tenant_id");
    set({ activeTenantId });
  },
  setTenants: (tenants) => set({ tenants }),
}));
