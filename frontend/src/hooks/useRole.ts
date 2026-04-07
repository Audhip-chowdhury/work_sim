import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";

export function useRole(enabled: boolean) {
  return useQuery({
    queryKey: ["me", "role"],
    enabled,
    queryFn: async () => {
      const { data } = await api.get<{ role: string; user: { id: string; name: string; email: string } }>(
        "/api/v1/auth/me",
      );
      return data;
    },
  });
}
