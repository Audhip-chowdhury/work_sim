import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";

export default function Compliance() {
  const q = useQuery({
    queryKey: ["audit"],
    queryFn: async () =>
      (await api.get<{ entries: { id: string; action: string; entity_type: string; timestamp: string }[] }>(
        "/api/v1/compliance/audit",
      )).data,
  });
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold text-primary">Audit trail</h1>
      <div className="bg-white border border-gray-100 rounded overflow-hidden text-sm">
        <table className="w-full">
          <thead className="bg-gray-50 text-left">
            <tr>
              <th className="p-3">Time</th>
              <th className="p-3">Entity</th>
              <th className="p-3">Action</th>
            </tr>
          </thead>
          <tbody>
            {(q.data?.entries ?? []).map((e) => (
              <tr key={e.id} className="border-t border-gray-100">
                <td className="p-3">{e.timestamp}</td>
                <td className="p-3">{e.entity_type}</td>
                <td className="p-3">{e.action}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
