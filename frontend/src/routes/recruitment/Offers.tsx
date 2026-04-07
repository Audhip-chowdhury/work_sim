import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function Offers() {
  const qc = useQueryClient();
  const apps = useQuery({
    queryKey: ["applications"],
    queryFn: async () =>
      (await api.get<{ applications: { id: string; stage: string }[] }>("/api/v1/recruitment/applications")).data,
  });
  const [appId, setAppId] = useState("");
  const [cta, setCta] = useState("80000");
  const create = useMutation({
    mutationFn: () =>
      api.post(`/api/v1/recruitment/applications/${appId}/offers`, {
        compensation_json: { ctc_annual: Number(cta), currency: "SimCash" },
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["applications"] }),
  });
  return (
    <div className="space-y-4 max-w-lg">
      <h1 className="text-2xl font-semibold text-primary">Offers</h1>
      <div className="bg-white border border-gray-100 rounded p-4 space-y-3 text-sm">
        <label className="block">
          Application
          <select
            className="mt-1 w-full border rounded px-2 py-2"
            value={appId}
            onChange={(e) => setAppId(e.target.value)}
          >
            <option value="">Select</option>
            {(apps.data?.applications ?? []).map((a) => (
              <option key={a.id} value={a.id}>
                {a.id.slice(0, 8)}
              </option>
            ))}
          </select>
        </label>
        <label className="block">
          Offered CTC (annual)
          <input
            className="mt-1 w-full border rounded px-2 py-2"
            value={cta}
            onChange={(e) => setCta(e.target.value)}
          />
        </label>
        <button
          type="button"
          className="px-4 py-2 bg-primary text-white rounded"
          disabled={!appId}
          onClick={() => create.mutate()}
        >
          Create offer
        </button>
        {create.isSuccess && (
          <p className="text-xs text-gray-500">
            Offer id in network tab — send uses offer id (extend UI to list offers in a full build).
          </p>
        )}
      </div>
    </div>
  );
}
