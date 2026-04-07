import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function Jobs() {
  const qc = useQueryClient();
  const postings = useQuery({
    queryKey: ["postings"],
    queryFn: async () =>
      (await api.get<{ postings: { id: string; description: string }[] }>("/api/v1/recruitment/postings")).data,
  });
  const mine = useQuery({
    queryKey: ["my-applications"],
    queryFn: async () =>
      (await api.get<{ applications: { id: string; posting_id: string; stage: string }[] }>(
        "/api/v1/recruitment/my-applications",
      )).data,
  });
  const apply = useMutation({
    mutationFn: (postingId: string) =>
      api.post(`/api/v1/recruitment/postings/${postingId}/apply`, { resume_url: null }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["my-applications"] });
      qc.invalidateQueries({ queryKey: ["applications"] });
    },
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-primary">Open positions</h1>
      <div className="grid md:grid-cols-2 gap-4">
        {(postings.data?.postings ?? []).map((p) => (
          <div key={p.id} className="bg-white border border-gray-100 rounded p-4">
            <p className="text-sm text-gray-700 line-clamp-4">{p.description}</p>
            <button
              type="button"
              className="mt-3 text-sm text-secondary font-medium"
              onClick={() => apply.mutate(p.id)}
            >
              Apply
            </button>
          </div>
        ))}
      </div>
      <div>
        <h2 className="font-medium mb-2">My applications</h2>
        <ul className="text-sm space-y-1">
          {(mine.data?.applications ?? []).map((a) => (
            <li key={a.id}>
              {a.posting_id.slice(0, 8)} — {a.stage}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
