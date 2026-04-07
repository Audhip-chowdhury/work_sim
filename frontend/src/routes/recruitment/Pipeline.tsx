import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

const STAGES = [
  "applied",
  "screened",
  "phone_screen",
  "interview",
  "assessment",
  "offer",
  "hired",
  "rejected",
];

export default function Pipeline() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["applications"],
    queryFn: async () =>
      (await api.get<{ applications: { id: string; stage: string; posting_id: string }[] }>(
        "/api/v1/recruitment/applications",
      )).data,
  });

  const move = useMutation({
    mutationFn: ({ id, stage }: { id: string; stage: string }) =>
      api.patch(`/api/v1/recruitment/applications/${id}/stage`, { stage }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["applications"] }),
  });

  const byStage = STAGES.filter((s) => s !== "rejected").map((stage) => ({
    stage,
    items: (q.data?.applications ?? []).filter((a) => a.stage === stage),
  }));

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Candidate pipeline</h1>
      <div className="flex gap-3 overflow-x-auto pb-2">
        {byStage.map((col) => (
          <div key={col.stage} className="min-w-[220px] bg-white border border-gray-100 rounded p-2">
            <div className="text-xs font-semibold text-gray-500 uppercase mb-2">{col.stage}</div>
            <div className="space-y-2">
              {col.items.map((a) => (
                <div key={a.id} className="border border-gray-100 rounded p-2 text-sm">
                  <div className="font-medium">{a.id.slice(0, 8)}…</div>
                  <select
                    className="mt-2 w-full border rounded text-xs"
                    value={a.stage}
                    onChange={(e) => move.mutate({ id: a.id, stage: e.target.value })}
                  >
                    {STAGES.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
