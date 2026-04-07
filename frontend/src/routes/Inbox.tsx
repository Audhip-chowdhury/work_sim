import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function Inbox() {
  const tasks = useQuery({
    queryKey: ["inbox"],
    queryFn: async () =>
      (await api.get<{ tasks: { id: string; title: string; status: string }[] }>("/api/v1/notifications/inbox")).data,
  });
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Inbox</h1>
      <ul className="space-y-2">
        {(tasks.data?.tasks ?? []).map((t) => (
          <li key={t.id} className="bg-white border border-gray-100 rounded p-3 text-sm">
            <div className="font-medium">{t.title}</div>
            <div className="text-gray-500 text-xs">{t.status}</div>
          </li>
        ))}
      </ul>
    </div>
  );
}
