import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { api } from "@/api/client";

type Form = { name: string; industry: string };

export default function TenantConfig() {
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ["tenant", "current"],
    queryFn: async () =>
      (await api.get<{ id: string; name: string; industry: string | null }>("/api/v1/tenants/current")).data,
  });
  const { register, handleSubmit } = useForm<Form>({
    defaultValues: { name: q.data?.name ?? "", industry: q.data?.industry ?? "" },
  });
  const m = useMutation({
    mutationFn: (data: Form) => api.patch("/api/v1/tenants/current", data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tenant", "current"] }),
  });

  return (
    <div className="max-w-lg space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Tenant configuration</h1>
      <form
        key={q.data?.id ?? "loading"}
        className="bg-white border border-gray-100 rounded p-4 space-y-3"
        onSubmit={handleSubmit((data) => m.mutate(data))}
      >
        <label className="block text-sm">
          Company name
          <input className="mt-1 w-full border rounded px-2 py-2" {...register("name")} />
        </label>
        <label className="block text-sm">
          Industry
          <input className="mt-1 w-full border rounded px-2 py-2" {...register("industry")} />
        </label>
        <button type="submit" className="px-4 py-2 rounded bg-primary text-white text-sm">
          Save
        </button>
      </form>
    </div>
  );
}
