import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/api/client";

export default function Requisitions() {
  const qc = useQueryClient();
  const [headcount, setHeadcount] = useState(1);
  const create = useMutation({
    mutationFn: () => api.post("/api/v1/recruitment/requisitions", { headcount }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recruitment"] }),
  });
  return (
    <div className="space-y-4 max-w-lg">
      <h1 className="text-2xl font-semibold text-primary">Requisitions</h1>
      <div className="bg-white border border-gray-100 rounded p-4 space-y-3">
        <label className="block text-sm">
          Headcount
          <input
            type="number"
            className="mt-1 w-full border rounded px-2 py-2"
            value={headcount}
            onChange={(e) => setHeadcount(Number(e.target.value))}
          />
        </label>
        <button
          type="button"
          className="px-4 py-2 bg-primary text-white rounded text-sm"
          onClick={() => create.mutate()}
        >
          Create draft
        </button>
        {create.isSuccess && <p className="text-secondary text-sm">Created</p>}
      </div>
    </div>
  );
}
