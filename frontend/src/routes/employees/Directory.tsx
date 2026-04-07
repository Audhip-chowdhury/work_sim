import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "@/api/client";

export default function Directory() {
  const q = useQuery({
    queryKey: ["employees"],
    queryFn: async () => (await api.get<{ employees: { id: string; employee_code: string; status: string }[] }>("/api/v1/employees")).data,
  });
  return (
    <div className="space-y-4 flex-1 min-h-0 overflow-y-auto">
      <h1 className="text-2xl font-semibold text-primary">Employee directory</h1>
      <div className="bg-white rounded border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-left">
            <tr>
              <th className="p-3">Code</th>
              <th className="p-3">Status</th>
              <th className="p-3" />
            </tr>
          </thead>
          <tbody>
            {(q.data?.employees ?? []).map((e) => (
              <tr key={e.id} className="border-t border-gray-100">
                <td className="p-3">{e.employee_code}</td>
                <td className="p-3">{e.status}</td>
                <td className="p-3">
                  <Link className="text-secondary font-medium" to={`/employees/${e.id}`}>
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
