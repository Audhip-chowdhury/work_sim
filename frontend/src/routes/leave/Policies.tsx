import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function LeavePolicies() {
  const qc = useQueryClient();
  const [type, setType] = useState("casual");
  const q = useQuery({
    queryKey: ["leave-policies"],
    queryFn: async () => (await api.get<{ policies: { id: string; type: string }[] }>("/api/v1/leave/policies")).data,
  });
  const m = useMutation({
    mutationFn: () => api.post("/api/v1/leave/policies", { type, accrual_rules_json: { annual: 12 } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["leave-policies"] }),
  });
  return (
    <div className="space-y-4 max-w-lg">
      <h1 className="text-2xl font-semibold text-primary">Leave policies</h1>
      <div className="bg-white border border-gray-100 rounded p-4 space-y-2">
        <ul className="text-sm">
          {(q.data?.policies ?? []).map((p) => (
            <li key={p.id}>{p.type}</li>
          ))}
        </ul>
        <div className="flex gap-2">
          <input className="border rounded px-2 py-2 flex-1" value={type} onChange={(e) => setType(e.target.value)} />
          <button type="button" className="px-3 py-2 bg-primary text-white rounded" onClick={() => m.mutate()}>
            Add
          </button>
        </div>
      </div>
    </div>
  );
}
