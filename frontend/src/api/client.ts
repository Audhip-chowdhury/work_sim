import axios from "axios";
import { useAuthStore } from "@/stores/authStore";
import { useTenantStore } from "@/stores/tenantStore";

export const apiBase = import.meta.env.VITE_API_BASE || "";

export const api = axios.create({
  baseURL: apiBase || "",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().idToken;
  const tenantId = useTenantStore.getState().activeTenantId;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  if (tenantId) config.headers["X-Tenant-ID"] = tenantId;
  const devId = useAuthStore.getState().devUserId;
  const devEmail = useAuthStore.getState().devUserEmail;
  const devName = useAuthStore.getState().devUserName;
  if (devId) {
    config.headers["X-Dev-User-Id"] = devId;
    if (devEmail) config.headers["X-Dev-User-Email"] = devEmail;
    if (devName) config.headers["X-Dev-User-Name"] = devName;
  }
  return config;
});
